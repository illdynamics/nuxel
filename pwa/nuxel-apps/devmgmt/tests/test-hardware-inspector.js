'use strict';
// DevMgmt hardware-inspector contract tests.  These run on the host against
// the real module (no browser); live proof is on the handset.
const assert=require('assert');
const h=require('../js/hardware-inspector.js');

// ---- /proc/stat usage, resets and guest accounting -------------------------
// user nice system idle iowait irq softirq steal guest guest_nice
const a=h.ticks('cpu 10 0 10 80 0 0 0 0 10 0\ncpu0 5 0 5 40');
const b=h.ticks('cpu 20 0 20 90 0 0 0 0 20 0\ncpu0 6 0 6 48');
assert(Math.abs(h.usage(a,b,'cpu')-(200/3))<1e-9, 'busy 20 / total 30 ticks');
assert.strictEqual(h.usage(b,a,'cpu'),null,'counter reset is rejected');
assert.strictEqual(h.usage(a,b,'cpu0'),20);
// guest is NOT added on top of user/nice (Linux already includes it)
const g1=h.ticks('cpu  0 0 0 0 0 0 0 0 5000 0');
const g2=h.ticks('cpu 100 0 0 100 0 0 0 0 9000 0');
assert.strictEqual(g1.cpu.total,0,'guest alone does not invent busy time');
assert(Math.abs(h.usage(g1,g2,'cpu')-50)<1e-9,'half the delta is busy');

// ---- memory units ----------------------------------------------------------
assert.strictEqual(h.memory('MemTotal: 1024 kB\nMemAvailable: 512 kB').MemAvailable,524288);
assert.strictEqual(h.kbBytes(1),1024);
assert.strictEqual(h.pagesBytes(1024),4194304);
assert.strictEqual(h.bytes(1048576),'1.0 MiB');
assert.strictEqual(h.mhzFromKhz('1950000'),'1950 MHz');
assert.strictEqual(h.mhz('702'),'702 MHz');

// ---- cpuinfo / escaping ----------------------------------------------------
assert.strictEqual(h.cpuinfo('processor : 0\nCPU part : 0xd05\n\nprocessor : 1').length,2);
assert.strictEqual(h.esc('<script>'),'&lt;script&gt;');

// ---- cpufreq policy resolution --------------------------------------------
const fields={
  '/sys/devices/system/cpu/cpufreq/policy0/affected_cpus':{state:'live',text:'0 1 2 3'},
  '/sys/devices/system/cpu/cpufreq/policy6/affected_cpus':{state:'live',text:'6 7'},
};
assert.strictEqual(h.policyOf(fields,6),'/sys/devices/system/cpu/cpufreq/policy6');
assert.strictEqual(h.policyOf(fields,4),null,'unmapped CPU is not guessed');

// ---- hardware payload validation -----------------------------------------
const hw={success:true,schema:'nuxel.devmgmt-hardware/2',source:'nuxel-bridge:fixed-kernel-reads',section:'cpu',timestamp:100,fields:{}};
assert(h.hardwareValid(hw,'cpu',101));
assert(!h.hardwareValid({...hw,schema:'nuxel.devmgmt-hardware/1'},'cpu',101),'old schema rejected');
assert(!h.hardwareValid(hw,'gpu',101),'wrong section rejected');
assert(!h.hardwareValid(hw,'cpu',116),'stale payload rejected');
assert(!h.hardwareValid({success:true},'cpu',100));
assert(!h.hardwareValid({...hw,fields:null},'cpu',101),'missing fields rejected');

// ---- graphics telemetry truth ---------------------------------------------
const base={success:true,schema:'nuxel.graphics-status/2',source:'nuxel-bridge:devmgmt-passive-layers',
  layers:{schema:'nuxel.gpu-status/2',timestamp:100,final_output:{backend:'native-decon',telemetry_verified:true,
    zero_cpu_copy:true,direct_compositor_output:true,cpu_fallback_active:false,
    telemetry:{display_on:true,secure_authorized:true,wake_pending:false,fatal:false}}}};
