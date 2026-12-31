#!/usr/bin/env python3
"""Execute the driver's actual IRQ/rate callbacks with a small MMIO/CCF model.

These are fault-injection tests, never physical camera evidence. The model tests
software ownership, W1C scope, IRQ disable depth and clock unwind; it cannot prove
hardware quiescence, packet reception, DMA ordering or physical timestamps.
"""
from pathlib import Path
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[3]
source = (ROOT / 'drivers/s10-camera-v4l2/exynos9820-csis.c').read_text()


def function(name):
    import re
    match = re.search(r'^static [^\n]+\b' + name + r'\(', source, re.M)
    assert match, name
    start = match.start()
    brace = source.index('{', match.end())
    depth = 1
    end = brace + 1
    while depth:
        depth += (source[end] == '{') - (source[end] == '}')
        end += 1
    return source[start:end]


registers = source[source.index('#define CSIS_CMN_CTRL'):source.index('/* ---- CSISX4 PDP DMA top')]
callbacks = '\n'.join(function(n) for n in (
    'rmw', 'csis_runtime_resume', 'csis_runtime_suspend', 'csis_csi_enable',
    'csis_quiesce_irqs', 'csis_sync_irqs', 'csis_fail_stream',
    'csis_dma_frame_end', 'csis_dma_irq', 'csis_csi_irq'))
