#!/usr/bin/env python3
"""Exercise the rev26 power path and the clean-boot checks without hardware."""
import importlib.machinery
import importlib.util
import os
from pathlib import Path
import struct
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[3]
DTS = ROOT / 'kernel/s10plus/dts'


def module(name, file):
    loader = importlib.machinery.SourceFileLoader(name, str(file))
    obj = importlib.util.module_from_spec(importlib.util.spec_from_loader(name, loader))
    loader.exec_module(obj)
    return obj


overlay = module('overlay', DTS / 'merged/mk_runtime_overlay.py')
runtime = module('runtime', ROOT / 'services/nuxel-s10/bin/nuxel-camera-runtime')


class Runtime(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)

    def test_runtime_terminates_and_reaps_capture_before_release(self):
        # A real child notifies its parent when ready. No camera device opens.
        with tempfile.TemporaryFile() as lease:
            code = ("import os, signal, time; "
                    "os.write(%d, str(os.getpid()).encode()); "
                    "os.kill(os.getppid(), signal.SIGTERM); time.sleep(8)") % lease.fileno()
            rc = runtime.run_capture([sys.executable, "-c", code], lease)
            self.assertEqual(rc, -15)
            lease.seek(0)
            with self.assertRaises(ProcessLookupError):
                os.kill(int(lease.read()), 0)

    def test_shared_receiver_active_peer_survives_unbind(self):
        driver = ROOT / 'drivers/s10-camera-v4l2'
        src = (driver / 'exynos9820-csis.c').read_text()
        self.assertIn('c->active_remote = next_active;', src)
        binary = self.root / 'csis-route-index-test'
        subprocess.run(['cc', '-std=c99', '-Wall', '-Wextra', '-Werror',
                        '-I', str(driver), '-o', str(binary),
                        str(ROOT / 'tools/s10plus/tests/test-csis-route-index.c')], check=True)
        subprocess.run([str(binary)], check=True)

    def test_runtime_rejects_stale_loaded_module(self):
        old_module = runtime.MODULE
        self.addCleanup(setattr, runtime, 'MODULE', old_module)
        runtime.MODULE = self.root / 'sys_module'
        note_path = runtime.MODULE / 'exynos9820_csis/notes/.note.gnu.build-id'
        note_path.parent.mkdir(parents=True)
        first = struct.pack('<III4s', 4, 20, 3, b'GNU\0') + bytes(range(20))
        second = struct.pack('<III4s', 4, 20, 3, b'GNU\0') + bytes(range(1, 21))
        installed = self.root / 'exynos9820-csis.ko'
        installed.write_bytes(b'ELF-module' + first)
        note_path.write_bytes(first)
        runtime.verify_loaded_module_identity('exynos9820-csis', installed)
        note_path.write_bytes(second)
        with self.assertRaisesRegex(ValueError, 'loaded build ID differs'):
            runtime.verify_loaded_module_identity('exynos9820-csis', installed)

    def test_render(self):
        root = self.root
        (root / 'model').write_bytes(runtime.MODEL)
        for i, (output, name) in enumerate(overlay.RAILS.values(), 1):
            node = root / output
            node.mkdir()
            (node / 'regulator-name').write_bytes(name.encode() + b'\0')
            (node / 'phandle').write_bytes(struct.pack('>I', i))
        source = (DTS / 'nuxel-camera-v4l2.dtso').read_text()
        result = overlay.render(source, root)
        self.assertIn('retention-supply = <0x4>', result)
        self.assertNotIn('&fimc_is', result)
        self.assertEqual(result.count('"mclk", "mclk-mux"'), 5)
        self.assertEqual(result, overlay.render(source, root))
        subprocess.run(['dtc', '-q', '-q', '-@', '-I', 'dts', '-O', 'dtb',
                        '-o', str(root / 'camera.dtbo'), '-'], input=result, text=True, check=True)
        (root / 'subcam-mux').mkdir()
        with self.assertRaisesRegex(ValueError, 'clean boot'):
            overlay.render(source, root)
        (root / 'subcam-mux').rmdir()
        rail = root / 's2mpb03-ldo4'
        (rail / 'linux,phandle').write_bytes(struct.pack('>I', 20))
        with self.assertRaisesRegex(ValueError, 'inconsistent'):
            overlay.render(source, root)
        (rail / 'regulator-name').write_bytes(b'wrong\0')
        with self.assertRaisesRegex(ValueError, 'unique'):
            overlay.render(source, root)

    def test_stale_live_clock(self):
        runtime.DT = runtime.BUS = self.root
        node = self.root / 'i2c/devices/0-0010/of_node'
        node.mkdir(parents=True)
        (node / 'compatible').write_bytes(b'samsung,s5k2l4\0')
        (node / 'clock-names').write_bytes(b'mclk\0')
        with self.assertRaisesRegex(ValueError, 'stale clock'):
            runtime.check_overlay()
        (node / 'clock-names').write_bytes(b'mclk\0mclk-mux\0')
        (self.root / '__symbols__').mkdir()
        (self.root / '__symbols__/clock').write_bytes(b'/ccf\0')
        (self.root / 'ccf').mkdir()
        (self.root / 'ccf/phandle').write_bytes(struct.pack('>I', 2))
        (node / 'clocks').write_bytes(struct.pack('>4I', 2, 157, 2, 152))
        with self.assertRaisesRegex(ValueError, 'wrong live'):
            runtime.check_overlay()
        (node / 'clocks').write_bytes(struct.pack('>4I', 2, 157, 2, 151))
        (node / 'reset-gpios').write_bytes(struct.pack('>3I', 7, 6, 1))
        for name in ('retention', 'avdd28', 'avdd24', 'core', 'af', 'iovdd', 'vddq'):
            (node / (name + '-supply')).write_bytes(struct.pack('>I', 1))
        runtime.check_overlay()

    def test_config(self):
        conf = ''.join('CONFIG_' + name + '=y\n' for name in
                       ('OF_OVERLAY', 'OF_DYNAMIC', 'OF_RESOLVE', 'MEDIA_CONTROLLER',
                        'VIDEO_V4L2_SUBDEV_API', 'MODULES'))
        runtime.config_check(conf)
        for bad in (conf + 'CONFIG_VIDEO_EXYNOS_FIMC_IS2=m',
                    conf + 'CONFIG_VIDEO_EXYNOS_FIMC_IS2=y', conf.replace('OF_OVERLAY=y', 'OF_OVERLAY=n')):
            with self.assertRaises(ValueError):
                runtime.config_check(bad)

    def test_async_graph(self):
        src = (ROOT / 'drivers/s10-camera-v4l2/exynos9820-csis.c').read_text()
        parser = src[src.index('static void csis_put_remote'):src.index('static void __iomem *csis_map(')]
        c = self.root / 'graph.c'
        c.write_text(r"""
#include <assert.h>
#include <errno.h>
#include <stdbool.h>
#include <stdlib.h>
#include <string.h>
struct fwnode_handle {int refs, id;};
struct v4l2_fwnode_endpoint {struct {struct {int num_data_lanes;} mipi_csi2;} bus;};
struct v4l2_async_subdev {int match_type; struct {struct {void *fwnode;} fwnode;} match;};
struct v4l2_subdev {int id;};
struct csis {unsigned lanes,nr_sensors,max_sensors; void *dev;
    struct v4l2_subdev **remotes;
    struct {struct v4l2_async_subdev **subdevs; int num_subdevs,bound,unbind,complete;} notifier;};
static struct fwnode_handle nodes[2]={{0,0},{0,1}}, sensors[2]={{0,0},{0,1}};
static int fail;
static void fwnode_handle_put(struct fwnode_handle *n){assert(n->refs==1);n->refs--;}
static struct fwnode_handle *fwnode_graph_get_next_endpoint(void *d,struct fwnode_handle *n){
    int i=n ? n->id+1 : 0;
    if(n)fwnode_handle_put(n);
    if(i==2)return NULL;
    nodes[i].refs++;
    return &nodes[i];
}
static struct fwnode_handle *fwnode_graph_get_remote_port_parent(struct fwnode_handle *n){
    assert(n->refs==1);
    sensors[n->id].refs++;
    return &sensors[n->id];
}
static int front_armed, tele_armed;
static bool policy_front(void){ return front_armed; }
static bool policy_tele(void){ return tele_armed; }
static bool policy_shared(void){ return front_armed || tele_armed; }
static void *__symbol_get(const char *name){
    if (!strcmp(name, "s5k_cis_front_main_armed")) return (void *)policy_front;
    if (!strcmp(name, "s5k_cis_rear_tele_armed")) return (void *)policy_tele;
    if (!strcmp(name, "s5k_cis_shared_tele_front_armed")) return (void *)policy_shared;
    return NULL;
}
static void __symbol_put(const char *name){ (void)name; }
struct device_node { int id; };
static struct device_node of_nodes[2]={{0},{1}};
static struct device_node *to_of_node(struct fwnode_handle *n){ return &of_nodes[n->id]; }
/* node 0 models the 3M3 endpoint (needs the rear_tele policy); node 1 models
   the 3J1 endpoint (needs the front_main policy). */
static int of_device_is_compatible(struct device_node *np, const char *compat){
    if (np->id == 0) return !strcmp(compat, "samsung,s5k3m3");
    return !strcmp(compat, "samsung,s5k3j1");
}
#define dev_fwnode(d) (d)
#define dev_err_probe(d,e,...) (e)
#define devm_kcalloc(d,n,s,g) calloc(n,s)
#define devm_kzalloc(d,s,g) calloc(1,s)
#define devm_add_action_or_reset(d,f,r) (0)
#define v4l2_fwnode_endpoint_parse(ep,x) ((x)->bus.mipi_csi2.num_data_lanes=(fail && (ep)->id ? 0 : 4),0)
#define V4L2_ASYNC_MATCH_FWNODE 1
#define csis_notify_bound 1
#define csis_notify_unbind 2
#define csis_notify_complete 3
""" + parser + r"""
int main(void){
    front_armed=1; tele_armed=1;
    for(fail=0;fail<=1;fail++){
        struct csis c={0};
        assert(csis_parse_dt(&c)==(fail ? -EINVAL : 0));
        assert(c.nr_sensors==2-fail);
        /* max_sensors is the parsed endpoint count, set before any matching. */
        assert(c.max_sensors==2 && c.remotes!=NULL);
        assert(nodes[0].refs==0 && nodes[1].refs==0);
        for(int i=0;i<c.nr_sensors;i++){
            struct v4l2_async_subdev *a=c.notifier.subdevs[i];
            assert(a->match.fwnode.fwnode==&sensors[i]);
            csis_put_remote(&sensors[i]);
            free(a);
        }
        free(c.notifier.subdevs);
        free(c.remotes);
    }
    /* The shared csis2 (17050000) only waits for the policy that is armed:
       front-only (3J1), tele-only (3M3), or both. */
    fail=0;
    {
        struct csis c={0};
        front_armed=1; tele_armed=0;
        assert(csis_parse_dt(&c)==0 && c.nr_sensors==2);
        assert(c.notifier.subdevs[0]->match.fwnode.fwnode==&sensors[0]);
        assert(c.notifier.subdevs[1]->match.fwnode.fwnode==&sensors[1]);
        csis_put_remote(&sensors[0]); csis_put_remote(&sensors[1]);
        free(c.notifier.subdevs[0]); free(c.notifier.subdevs[1]);
        free(c.notifier.subdevs); free(c.remotes);
    }
    {
        struct csis c={0};
        front_armed=0; tele_armed=1;
        assert(csis_parse_dt(&c)==0 && c.nr_sensors==2);
        assert(c.notifier.subdevs[0]->match.fwnode.fwnode==&sensors[0]);
        assert(c.notifier.subdevs[1]->match.fwnode.fwnode==&sensors[1]);
        csis_put_remote(&sensors[0]); csis_put_remote(&sensors[1]);
        free(c.notifier.subdevs[0]); free(c.notifier.subdevs[1]);
        free(c.notifier.subdevs); free(c.remotes);
    }
    {
        struct csis c={0};
        front_armed=1; tele_armed=1;
        assert(csis_parse_dt(&c)==0 && c.nr_sensors==2);
        for (int i=0;i<2;i++){ csis_put_remote(&sensors[i]); free(c.notifier.subdevs[i]); }
        free(c.notifier.subdevs); free(c.remotes);
    }
    return 0;
}
""")
        subprocess.run(['cc', '-Werror', '-o', str(c.with_suffix('')), str(c)], check=True)
        subprocess.run([str(c.with_suffix(''))], check=True)

    def test_downstream_controls(self):
        src = (ROOT / 'drivers/s10-camera-v4l2/s10-compat.h').read_text()
        helper = src[src.index('static inline s64 v4l2_get_link_freq'):src.index('/* link-freq menu')]
        cids = ''.join(line + '\n' for line in src.splitlines() if line.startswith('#define S10_CID_'))
        cids = '#define V4L2_CID_USER_BASE 0x00980900\n' + cids
        src = (ROOT / 'drivers/s10-camera-v4l2/s5k-cis.c').read_text()
        modes = src[src.index('static int s5k_get_fmt'):src.index('static int s5k_get_selection')]
        c = self.root / 'modes.c'
        c.write_text(r"""
#include <assert.h>
#include <errno.h>
typedef long long s64;
typedef int s32;
#define V4L2_CTRL_TYPE_INTEGER_MENU 9
#define V4L2_CID_LINK_FREQ 1
#define V4L2_SUBDEV_FORMAT_TRY 0
#define dev_err(...) ((void)0)
struct v4l2_ctrl {int type, minimum, maximum; unsigned int val; int index; const s64 *qmenu_int;};
struct device {int dummy;};
struct i2c_client {struct device dev;};
struct s5k_mode {unsigned width,height; s64 link_freq; int stream_mode;};
struct media_pad {void *entity; int busy;};
struct s5k_model {const char *name; const struct s5k_mode *modes; unsigned int num_modes;};
struct s5k {
    struct media_pad pad; struct {int *lock;} ctrl_handler;
    struct i2c_client *client;
    const struct s5k_model *model;
    const struct s5k_mode *mode;
    struct v4l2_ctrl *mode_select;
    int num_link_freqs;
    const s64 *link_freq_menu;
    struct v4l2_ctrl *link_freq;
};
struct v4l2_subdev {struct s5k *s; struct v4l2_ctrl *ctrl_handler;};
struct v4l2_subdev_pad_config {struct s5k_mode tried;};
struct v4l2_subdev_format {int which; struct s5k_mode format;};
static const struct s5k_mode options[]={{4032,3024,923000000,0},{2016,1512,676000000,1}};
#define media_entity_to_v4l2_subdev(e) (e)
#define v4l2_ctrl_find(h,id) (h)
#define v4l2_ctrl_g_ctrl(c) ((c)->index)
#define media_pad_is_streaming(p) ((p)->busy)
#define __v4l2_ctrl_s_ctrl(c,i) ((c)->index=(i),0)
#define to_s5k(sd) ((sd)->s)
#define v4l2_subdev_get_try_format(sd,c,p) (&(c)->tried)
#define s5k_find_mode(s,w,h) (&options[(w)==2016])
#define s5k_fill_format(s,m,f) (*(f)=*(m))
#define mutex_lock(l) ((void)0)
#define mutex_unlock(l) ((void)0)
static int range_result;
#define s5k_mode_ranges(s,m) (range_result)
""" + cids + helper + modes + r"""
int main(void) {
    const s64 menu[]={923000000,676000000};
    struct v4l2_ctrl freq={9,0,1,0,0,menu};
    struct i2c_client client={0};
    struct s5k_model model={"s5k2l4",options,2};
    struct v4l2_ctrl msel={0,0,2,0,0,0};
    struct s5k s={.mode=options,.client=&client,.model=&model,
                  .num_link_freqs=2,.link_freq_menu=menu,
                  .link_freq=&freq,.mode_select=&msel};
    struct v4l2_subdev sd={&s,&freq};
    /* The private receiver-contract CIDs must not collide with the legacy
       V4L2 user controls (USER_BASE+16 == V4L2_CID_GAMMA, +17 == V4L2_CID_EXPOSURE). */
    assert(V4L2_CID_USER_BASE + 16 != S10_CID_PD_TAIL_W);
    assert(V4L2_CID_USER_BASE + 17 != S10_CID_PD_TAIL_H);
    struct v4l2_subdev_pad_config file={0};
    struct v4l2_subdev_format fmt={0,{2016,1512,0}};
    s.pad.entity=&sd;
    /* MODE_SELECT=0: historical nearest-match first-wins selection. */
    assert(!s5k_set_fmt(&sd,&file,&fmt) && file.tried.width==2016 && s.mode==options);
    assert(v4l2_get_link_freq(&s.pad,10,8)==923000000);
    fmt.which=1;
    assert(!s5k_set_fmt(&sd,&file,&fmt) && s.mode==options+1);
    file.tried.width=0;
    assert(!s5k_get_fmt(&sd,&file,&fmt) && fmt.format.width==2016);
    assert(v4l2_get_link_freq(&s.pad,10,8)==676000000);
    s.pad.busy=1; fmt.format.width=4032;
    assert(s5k_set_fmt(&sd,&file,&fmt)==-EBUSY && s.mode==options+1);
    freq.index=2;
    assert(v4l2_get_link_freq(&s.pad,10,8)==-ERANGE);
    /* A range-programming failure must not commit the new active mode or
       advance the link-frequency control. */
    s.pad.busy=0; s.mode=options; freq.index=0; range_result=-EINVAL;
    fmt.which=1; fmt.format.width=2016; fmt.format.height=1512;
    assert(s5k_set_fmt(&sd,&file,&fmt)==-EINVAL && s.mode==options && freq.index==0);
    /* MODE_SELECT pins an exact array slot (val-1). */
    range_result=0; msel.val=2;
    fmt.which=1; fmt.format.width=2016; fmt.format.height=1512;
    assert(!s5k_set_fmt(&sd,&file,&fmt) && s.mode==options+1 && freq.index==1);
    /* Pinned geometry mismatch is rejected, never silently substituted. */
    s.mode=options; freq.index=0;
    fmt.format.width=4032; fmt.format.height=3024;
    assert(s5k_set_fmt(&sd,&file,&fmt)==-EINVAL && s.mode==options);
    /* Out-of-range slot pin is rejected. */
    msel.val=3;
    assert(s5k_set_fmt(&sd,&file,&fmt)==-EINVAL);
    /* Slot 0 (ENUM_ONLY in production): TRY accepts the exact geometry,
       active streaming refuses because stream_mode==0. */
    msel.val=1; file.tried.width=0; fmt.which=0;
    assert(!s5k_set_fmt(&sd,&file,&fmt) && file.tried.width==4032);
    fmt.which=1; fmt.format.width=4032; fmt.format.height=3024;
    assert(s5k_set_fmt(&sd,&file,&fmt)==-EOPNOTSUPP && s.mode==options);
    /* Receiver-contract export read path: the CSIS fetches PD_TAIL_W/H from
       the remote sensor handler through s10_remote_user_ctrl. */
    freq.index=1; s32 tv=-1;
    assert(s10_remote_user_ctrl(&s.pad, S10_CID_PD_TAIL_W, &tv)==0 && tv==1);
    return 0;
}
""")
        subprocess.run(['cc', '-std=c11', '-Wall', '-Werror', '-o', str(c.with_suffix('')), str(c)], check=True)
        subprocess.run([str(c.with_suffix(''))], check=True)

    def test_power_faults(self):
        # Compile the actual power functions with a faulting host shim. The
        # shim asserts resource order on each call and balance after unwind.
        src = (ROOT / 'drivers/s10-camera-v4l2/s5k-cis.c').read_text()
        start = src.index('static int s5k_power_on')
        power = src[start:src.index('/* -----', start)]
        c = self.root / 'power.c'
        c.write_text(SHIM + power + MAIN)
        subprocess.run(['cc', '-std=c11', '-Wall', '-Werror', '-o', str(c.with_suffix('')), str(c)], check=True)
        subprocess.run([str(c.with_suffix(''))], check=True)