assert(h.graphicsFacts(base,101).direct);
assert(!h.graphicsFacts(base,111).valid,'stale layers are not used');
function withTel(patch){const c=JSON.parse(JSON.stringify(base));Object.assign(c.layers.final_output.telemetry,patch);return c;}
assert(!h.graphicsFacts(withTel({wake_pending:true}),101).direct);
assert(!h.graphicsFacts(withTel({display_on:false}),101).direct,'screen off is not an active success');
assert(!h.graphicsFacts(withTel({secure_authorized:false}),101).direct);
assert(!h.graphicsFacts(withTel({fatal:true}),101).active);
const unverified=JSON.parse(JSON.stringify(base));unverified.layers.final_output.telemetry_verified=false;
assert(!h.graphicsFacts(unverified,101).zeroCPU,'unverified telemetry never claims zero copy');
const fallback=JSON.parse(JSON.stringify(base));fallback.layers.final_output.cpu_fallback_active=true;
assert(!h.graphicsFacts(fallback,101).direct,'CPU fallback is not direct scanout');

// ---- DMA-BUF exporter map -------------------------------------------------
assert.deepStrictEqual(h.exporter({by_exporter:{udmabuf:{objects:2,bytes:10}}}),{udmabuf:{objects:2,bytes:10}});
assert.deepStrictEqual(h.ints(' 702000 650000 572000'),[702000,650000,572000]);
console.log('hardware inspector assertions passed');

// ---- redacted report -------------------------------------------------------
const cpuPayload={success:true,schema:'nuxel.devmgmt-hardware/2',source:'nuxel-bridge:fixed-kernel-reads',section:'cpu',timestamp:100,fields:{
  '/sys/kernel/debug/dma_buf/bufinfo':{state:'live',objects:3,total_bytes:99,imported_by_mali_bytes:10,by_exporter:{udmabuf:{objects:3,bytes:99}},text:'raw with 0xffff0000kctx pointers'},
  '/sys/firmware/devicetree/base/model':{state:'live',text:'Samsung BEYOND2LTE EUR OPEN 26 board based on EXYNOS9820'},
}};
const rep=JSON.parse(h.copyReport(cpuPayload,{valid:false}));
assert.strictEqual(rep.schema,'nuxel.devmgmt-report/1');
const buf=rep.hardware.fields['/sys/kernel/debug/dma_buf/bufinfo'];
assert.strictEqual(buf.text,undefined,'raw DMA-BUF text is not exported');
assert.strictEqual(buf.objects,3);
assert(!/0xffff|kctx/.test(JSON.stringify(rep)),'no context pointers in the report');
assert.deepStrictEqual(h.platformFacts(cpuPayload),{soc:'Exynos 9820',process:'8 nm LPP',
  cpu_arch:'ARM Cortex-A75 ×2 + Cortex-A55 ×2 + Cortex-A55 ×4 (DynamIQ)',
  gpu_arch:'Mali-G76 MC4-class Bifrost (12 shader cores)',gpu_process:'8 nm LPP (reference)'});
assert.deepStrictEqual(h.platformFacts({fields:{}}),{},'unknown SoC gets no reference table');

// ---- DISPLAY CONTROLLER identity -----------------------------------------
const awake=JSON.parse(JSON.stringify(base));
awake.layers.final_output.display_lock_owner=6189;
awake.layers.final_output.writers=[{pid:6189,comm:'phoc'}];
awake.layers.final_output.one_writer=false;
const af=h.graphicsFacts(awake,101);
assert.strictEqual(af.owner,6189,'DECON owner comes from the lock file');
assert.deepStrictEqual(af.writers,[{pid:6189,comm:'phoc'}]);
assert(h.graphicsView(af,true).includes('DECON owner pid 6189'));

// ---- /proc/cpuinfo fields land on the matching core ------------------------
const ci='processor\t: 0\nCPU implementer\t: 0x41\nCPU part\t: 0xd05\nCPU variant\t: 0x1\nCPU revision\t: 0\n\nprocessor\t: 6\nCPU implementer\t: 0x41\nCPU part\t: 0xd0a\n';
const cv=h.cpuView({success:true,schema:'nuxel.devmgmt-hardware/2',source:'nuxel-bridge:fixed-kernel-reads',section:'cpu',timestamp:100,fields:{
  '/proc/cpuinfo':{state:'live',text:ci},
  '/sys/devices/system/cpu/cpu6/online':{state:'live',text:'1'},
  '/sys/devices/system/cpu/cpufreq/policy6/affected_cpus':{state:'live',text:'6 7'},
  '/sys/devices/system/cpu/cpufreq/policy6/scaling_cur_freq':{state:'live',text:'1950000'}}});
assert(/cpu6[^]{0,400}0xd0a/.test(cv),'cpu6 keeps its own part id (not cpu0\'s)');
assert(cv.includes('1950 MHz'));