shim = r'''
#include <assert.h>
#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>
#include <errno.h>
typedef uint32_t u32;
typedef uint64_t u64;
typedef uint64_t dma_addr_t;
typedef int irqreturn_t;
#define __iomem
#define BIT(n) (1U << (n))
#define GENMASK(h,l) ((~0U >> (31-(h))) & (~0U << (l)))
#define FIELD_GET(m,v) (((v) & (m)) >> __builtin_ctz(m))
#define lower_32_bits(v) ((u32)(v))
#define min(a,b) ((a)<(b)?(a):(b))
#define IRQ_HANDLED 1
#define V4L2_FIELD_NONE 1
#define VB2_BUF_STATE_DONE 1
#define VB2_BUF_STATE_ERROR 2
#define CSIS_BUS_HZ 400000000UL
#define CSIS_BUS_HZ_WIDE 533000000UL
#define CSIS_WIDE_LINE_PX 3024
#define CAL_ISPPRE_BUS_DIV 0x05000033
#define CAL_ISPPRE_BUS_USER 0x040100ce
#define CAL_ISPPRE_BUS_PARENT 0x0400001c
static unsigned int bus_hz;
static unsigned long csis_bus_hz_for_width(u32 width) {
    return width > CSIS_WIDE_LINE_PX ? CSIS_BUS_HZ_WIDE : CSIS_BUS_HZ;
}
enum { C_CSIS, C_DMA, C_TOP_DMA, C_MMU, C_BUS, C_NUM };
enum csis_sensor { CSIS_SENSOR_NONE = 0, CSIS_SENSOR_2L4,
    CSIS_SENSOR_3P9, CSIS_SENSOR_3M3, CSIS_SENSOR_3J1, CSIS_SENSOR_4HA };
static unsigned vc0_pixel_mode = 1, interleave = 2;
struct list_head { struct list_head *next, *prev; };
static void init_list(struct list_head *l) { l->next = l->prev = l; }
static void list_del(struct list_head *l) { l->prev->next=l->next; l->next->prev=l->prev; }
static void enqueue(struct list_head *h, struct list_head *n) {
    n->prev=h->prev; n->next=h; h->prev->next=n; h->prev=n;
}
#define list_first_entry_or_null(h,t,m) ((h)->next==(h)?NULL:(t *)((char *)(h)->next - offsetof(t,m)))
struct vb2_buf { u64 timestamp; int completed; };
struct csis_buffer {
    struct { struct vb2_buf vb2_buf; unsigned sequence, field; } vb;
    struct list_head list;
    dma_addr_t dma;
};
struct clk { unsigned long rate; int enables, fail; };
struct device { void *data; };
struct csis {
    struct device *dev;
    unsigned long old_div_rate, old_mux_rate, old_parent_rate;
    unsigned long bus_want;
    void *regs, *dma;
    struct clk *clk[C_NUM];
    unsigned long old_bus_rate;
    bool rate_set, running, fatal_error, irqs_quiesced;
    u32 fail_reason;
    unsigned int sensor; bool pd_tail; u32 tail_w, tail_h;
    unsigned lanes;
    int irq_csis, irq_dma, qlock, queue;
    unsigned num_slots, cur_slot, sequence;
    struct list_head queued;
    struct csis_buffer *slot[3];
    bool frame_error, frame_active;
    u64 frame_ts;
    unsigned long n_done, n_dropped, n_errors, n_csis_errors, n_rx_frames;
    u32 last_dma, last_dma_error, last_rx0, last_rx1;
    u32 dma_log[16], dma_log_idx;
};
static struct clk clocks[C_NUM];
static struct csis *active;
static u32 rx[512], dma[512];
static int depth[2], mmio_reads, done_count, snapshot_count;
static bool ccf_noop;
static u32 readl(void *p) {
    mmio_reads++;
    /* Receiver SW_RESET self-clears in this model. */
    if (p == (char *)rx + 4) *(u32 *)p &= ~BIT(1);
    return *(u32 *)p;
}
static void writel(u32 v, void *p) {
    if (p == (char *)rx + 0x14 || p == (char *)rx + 0x1c || p == (char *)dma + 0x408)
        *(u32 *)p &= ~v;
    else *(u32 *)p = v;
}
static void disable_irq_nosync(int irq) { depth[irq]++; }
static void synchronize_irq(int irq) { assert(depth[irq] == 1); }
#define spin_lock_irqsave(l,f) do { (f)=0; assert(!*(l)); *(l)=1; } while (0)
#define spin_unlock_irqrestore(l,f) do { (void)(f); assert(*(l)); *(l)=0; } while (0)
static void csis_snapshot(struct csis *c) { assert(c->qlock); snapshot_count++; }
static void vb2_queue_error(int *q) { (*q)++; }
static void vb2_buffer_done(struct vb2_buf *b, int state) {
    for (unsigned i=0; i<active->num_slots; i++)
        assert(&active->slot[i]->vb.vb2_buf != b); /* no still-armed return */
    assert(!b->completed); b->completed=state; done_count++;
}
static u64 ktime_get_ns(void) { return 1000000000; }
static void udelay(int us) { (void)us; }
static void *dev_get_drvdata(struct device *d) { return d->data; }
static unsigned long ra_mux_rate = 26000000;
static unsigned long ra_parent_rate = 26000000;
static unsigned long clk_get_rate(struct clk *c) {
    /* Every ISPPRE ACLK is gated from UMUX_CLKCMU_ISPPRE_BUS. */
    if (ra_mux_rate != 26000000) return ra_mux_rate;
    return c->rate;
}
static int clk_prepare_enable(struct clk *c) {
    if (c->fail) return -EIO;
    c->enables++; return 0;
}
static void clk_disable_unprepare(struct clk *c) { assert(c->enables > 0); c->enables--; }
static unsigned ra_recalc_rate(unsigned id) {
    if (id == CAL_ISPPRE_BUS_DIV) return 26000000;
    if (id == CAL_ISPPRE_BUS_USER) return ccf_noop ? 26000000 : (ra_mux_rate == 26000000 ? CSIS_BUS_HZ : ra_mux_rate);
    if (id == CAL_ISPPRE_BUS_PARENT) return ra_parent_rate;
    return 26000000;
}
static int ra_set_rate(unsigned id, unsigned hz) {
    if (id == CAL_ISPPRE_BUS_USER && !ccf_noop) ra_mux_rate = hz;
    if (id == CAL_ISPPRE_BUS_PARENT && !ccf_noop) ra_parent_rate = hz;
    return 0;
}
static int clk_set_rate(struct clk *c, unsigned long hz) {
    if (!ccf_noop) c->rate = hz;
    return 0;
}
#define dev_err(...) ((void)0)
'''
cases = r'''
static struct device dev;
static struct csis c;
static struct csis_buffer buffers[3];
static void reset(void) {
    memset(&c,0,sizeof(c)); memset(rx,0,sizeof(rx)); memset(dma,0,sizeof(dma));
    memset(depth,0,sizeof(depth)); memset(buffers,0,sizeof(buffers));
    memset(clocks,0,sizeof(clocks));
    c.regs=rx; c.dma=dma; c.dev=&dev; dev.data=&c;
    c.irq_csis=0; c.irq_dma=1; c.running=true; c.num_slots=2; c.lanes=4;
    active=&c; init_list(&c.queued);
    for (int i=0; i<3; i++) buffers[i].dma=0x12000000+i*0x2000000;
    c.slot[0]=&buffers[0]; c.slot[1]=&buffers[1];
    for (int i=0; i<C_NUM; i++) { c.clk[i]=&clocks[i]; clocks[i].rate=CSIS_BUS_HZ; }
    ccf_noop=false; ra_mux_rate=26000000; ra_parent_rate=400000000; done_count=mmio_reads=snapshot_count=0;
}
static void dma_event(u32 bits, unsigned slot) {
    dma[DMA_INT_SRC/4] |= bits;
    dma[DMA_ACT_CTRL/4] = slot << 2;
    csis_dma_irq(1,&c);
}
int main(void) {
    reset();
    for (int i=0;i<1000;i++) { rx[CSIS_INT_SRC1/4]=0x200; csis_csi_irq(0,&c); }
    assert(c.n_csis_errors==16 && c.fatal_error && c.queue==1);
    assert(depth[0]==1 && depth[1]==1 && snapshot_count==1);
    int reads=mmio_reads;
    dma_event(DMA_INT_FRM_END,0); assert(mmio_reads==reads && done_count==0);
    csis_sync_irqs(&c); assert(depth[0]==1 && depth[1]==1);

    reset();
    dma_event(DMA_INT_ABORT_DONE | BIT(9),0); /* preserve VC1 FE */
    assert(c.fatal_error && dma[DMA_INT_SRC/4]==BIT(9));
    reset(); dma_event(DMA_INT_DROP,0); assert(c.fatal_error && c.n_errors==1);
    reset(); dma_event(BIT(9),0); assert(c.fatal_error && dma[DMA_INT_SRC/4]==BIT(9));
    reset(); csis_csi_irq(0,&c); assert(c.fatal_error);

    reset();
    dma[DMA_ADDR(0)/4]=buffers[0].dma;
    dma_event(DMA_INT_FRM_START,0); dma_event(DMA_INT_FRM_END,0);
    assert(!c.fatal_error && !done_count && c.n_dropped==1);
    assert(c.slot[0]==&buffers[0] && dma[DMA_ADDR(0)/4]==buffers[0].dma);
    enqueue(&c.queued,&buffers[2].list);
    dma_event(DMA_INT_FRM_START,1); dma_event(DMA_INT_FRM_END,1);
    assert(done_count==1 && buffers[1].vb.vb2_buf.completed==VB2_BUF_STATE_DONE);
    assert(buffers[1].vb.vb2_buf.timestamp==1000000000 && buffers[1].vb.sequence==1);
    assert(c.slot[1]==&buffers[2] && dma[DMA_ADDR(1)/4]==buffers[2].dma);
    reset(); dma_event(DMA_INT_FRM_END,0); assert(c.fatal_error && !done_count);
    /* Coalesced status: FRM_START and FRM_END of the same frame in one
       DMA_INT_SRC read must be applied start-then-end, not fail. */
    reset(); enqueue(&c.queued, &buffers[2].list);
    dma_event(DMA_INT_FRM_START | DMA_INT_FRM_END, 0);
    assert(!c.fatal_error && done_count==1 && c.sequence==1);
    reset(); enqueue(&c.queued, &buffers[2].list);
    dma_event(DMA_INT_FRM_START | DMA_INT_FRM_END, 0);
    dma_event(DMA_INT_FRM_START | DMA_INT_FRM_END, 1);
    assert(!c.fatal_error && done_count==1 && c.sequence==2);
    reset(); dma_event(DMA_INT_FRM_START,31); assert(c.fatal_error && !done_count);
    /* A FRM_END lost from status coalescing: the next FRM_START completes
       the in-flight frame (dropped, no replacement queued) and starts the
       new one instead of aborting the stream. */
    reset(); dma_event(DMA_INT_FRM_START,0); dma_event(DMA_INT_FRM_START,1);
    assert(!c.fatal_error && !done_count && c.n_dropped==1 && c.sequence==1);
    assert(c.frame_active && c.cur_slot==1);

    reset();
    /* Three hardware slots: after slot 0 completes, the fifth queued buffer
       must replace the just-finished slot in the same completion. */
    reset(); c.num_slots=3; c.slot[2]=&buffers[2];
    c.slot[0]=&buffers[0]; c.slot[1]=&buffers[1];
    enqueue(&c.queued, &buffers[2].list);
    assert(c.num_slots==3 && c.slot[2]!=NULL);
    dma_event(DMA_INT_FRM_START,0); dma_event(DMA_INT_FRM_END,0);
    assert(done_count==1 && c.sequence==1 && c.slot[0]==&buffers[2]);
    assert(c.slot[1]==&buffers[1] && c.slot[2]==&buffers[2]);

    /* 2L4 A05 preserved baseline: QUAD PD tail 2016x378 on VC1. */
    reset(); c.sensor=CSIS_SENSOR_2L4; c.pd_tail=true; c.tail_w=2016; c.tail_h=378;
    csis_csi_enable(&c,2016,1512);
    assert(rx[0x40/4]==0x10ac && rx[0x44/4]==((1512U<<16)|2016));
    assert(rx[0x50/4]==0x20ad && rx[0x54/4]==((378U<<16)|2016));
    assert(rx[0x60/4]==0x10fe && rx[0x64/4]==0);
    assert(rx[0x70/4]==0x10ff && rx[0x74/4]==0);
    assert(!rx[CSIS_INT_MSK0/4] && !rx[CSIS_INT_MSK1/4]);

    reset(); c.sensor=CSIS_SENSOR_3P9; c.pd_tail=false; csis_csi_enable(&c,2304,1728);
    assert(rx[0x40/4]==0x10ac && rx[0x44/4]==((1728U<<16)|2304));
    assert(rx[0x50/4]==0xfd && rx[0x54/4]==0);
    assert(rx[0x60/4]==0xfe && rx[0x64/4]==0);
    assert(rx[0x70/4]==0xff && rx[0x74/4]==0);

    /* 3J1 config_module_3j1[2]: VC_ONLY/PD_NONE shares the 3P9 register model
       at 1824x1368 (VC0 RAW10; CH1-3 HW_FORMAT_UNKNOWN, zero resolution). */
    /* 3J1 A14 preserved nonPD row: identity, no tail. */
    reset(); c.sensor=CSIS_SENSOR_3J1; c.pd_tail=false; csis_csi_enable(&c,1824,1368);
    assert(rx[0x40/4]==0x10ac && rx[0x44/4]==((1368U<<16)|1824));
    assert(rx[0x50/4]==0xfd && rx[0x54/4]==0);
    assert(rx[0x60/4]==0xfe && rx[0x64/4]==0);
    assert(rx[0x70/4]==0xff && rx[0x74/4]==0);
    assert(!rx[CSIS_INT_MSK0/4] && !rx[CSIS_INT_MSK1/4]);

    /* 3J1 A12/A00 PD rows: QUAD tail 3648x684 on VC1 at 903.5 MHz link. */
    reset(); c.sensor=CSIS_SENSOR_3J1; c.pd_tail=true; c.tail_w=3648; c.tail_h=684;
    csis_csi_enable(&c,3648,2736);
    assert(rx[0x40/4]==0x10ac && rx[0x44/4]==((2736U<<16)|3648));
    assert(rx[0x50/4]==(0x2000|0xac|1) && rx[0x54/4]==((684U<<16)|3648));
    assert(rx[0x60/4]==0x10fe && rx[0x64/4]==0);
    assert(rx[0x70/4]==0x10ff && rx[0x74/4]==0);

    /* 3M3 mode 5: VC1 RAW10 PDAF tail 128x736 double-pixel, VC2/3 unknown. */
    /* 3M3 preserved baseline: DUAL PD tail 128x736 on VC1. */
    reset(); c.sensor=CSIS_SENSOR_3M3; c.pd_tail=true; c.tail_w=128; c.tail_h=736;
    csis_csi_enable(&c,2016,1512);
    assert(rx[0x40/4]==0x10ac && rx[0x44/4]==((1512U<<16)|2016));
    assert(rx[0x50/4]==(0x1000|0xac|1) && rx[0x54/4]==((736U<<16)|128));
    assert(rx[0x60/4]==0xfe && rx[0x64/4]==0);
    assert(rx[0x70/4]==0xff && rx[0x74/4]==0);
    assert(!rx[CSIS_INT_MSK0/4] && !rx[CSIS_INT_MSK1/4]);

    /* 4HA config_module_4ha[0]: VC_ONLY/PD_NONE, VC0 RAW10 3104x2326,
       2 data lanes (lane number field = lanes-1 = 1) and CH1-3 unknown. */
    reset(); c.sensor=CSIS_SENSOR_4HA; c.pd_tail=false; c.lanes=2;
    csis_csi_enable(&c,3104,2326);
    assert(rx[0x40/4]==0x10ac && rx[0x44/4]==((2326U<<16)|3104));
    assert(rx[0x50/4]==0xfd && rx[0x54/4]==0);
    assert(rx[0x60/4]==0xfe && rx[0x64/4]==0);
    assert(rx[0x70/4]==0xff && rx[0x74/4]==0);
    assert(((rx[0x04/4]>>8)&3)==1);
    assert((rx[0x704/4]&0x1e)==0x06);
    assert(!rx[CSIS_INT_MSK0/4] && !rx[CSIS_INT_MSK1/4]);

    reset(); ccf_noop=true; clocks[C_BUS].rate=26000000;
    assert(csis_runtime_resume(&dev)==-ERANGE && !c.rate_set);
    for (int i=0;i<C_NUM;i++) assert(clocks[i].enables==0);
    reset(); clocks[C_BUS].rate=26000000; clocks[C_MMU].fail=1;
    assert(csis_runtime_resume(&dev)==-EIO && clocks[C_BUS].rate==26000000);
    for (int i=0;i<C_NUM;i++) assert(clocks[i].enables==0);
    reset(); clocks[C_BUS].rate=26000000;
    assert(csis_runtime_resume(&dev)==0);
    assert(csis_runtime_suspend(&dev)==0 && clocks[C_BUS].rate==26000000);
    for (int i=0;i<C_NUM;i++) assert(clocks[i].enables==0);

    /* Wide lines need the next ISPPRE parent (533 MHz); <=3024 stays at the
     * qualified 400 MHz parent. */
    assert(csis_bus_hz_for_width(3024)==CSIS_BUS_HZ);
    assert(csis_bus_hz_for_width(4032)==CSIS_BUS_HZ_WIDE);
    assert(csis_bus_hz_for_width(4608)==CSIS_BUS_HZ_WIDE);
    reset(); clocks[C_BUS].rate=26000000; c.bus_want=csis_bus_hz_for_width(4032);
    assert(csis_runtime_resume(&dev)==0);
    assert(ra_mux_rate==CSIS_BUS_HZ_WIDE && ra_parent_rate==CSIS_BUS_HZ_WIDE);
    assert(csis_runtime_suspend(&dev)==0 && ra_mux_rate==CSIS_BUS_HZ);
    reset(); clocks[C_BUS].rate=26000000; c.bus_want=csis_bus_hz_for_width(3024);
    assert(csis_runtime_resume(&dev)==0 && ra_mux_rate==CSIS_BUS_HZ);
    assert(csis_runtime_suspend(&dev)==0);
    puts("PASS: IRQ storm bounds, W1C ownership, starvation, timestamps, 2l4/3p9/3m3/3j1(PD+nonPD)/4ha contracts, clock unwind, wide-line bus rate");
}
'''

if __name__ == '__main__':
    with tempfile.TemporaryDirectory() as d:
        path = Path(d)
        (path/'test.c').write_text(shim + registers + callbacks + cases)
        subprocess.run(['cc', '-std=gnu11', '-Wall', '-Wextra', '-Werror',
                        '-Wno-unused-parameter', str(path/'test.c'), '-o', str(path/'test')], check=True)
        subprocess.run([str(path/'test')], check=True)