SHIM = r"""
#include <assert.h>
#include <stdbool.h>
#include <errno.h>
#include <string.h>
#define S5K_XCLK_FREQ 26000000
#define dev_err(...) ((void)0)
struct s5k_model { int mux_state, num_supplies, retention_uv, reset_before_clk;
                    int mux_delay_us, shared_mclk; const unsigned short *supply_delays; };
struct s5k {
    struct s5k_model *model;
    struct { const char *supply; int consumer; } supplies[2];
    int enabled, mux_selected, mux, pins, pins_idle, pins_active, i2c_pins,
        i2c_on, i2c_off, reset, xclk, mclk_mux;
    bool mclk_mux_enabled;
    int ois_reset, ois_reset_valid, shared_mclk_held;
};
#define mutex_lock(l) ((void)(l))
#define mutex_unlock(l) ((void)(l))
static void gpio_set_value_cansleep(int g, int v) { (void)g; (void)v; }
struct v4l2_subdev {struct s5k *s;};
struct device {struct v4l2_subdev sd;};
#define dev_get_drvdata(dev) (&(dev)->sd)
#define to_s5k(sd) ((sd)->s)
static int fail, step, refs, mux, pins, bus, reset, clocked, gate, rate;
static int fault(void) {return ++step == fail ? -EIO : 0;}
static int xcalls, mcalls, rcalls[3];
static int mux_control_select(int m,int v) {if(fault())return -EIO; mux++; return 0;}
static void mux_control_deselect(int m) {assert(mux==1); mux--;}
static int regulator_set_voltage(int c,int l,int h) {assert(l==1025000 && h==l); return fault();}
static int regulator_enable(int c) {if(fault())return -EIO; refs++; return 0;}
static void regulator_disable(int c) {assert(refs>0); refs--;}
static int pinctrl_select_state(int p,int state) {
    if(state && fault())return -EIO;
    if(p==1){if(state)assert(bus); pins=state;}else bus=state;
    return 0;
}
static void gpiod_set_value_cansleep(int r,int val) {if(!val)assert(gate); reset=val;}
static int clk_prepare_enable(int c) {
    assert(pins && bus && refs==2);
    if(c==1) {
        if(fail && step+1==fail){step++; return -EIO;}
        xcalls++;
        clocked++;
    } else {
        if(fail && step+1==fail){step++; return -EIO;}
        mcalls++;
        assert(clocked && rate);
        gate++;
    }
    return 0;
}
static int clk_set_rate(int c,int hz) {assert(clocked); if(fault())return -EIO; rate=hz;return 0;}
static int clk_get_rate(int c) {return fault()?0:rate;}
static void clk_disable_unprepare(int c) {
    /* 4.14 does not expose a balanced-enable precondition; track the driver's
       source/gate unwind explicitly with rcalls in the harness. */
    if(c==1){clocked--; rcalls[1]++;}else {gate--; rcalls[2]++;}
}
static void usleep_range(int a,int b){}
static void udelay(int a){}
"""
MAIN = r"""
int main(void) {
    struct s5k_model m={.num_supplies=2,.retention_uv=1025000};
    struct s5k s={.model=&m,.mux=1,.pins=1,.pins_active=1,.i2c_on=1,
                  .xclk=1,.mclk_mux=2,.supplies={{"retention",0},{"vddq",1}}};
    struct device d={{&s}};
    int stages=0;
    for(fail=0;fail<=stages;fail++){
        step=rate=0; reset=1; xcalls=mcalls=0; rcalls[1]=rcalls[2]=0;
        int ret=s5k_power_on(&d);
        if(!fail){assert(!ret && !reset && gate==1);stages=step;s5k_power_off(&d);}
        else { assert(ret<0); if(fail==8) continue; }
        assert(!s.enabled && !mux && !refs && reset && !pins && !bus && !clocked && !gate);
        assert(gate==0);
        assert(clocked==0);
        if(fail==8) assert(rcalls[1]==1 && rcalls[2]==0); /* gate fail: source only */
    }
    return 0;
}
"""

