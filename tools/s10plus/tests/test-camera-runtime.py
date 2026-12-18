#!/usr/bin/env python3
"""Exercise the rev26 power path and the clean-boot checks without hardware."""
import importlib.machinery
import importlib.util
from pathlib import Path
import struct
import subprocess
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
#include <stdlib.h>
struct fwnode_handle {int refs, id;};
struct v4l2_fwnode_endpoint {struct {struct {int num_data_lanes;} mipi_csi2;} bus;};
struct v4l2_async_subdev {int match_type; struct {struct {void *fwnode;} fwnode;} match;};
struct v4l2_subdev {int id;};
struct csis {unsigned lanes,nr_sensors,max_sensors; void *dev;
    struct v4l2_subdev **remotes;
    struct {struct v4l2_async_subdev **subdevs; int num_subdevs,bound,unbind,complete;} notifier;};
static struct fwnode_handle nodes[2]={{0,0},{0,1}}, sensors[2];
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
    return 0;
}
""")
        subprocess.run(['cc', '-Werror', '-o', str(c.with_suffix('')), str(c)], check=True)
        subprocess.run([str(c.with_suffix(''))], check=True)

    def test_downstream_controls(self):
        src = (ROOT / 'drivers/s10-camera-v4l2/s10-compat.h').read_text()
        helper = src[src.index('static inline s64 v4l2_get_link_freq'):src.index('/* link-freq menu')]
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
struct v4l2_ctrl {int type, minimum, maximum, index; const s64 *qmenu_int;};
struct s5k_mode {unsigned width,height; s64 link_freq;};
struct media_pad {void *entity; int busy;};
struct s5k {
    struct media_pad pad; struct {int lock;} ctrl_handler;
    const struct s5k_mode *mode;
    int num_link_freqs;
    const s64 *link_freq_menu;
    struct v4l2_ctrl *link_freq;
};
struct v4l2_subdev {struct s5k *s; struct v4l2_ctrl *ctrl_handler;};
struct v4l2_subdev_pad_config {struct s5k_mode tried;};
struct v4l2_subdev_format {int which; struct s5k_mode format;};
static const struct s5k_mode options[]={{4032,3024,923000000},{2016,1512,676000000}};
#define media_entity_to_v4l2_subdev(e) (e)
#define v4l2_ctrl_find(h,id) (h)
#define v4l2_ctrl_g_ctrl(c) ((c)->index)
#define media_pad_is_streaming(p) ((p)->busy)
#define __v4l2_ctrl_s_ctrl(c,i) ((c)->index=(i),0)
#define to_s5k(sd) ((sd)->s)
#define v4l2_subdev_get_try_format(sd,c,p) (&(c)->tried)
#define s5k_find_mode(s,w,h) (&options[(w)==2016])
#define s5k_fill_format(s,m,f) (*(f)=*(m))
#define s5k_mode_ranges(s,m) ((void)0)
#define mutex_lock(l) ((void)0)
#define mutex_unlock(l) ((void)0)
""" + helper + modes + r"""
int main(void) {
    const s64 menu[]={923000000,676000000};
    struct v4l2_ctrl freq={9,0,1,0,menu};
    struct s5k s={.mode=options,.num_link_freqs=2,.link_freq_menu=menu,.link_freq=&freq};
    struct v4l2_subdev sd={&s,&freq};
    struct v4l2_subdev_pad_config file={0};
    struct v4l2_subdev_format fmt={0,{2016,1512,0}};
    s.pad.entity=&sd;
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
struct s5k_model { int mux_state, num_supplies, retention_uv, reset_before_clk; };
struct s5k {
    struct s5k_model *model;
    struct { const char *supply; int consumer; } supplies[2];
    int enabled, mux_selected, mux, pins, pins_idle, pins_active, i2c_pins,
        i2c_on, i2c_off, reset, xclk, mclk_mux;
};
struct v4l2_subdev {struct s5k *s;};
struct device {struct v4l2_subdev sd;};
#define dev_get_drvdata(dev) (&(dev)->sd)
#define to_s5k(sd) ((sd)->s)
static int fail, step, refs, mux, pins, bus, reset, clocked, gate, rate;
static int fault(void) {return ++step == fail ? -EIO : 0;}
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
    if(fault())return -EIO;
    if(c==1) clocked++; else {assert(clocked && rate); gate++;}
    return 0;
}
static int clk_set_rate(int c,int hz) {assert(clocked); if(fault())return -EIO; rate=hz;return 0;}
static int clk_get_rate(int c) {return fault()?0:rate;}
static void clk_disable_unprepare(int c) {
    if(c==1){assert(!gate); clocked--;}else gate--;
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
        step=rate=0; reset=1;
        int ret=s5k_power_on(&d);
        if(!fail){assert(!ret && !reset && gate);stages=step;assert(stages==10);s5k_power_off(&d);}
        else assert(ret<0);
        assert(!s.enabled && !mux && !refs && reset && !pins && !bus && !clocked && !gate);
    }
    return 0;
}
"""

if __name__ == '__main__':
    unittest.main()