class SwitchArbitration(unittest.TestCase):
    """Offline fault and lease tests for the five-sensor switch contract."""

    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        root = self.root = Path(temp.name)
        for pth in (root / 'run', root / 'i2c', root / 'i2c/6-002d',
                    root / 'i2c/2-0010', root / 'i2c/6-0010', root / 'i2c/0-0010',
                    root / 'module/s5k_cis/parameters'):
            pth.mkdir(parents=True)
        self.saved = (runtime.SWITCH_DIR, runtime.SWITCH_MUTEX, runtime.SWITCH_OWNER, runtime.SWITCH_UID, runtime.BUS,
                      runtime.MODULE, runtime.verify_loaded, runtime.subdev_names,
                      runtime.write_sysfs, runtime.wait_driver, runtime.wait_unbound,
                      runtime.bound, runtime.open_camera_clients)
        runtime.open_camera_clients = lambda: []
        fence = root / 'module/exynos9820_csis/parameters'
        fence.mkdir(parents=True)
        (fence / 'handoff').write_text('N\n')
        runtime.SWITCH_DIR = str(root / 'run')
        runtime.SWITCH_UID = os.getuid()
        runtime.SWITCH_MUTEX = str(root / 'run/switch.lock')
        runtime.SWITCH_OWNER = str(root / 'run/owner.json')
        runtime.BUS = root
        runtime.MODULE = root / 'module'
        for name in ('rear_tele', 'front_main', 'front_aux'):
            (root / 'module/s5k_cis/parameters' / name).write_text('Y\n')
        runtime.verify_loaded = lambda: {
            '3m3': 'x', '3j1': 'x', '4ha': 'x', '3p9': 'x', '2l4': 'x'}
        runtime.subdev_names = lambda: [
            f'{sub} {dev}' for dev, sub in (('0-0010', 's5k2l4'), ('1-002d', 's5k3p9'),
                                             ('6-002d', 's5k3m3'), ('2-0010', 's5k3j1'), ('6-0010', 's5k4ha'))
            if runtime.bound('i2c', dev, 's5k-cis')]
        self.bound = set()
        def write_sysfs(path, val):
            dev = str(val).strip()
            if path.name == 'bind':
                assert dev not in self.bound, 'duplicate bind'
                self.bound.add(dev)
            else:
                assert dev in self.bound, f'unknown unbind {dev}'
                self.bound.remove(dev)
        runtime.write_sysfs = write_sysfs
        def wait_driver(bus, dev, driver):
            if dev not in self.bound:
                raise ValueError('no bind')
        def wait_unbound(dev):
            if dev in self.bound:
                raise ValueError('still bound')
        runtime.wait_driver = wait_driver
        runtime.wait_unbound = wait_unbound
        runtime.bound = lambda bus, dev, driver: dev in self.bound and driver == 's5k-cis'

    def tearDown(self):
        for key, value in zip(('SWITCH_DIR', 'SWITCH_MUTEX', 'SWITCH_OWNER', 'SWITCH_UID', 'BUS', 'MODULE',
                               'verify_loaded', 'subdev_names', 'write_sysfs',
                               'wait_driver', 'wait_unbound', 'bound', 'open_camera_clients'), self.saved):
            setattr(runtime, key, value)

    def test_switch_helpers_are_permission_neutral(self):
        # Only already-qualified nodes are mutable; no raw I2C, GPIO,
        # regulator or capture permission paths are introduced by switching.
        rt = (ROOT / 'services/nuxel-s10/bin/nuxel-camera-runtime').read_text()
        for path in ("'0-0010'", "'1-002d'", "'6-002d'", "'2-0010'", "'6-0010'"):
            self.assertIn(path, rt)
        self.assertNotIn("'/dev/i2c", rt)
        self.assertNotIn("'/dev/gpio", rt)
        self.assertNotIn("'/sys/class/regulator", rt)
        self.assertIn("BUS / 'i2c/drivers/s5k-cis/", rt)
        self.assertIn("SWITCH_OWNER", rt)

    def test_clock_arbitration_prevents_stuck_resources(self):
        src = (ROOT / 'drivers/s10-camera-v4l2/s5k-cis.c').read_text()
        self.assertIn('static DEFINE_MUTEX(s5k_arbitration_lock);', src)
        self.assertIn('mutex_trylock(&s5k_arbitration_lock)', src)
        self.assertIn('static struct s5k *s5k_stream_owner;', src)
        self.assertIn('s->mclk_mux_enabled', src)
        self.assertIn('pm_runtime_put_sync_suspend(dev)', src)
        self.assertIn('if (s->stream_active)\n\t\t\tret = -EBUSY;', src)
        self.assertIn('s5k_arbitration_release(s);\n\t\treturn ret;', src)
        cs = (ROOT / 'drivers/s10-camera-v4l2/exynos9820-csis.c').read_text()
        self.assertIn('Never publish the next streaming client until the IRQ owner', cs)
        self.assertGreaterEqual(cs.count('\tc->running = false;'), 2)
        self.assertIn('spin_lock_irqsave(&c->qlock, flags);\n\tc->running = false;', cs)

    def test_driver_stream_lease_and_fault_unwind(self):
        """Execute the real arbitration and s_stream functions with CCF-like faults."""
        src = (ROOT / 'drivers/s10-camera-v4l2/s5k-cis.c').read_text()
        lk = src[src.index('static DEFINE_MUTEX(s5k_arbitration_lock);'):src.index('static int s5k_power_on')]
        sstream = src[src.index('static int s5k_s_stream'):src.index('static int s5k_enum_mbus_code')]
        c = self.root / 'lease.c'
        head = r"""
#include <assert.h>
#include <stdbool.h>
#include <stddef.h>
#include <errno.h>
typedef unsigned int u32;
typedef unsigned short u16;
struct device {void *data;};
struct i2c_adapter {unsigned int nr; struct device dev;};
struct i2c_client {unsigned int addr; struct i2c_adapter *adapter; struct device dev;};
struct mux_control {int x;};
struct s5k_mode {bool stream_mode; const void *regs; unsigned int num_regs;};
struct s5k_model {bool shared_mclk; int mux_state; unsigned int mux_delay_us; int data_lanes;};
struct v4l2_subdev {struct s5k *s;};
struct s5k {struct v4l2_subdev sd; struct i2c_client *client; const struct s5k_model *model;
    struct mux_control *mux; const struct s5k_mode *mode; struct {int *lock;} ctrl_handler;
    bool stream_active;};
static int lock_held, pmget, pmput, fail;
/* mutex_lock is the ctrl_handler lock, not the arbitration mutex. */
static int ctrl_held;
#define to_s5k(sd) ((sd)->s)
static int s5k_start_streaming(struct s5k *s);
static int s5k_stop_streaming(struct s5k *s);
#define DEFINE_MUTEX(x) int x
#define mutex_trylock(m) ((void)(m), lock_held ? 0 : (lock_held = 1, 1))
#define mutex_unlock(m) do { if ((void *)(m) == (void *)&s5k_arbitration_lock) { assert(lock_held); lock_held = 0; } else { if ((void *)(m) == (void *)&ctrl_held) { assert(ctrl_held); ctrl_held = 0; } } } while (0)
#define mutex_lock(m) do { if ((void *)(m) == (void *)&s5k_arbitration_lock) { assert(!lock_held); lock_held=1; } else { assert(!ctrl_held); ctrl_held=1; } } while (0)
#define pm_runtime_suspended(d) (1)
#define i2c_adapter_id(a) ((a)->nr)
#define dev_err(...) ((void)0)
#define pm_runtime_resume_and_get(d) (pmget++, fail == 1 ? -EIO : 0)
#define pm_runtime_put_sync(d) (pmput++, 0)
#define pm_runtime_put_autosuspend(d) (pmput++, 0)
"""
        tail = r"""
int main(void) {
    struct s5k_mode mo = {.stream_mode = true, .regs = (void *)1, .num_regs = 1};
    struct s5k_model m = {.shared_mclk = true, .mux_state = -1};
    struct s5k sa = {0}, sb = {0};
    struct v4l2_subdev a = {&sa}, b = {&sb};
    sa.ctrl_handler.lock = sb.ctrl_handler.lock = &ctrl_held;
    sa.sd = a; sb.sd = b; sa.model = sb.model = &m; sa.mode = sb.mode = &mo;
    assert(s5k_s_stream(&a, 1) == 0 && !lock_held && sa.stream_active);
    assert(s5k_s_stream(&b, 1) == -EBUSY && sa.stream_active);
    assert(s5k_s_stream(&a, 1) == -EBUSY && sa.stream_active);
    assert(s5k_s_stream(&a, 0) == 0 && !lock_held && !sa.stream_active);
    for (fail = 1; fail <= 3; fail++) {
        assert(s5k_s_stream(&a, 1) < 0 && !lock_held && !sa.stream_active);
        assert(pmget == pmput);
    }
    fail = 0;
    assert(s5k_s_stream(&b, 1) == 0 && !lock_held && sb.stream_active);
    assert(s5k_s_stream(&b, 0) == 0 && !lock_held && !sb.stream_active);
    return 0;
}
"""
        mid = '''\nstatic int s5k_start_streaming(struct s5k *s) {\n    int ret = s5k_arbitration_acquire(s); if (ret) return ret;\n    pmget++; if (fail == 1) { pmput++; s5k_arbitration_release(s); return -EIO; }\n    if (fail == 2) { pmput++; s5k_arbitration_release(s); return -EIO; }\n    if (fail == 3) { pmput++; s5k_arbitration_release(s); return -EIO; }\n    return 0;\n}\nstatic int s5k_stop_streaming(struct s5k *s) { pmput++; return 0; }\n'''
        c.write_text(head + lk + '\n' + mid + sstream + tail)
        subprocess.run(['cc', '-std=c11', '-Wall', '-Werror', '-o', str(c.with_suffix('')), str(c)], check=True)
        subprocess.run([str(c.with_suffix(''))], check=True)

    def test_all_switches_and_concurrent_lease(self):
        self.bound.update(('0-0010', '1-002d', '6-0010'))
        for sensor in ('front_aux', 'front_main', 'rear_tele', 'rear_main', 'rear_wide',
                       'rear_main', 'front_main', 'rear_tele', 'front_aux'):
            lease = runtime.acquire_switch(sensor)
            dev = runtime.SWITCHES[sensor][0]
            self.assertIn(dev, self.bound)
            if sensor == 'rear_tele':
                self.assertNotIn('0-0010', self.bound)
            if sensor == 'front_main':
                self.assertNotIn('6-0010', self.bound)
            if sensor == 'front_aux':
                self.assertNotIn('2-0010', self.bound)
            self.assertTrue(runtime.switch_status()['busy'])
            with self.assertRaisesRegex(ValueError, 'camera busy'):
                runtime.acquire_switch('rear_main' if sensor != 'rear_main' else 'rear_tele')
            runtime.release_switch(lease, sensor)
            self.assertFalse(runtime.switch_status()['busy'])
        # The last lease was front_aux; the restore-complement must have
        # re-bound the default rear-main (2L4) so a displaced sensor is never
        # left unbound, while 3M3 stays inactive and the front pair remains
        # mutually exclusive.
        self.assertEqual(self.bound, {'0-0010', '1-002d', '6-0010'})

    def test_tele_front_main_front_aux_restores_rear_main(self):
        """Phase E: tele -> front_main -> front_aux must restore the default
        conflict-free set instead of leaving rear_main unbound."""
        self.bound.update(('0-0010', '1-002d', '6-0010'))
        for sensor in ('rear_tele', 'front_main', 'front_aux'):
            lease = runtime.acquire_switch(sensor)
            self.assertIn(runtime.SWITCHES[sensor][0], self.bound)
            runtime.release_switch(lease, sensor)
        self.assertIn('0-0010', self.bound, 'rear_main must be restored')
        self.assertIn('1-002d', self.bound)
        self.assertIn('6-0010', self.bound)
        self.assertNotIn('6-002d', self.bound)
        self.assertNotIn('2-0010', self.bound)
        # And the restored set is the same as the boot default after the next
        # switch cycle too (restoration is idempotent).
        lease = runtime.acquire_switch('front_aux')
        runtime.release_switch(lease, 'front_aux')
        self.assertEqual(self.bound, {'0-0010', '1-002d', '6-0010'})

    def test_unarmed_endpoint_is_rejected_without_unbinding(self):
        self.bound.update(('0-0010', '1-002d', '6-0010'))
        (self.root / 'module/s5k_cis/parameters/rear_tele').write_text('N\n')
        with self.assertRaisesRegex(ValueError, 'armed by the boot policy'):
            runtime.acquire_switch('rear_tele')
        self.assertIn('0-0010', self.bound)
        self.assertNotIn('6-002d', self.bound)
        self.assertFalse(runtime.switch_status()['busy'])

    def test_old_restore_cannot_unbind_live_lease_and_rolls_back_failed_bind(self):
        """A live flock fences old hand-off flags; a failed switch bind restores peer."""
        self.bound.update(('0-0010', '1-002d', '6-0010'))
        lease = runtime.acquire_switch('front_aux')
        with self.assertRaisesRegex(ValueError, 'camera busy'):
            runtime._require_idle()
        runtime.release_switch(lease, 'front_aux')
        runtime._require_idle()

        # Simulate the new endpoint bind rejecting before it becomes bound.
        old_write = runtime.write_sysfs
        def fail_bind(path, val):
            if path.name == 'bind' and str(val).strip() == '6-002d':
                raise OSError('injected bind failure')
            old_write(path, val)
        runtime.write_sysfs = fail_bind
        try:
            with self.assertRaisesRegex(OSError, 'injected bind failure'):
                runtime.acquire_switch('rear_tele')
        finally:
            runtime.write_sysfs = old_write
        self.assertEqual(self.bound, {'0-0010', '1-002d', '6-0010'})
        self.assertFalse(runtime.switch_status()['busy'])

    def test_pipeline_wrapper_preserves_core_ownership(self):
        hdr = (ROOT / 'drivers/s10-camera-v4l2/s10-compat.h').read_text()
        st = hdr.index('static inline int video_device_pipeline_start')
        fn = hdr[st:hdr.index('\n}\n', st) + 3]
        c = self.root / 'pipeline.c'
        c.write_text(r'''
#include <assert.h>
struct media_pipeline { int streaming_count; void *bitmap; };
struct media_entity { struct media_pipeline *pipe; };
struct video_device { struct media_entity entity; };
static int result;
static struct media_pipeline *observed;
static int media_pipeline_start(struct media_entity *e, struct media_pipeline *p) {
    observed=p; if (!result) e->pipe=p; return result;
}
''' + fn + r'''
int main(void) {
    struct video_device v={0};
    struct media_pipeline p={1,(void*)1};
    assert(!video_device_pipeline_start(&v,&p));
    assert(observed==&p && v.entity.pipe==&p);
    result=-16;
    assert(video_device_pipeline_start(&v,&p)==-16);
    assert(p.streaming_count==1 && p.bitmap==(void*)1 && v.entity.pipe==&p);
    return 0;
}
''')
        subprocess.run(['cc', '-std=c11', '-Wall', '-Werror', '-o', str(c.with_suffix('')), str(c)], check=True)
        subprocess.run([str(c.with_suffix(''))], check=True)

    def test_open_client_or_missing_fence_refuses_before_mutation(self):
        self.bound.update(('0-0010', '1-002d', '6-0010'))
        before = self.bound.copy()
        runtime.open_camera_clients = lambda: [123]
        with self.assertRaisesRegex(ValueError, 'close native camera clients'):
            runtime.acquire_switch('rear_tele')
        self.assertEqual(self.bound, before)
        fence = runtime.MODULE / 'exynos9820_csis/parameters/handoff'
        self.assertEqual(fence.read_text(), 'N\n')
        fence.unlink()
        with self.assertRaisesRegex(ValueError, 'lacks the kernel handoff fence'):
            runtime.acquire_switch('rear_tele')
        self.assertEqual(self.bound, before)
        self.assertFalse(runtime.switch_status()['busy'])

    def test_shared_receiver_peer_rollback(self):
        self.bound.update(('0-0010', '1-002d', '2-0010'))
        before = self.bound.copy()
        original = runtime.write_sysfs
        def fail_bind(path, value):
            if path.name == 'bind' and value == '6-002d':
                raise OSError('injected tele bind failure')
            original(path, value)
        runtime.write_sysfs = fail_bind
        with self.assertRaisesRegex(OSError, 'injected tele bind failure'):
            runtime.acquire_switch('rear_tele')
        self.assertEqual(self.bound, before)
        runtime.write_sysfs = original
        lease = runtime.acquire_switch('rear_tele')
        self.assertEqual(self.bound, {'1-002d', '6-002d'})
        runtime.release_switch(lease, 'rear_tele')

    def test_csis_shared_sink_link_is_enabled(self):
        cs = (ROOT / 'drivers/s10-camera-v4l2/exynos9820-csis.c').read_text()
        block = cs[cs.index('static int csis_notify_complete'):cs.index('static void csis_put_remote')]
        self.assertIn('csis_select_active_link(c);', block)
        self.assertIn('csis_create_sensor_link(sd, &c->pads[CSIS_PAD_SINK], 0)', block)
        select = cs[cs.index('static int csis_select_active_link'):cs.index('static int csis_notify_bound')]
        self.assertIn('MEDIA_LNK_FL_ENABLED', select)
        self.assertIn('c->active_remote', select)

    def test_no_permission_widening_or_capture_claim(self):
        src = (ROOT / 'services/nuxel-s10/bin/nuxel-camera-runtime').read_text()
        for sensor in ('rear_main', 'rear_wide', 'rear_tele', 'front_main', 'front_aux'):
            self.assertIn(sensor, src)
        self.assertNotIn('chmod', src)
        self.assertNotIn('chown', src)
        self.assertNotIn('os.system', src)
        self.assertIn('--status', src)
        self.assertIn('pass_fds=(lease.fileno(),)', src)


if __name__ == '__main__':
    unittest.main()


class TelephotoPolicy(unittest.TestCase):
    """Offline checks for the guarded rev26 S5K3M3 hand-off contract."""

    def test_exact_endpoint_and_vendor_power_contract(self):
        src = (ROOT / 'drivers/s10-camera-v4l2/s5k-cis.c').read_text()
        # 3M3 supply order mirrors stock fimc-is-device-module-3m3.c NORMAL ON.
        self.assertIn('"pre", "avdd", "dvdd",\n\t"VDDAF_2.8V_SUB", '
                      '"VDD_VM_2.8V_OIS", "VDDD_1.8V_OIS",\n\t"VDDIO_1.8V_CAM", '
                      '"VDDIO_1.8V_FRONTSUB", "iovdd",', src)
        self.assertIn('.supply_delays = s5k3m3_supply_delays', src)
        self.assertIn('.mux_delay_us = 2000', src)
        self.assertIn('.ois_reset_node = "/fimc-is_sensor_3m3@5A"', src)
        self.assertIn('.shared_mclk = true', src)
        # 3M3 may only be activated on the exact rev26 adapter-6 address-0x2d
        # endpoint, and only with the explicit rear_tele policy.
        self.assertIn('rear_tele && of_device_get_match_data(dev) == &s5k3m3_model &&',
                      src)
        self.assertIn('client->addr == 0x2d && i2c_adapter_id(client->adapter) == 6',
                      src)
        self.assertIn('module_param(rear_tele, bool, 0644)', src)
        # The runtime arms the module policy and only hands the shared pin
        # over after unbinding the 2L4 owner.
        rt = (ROOT / 'services/nuxel-s10/bin/nuxel-camera-runtime').read_text()
        self.assertIn("write_sysfs(BUS / 'i2c/drivers/s5k-cis/unbind', '0-0010')", rt)
        self.assertIn("write_sysfs(BUS / 'i2c/drivers/s5k-cis/bind', '6-002d')", rt)
        self.assertIn("require(not bound('i2c', '6-002d', 's5k-cis'), '6-002d is already bound')",
                      rt)
        self.assertIn("tele_shared_clock_param(True)", rt)
        self.assertIn("tele_shared_clock_param(False)", rt)
        self.assertIn("SENSOR_3M3 = 'a81850194e95b5e9f072f16d500a174ad305585af418e1bca00c26dd92422814'", rt)
        # 3M3 CSIS stream contract is source-backed (config_module_3m3[5]).
        cs = (ROOT / 'drivers/s10-camera-v4l2/exynos9820-csis.c').read_text()
        self.assertIn('case CSIS_SENSOR_3M3:', cs)
        self.assertIn('if (lanes != 4 || link_freq != 598000000)', cs)
        self.assertIn('return (width == 2016 && height == 1512)', cs)
        self.assertIn('ISP_DUAL_PIXEL | (MIPI_DT_RAW10 << 2) | 1', cs)
        self.assertIn('c->tail_h) << 16) | c->tail_w', cs)
        # Mission 09 qualifies the front S5K3J1 on the same csis2 receiver
        # (Aux), so the shared notifier must wait for it. Mission 10 adds the
        # S5K4HA on its own receiver (17090000); every endpoint is gated by
        # its explicit policy getter so an unarmed endpoint never holds
        # notifier complete() open.
        supported = cs[cs.index('csis_endpoint_supported'):cs.index('csis_parse_dt')]
        self.assertIn('static bool csis_endpoint_supported(struct fwnode_handle *ep)', cs)
        self.assertIn('"samsung,s5k3j1"', supported)
        self.assertIn('of_device_is_compatible(np, "samsung,s5k4ha") &&', supported)
        self.assertIn('csis_policy_armed("s5k_cis_front_aux_armed")', supported)
        self.assertIn('csis_policy_armed("s5k_cis_shared_tele_front_armed")', supported)

    def test_front_s5k3j1_policy(self):
        """Offline checks for the guarded rev26 2-0010 S5K3J1 contract."""
        src = (ROOT / 'drivers/s10-camera-v4l2/s5k-cis.c').read_text()
        # Stock fimc-is-device-module-3j1.c NORMAL ON rails (node phandles
        # first, then the vendor typeless VT/FRONTSUB rails, fail-closed).
        self.assertIn('"VDDA_2.95V_VT", "VDDD_1.05V_VT", "VDDIO_1.8V_VT",\n'
                      '\t"VDDIO_1.8V_FRONTSUB", "VDDIO_1.8V_SUB",',
                      src)
        self.assertIn('.supply_delays = s5k3j1_supply_delays', src)
        # 3J1 may only be activated on the exact rev26 adapter-2 address-0x10
        # endpoint (2-0010), and only with the explicit front_main policy.
        self.assertIn('front_main && of_device_get_match_data(dev) == &s5k3j1_model &&', src)
        self.assertIn('client->addr == 0x10 && i2c_adapter_id(client->adapter) == 2', src)
        self.assertIn('module_param(front_main, bool, 0644)', src)
        # The 3J1 .s5k "master" table is the vendor AF init, not written by
        # the native stream path.
        self.assertIn('.has_master = false,', src[src.index('static const struct s5k_model s5k3j1_model'):
                                                  src.index('static const struct s5k_model s5k2l4_model')])
        # 3J1 CSIS stream contract is source-backed (config_module_3j1[2]),
        # VC_ONLY/PD_NONE sharing the 3P9 receiver register model.
        cs = (ROOT / 'drivers/s10-camera-v4l2/exynos9820-csis.c').read_text()
        self.assertIn('case CSIS_SENSOR_3J1:', cs)
        self.assertIn('if (link_freq != 903500000)', cs)
        self.assertIn('(width == 1824 && height == 1368)', cs)
        self.assertIn('} else if (c->pd_tail) {', cs)
        self.assertIn('writel(ISP_QUAD_PIXEL | (MIPI_DT_RAW10 << 2) | 1,', cs)
        self.assertIn('writel((c->tail_h << 16) | c->tail_w,', cs)
        # Runtime hand-off: 2-0010 is the physical client name for adapter 2.
        rt = (ROOT / 'services/nuxel-s10/bin/nuxel-camera-runtime').read_text()
        self.assertIn("front_shared_clock_param", rt)
        self.assertIn("'2-0010'", rt)
        self.assertIn("'front_main'", rt)


class FrontAuxPolicy(unittest.TestCase):
    """Offline checks for the guarded rev26 6-0010 S5K4HA contract."""

    def test_s5k4ha_model_and_power_contract(self):
        src = (ROOT / 'drivers/s10-camera-v4l2/s5k-cis.c').read_text()
        # Stock fimc-is-device-module-4ha.c NORMAL ON: node rails, then the
        # three vendor FRONTSUB rails resolved by exact regulator name.
        self.assertIn('"VDDA_2.8V_FRONTSUB", "VDDD_1.2V_FRONTSUB", '
                      '"VDDIO_1.8V_FRONTSUB",', src)
        self.assertIn('.supply_delays = s5k4ha_supply_delays', src)
        model = src[src.index('static const struct s5k_model s5k4ha_model'):
                    src.index('static const struct s5k_model s5k2l4_model')]
        self.assertIn('.model_id = 0x48ab', model)
        self.assertIn('.data_lanes = 2', model)
        self.assertIn('.rev_addr = 0x0018, .rev_bytes = 1, .rev_value = 0x04', model)
        self.assertIn('.reset_before_clk = true', model)
        self.assertIn('.has_master = false', model)
        # 4HA may only be activated on the exact rev26 adapter-6/address-0x10
        # endpoint (6-0010) and only with the explicit front_aux policy.
        self.assertIn('front_aux && of_device_get_match_data(dev) == &s5k4ha_model &&', src)
        self.assertIn('client->addr == 0x10 && i2c_adapter_id(client->adapter) == 6', src)
        self.assertIn('module_param(front_aux, bool, 0644)', src)
        # 977 Mbit/s per lane -> the V4L2 half-rate DDR link frequency.
        self.assertIn('278200000, 488500000,', src)
        self.assertNotIn('278200000, 977000000', src)
        cs = (ROOT / 'drivers/s10-camera-v4l2/exynos9820-csis.c').read_text()
        self.assertIn('case CSIS_SENSOR_4HA:', cs)
        self.assertIn('return lanes == 2 && link_freq == 488500000 &&', cs)
        self.assertIn('height == 2326 || height == 1746', cs)
        self.assertIn('samsung,phy-split-2lane', cs)
        self.assertIn('csis_phy_configure_split2', cs)
        self.assertIn('csis_policy_armed("s5k_cis_front_aux_armed")', cs)
        rt = (ROOT / 'services/nuxel-s10/bin/nuxel-camera-runtime').read_text()
        self.assertIn("'front_aux'", rt)
        self.assertIn("'6-0010'", rt)
        self.assertIn("SENSOR_4HA = '07cb8b887dd8bef20594874d7e37b2ffd07869d5911694978b839536720ac48d'", rt)
        self.assertIn('--front-aux-restore', rt)
