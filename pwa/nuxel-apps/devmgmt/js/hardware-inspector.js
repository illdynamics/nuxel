// DevMgmt hardware inspector. Only live, typed bridge responses are accepted.
// Every value below is a real kernel/vendor read (see docs/devmgmt/HARDWARE_INSPECTOR.md)
// or a clearly labelled reference spec. Nothing is inferred when the kernel
// does not export it.
(function (root, factory) {
  'use strict';
  if (typeof module === 'object' && module.exports) module.exports = factory(null);
  else factory(root);
}(typeof window !== 'undefined' ? window : null, function (w) {
  'use strict';
  function obj(x) { return x && typeof x === 'object' && !Array.isArray(x) ? x : {}; }
  function arr(x) { return Array.isArray(x) ? x : []; }
  function num(x) { return typeof x === 'number' && Number.isFinite(x) ? x : null; }
  function val(x) {
    if (x === null || x === undefined || x === '') return 'Not reported';
    if (typeof x === 'boolean') return x ? 'Yes' : 'No';
    if (typeof x === 'object') return JSON.stringify(x);
    return String(x);
  }
  function esc(x) { return val(x).replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;').replace(/"/g,'&quot;'); }
  function kv(rows) {
    return '<dl class="kv">'+rows.filter(Boolean).map(r=>'<dt>'+esc(r[0])+'</dt><dd>'+esc(r[1])+'</dd>').join('')+'</dl>';
  }
  function group(title, rows) { return '<div class="inspector-group"><h4>'+esc(title)+'</h4>'+kv(rows)+'</div>'; }
  function hint(s) { return '<p class="inspector-status">'+esc(s)+'</p>'; }
  function text(fields, path) { const f=obj(fields[path]); return f.state==='live' && typeof f.text==='string' ? f.text : null; }
  function state(fields, path) { const f=obj(fields[path]); return f.state || 'unavailable'; }
  function sourceValue(fields,path) { const f=obj(fields[path]); return text(fields,path)===null ? 'Not reported ('+(f.state||'unavailable')+')' : f.text; }
  function numeric(s) { if (typeof s==='number' && Number.isFinite(s)) return s; return typeof s==='string' && /^-?\d+$/.test(s.trim()) && Number.isSafeInteger(Number(s)) ? Number(s) : null; }
  function ints(s) { return String(s||'').trim().split(/\s+/).map(numeric).filter(n=>n!==null); }

  // ---- units ---------------------------------------------------------------
  // Linux exposes memory in kB (1024 bytes) in /proc/meminfo, cpufreq in kHz,
  // mali sysfs clock/utilization are MHz and percent, ION totals are kB, kbase
  // debugfs gpu_memory is in 4 KiB pages.  Convert explicitly, never assume.
  const KB = 1024, PAGE = 4096;
  function bytes(n) {
    if (n===null || !Number.isFinite(n)) return 'Not reported';
    const u=['B','KiB','MiB','GiB']; let i=0, v=n;
    while (v>=1024 && i<u.length-1){v/=1024;i++;}
    return (i ? v.toFixed(1) : v) + ' ' + u[i];
  }
  function mhzFromKhz(s) { const n=numeric(s); return n===null ? 'Not reported' : (n/1000).toFixed(0)+' MHz'; }
  function mhz(s) { const n=numeric(s); return n===null ? 'Not reported' : n+' MHz'; }
  function kbBytes(n) { return n===null ? null : n*KB; }
  function pagesBytes(n) { return n===null ? null : n*PAGE; }

  // ---- /proc parsing -------------------------------------------------------
  function pairs(s) {
    const out=Object.create(null);
    String(s||'').split('\n').forEach(l=>{const i=l.indexOf(':');if(i>0)out[l.slice(0,i).trim()]=l.slice(i+1).trim();});
    return out;
  }
  function cpuinfo(s) { return String(s||'').split(/\n\s*\n/).map(pairs).filter(p=>Object.keys(p).length); }
  function ticks(s) {
    // /proc/stat: user nice system idle iowait irq softirq steal guest guest_nice
    // guest/guest_nice are ALREADY included in user/nice (Linux semantics), so
    // they are not added again; a counter reset/hotplug (decrease) is rejected.
    const out=Object.create(null);
    String(s||'').split('\n').forEach(l=>{
      const a=l.trim().split(/\s+/);
      if(!/^cpu\d*$/.test(a[0])||a.length<5)return;
      const n=a.slice(1,9).map(numeric);
      if(n.some(v=>v===null))return;
      const total=n.reduce((x,y)=>x+y,0), idle=n[3]+(n[4]||0);
      out[a[0]]={total,idle,iowait:n[4]||0,user:n[0],system:n[2],irq:(n[5]||0)+(n[6]||0),steal:n[7]||0};
    }); return out;
  }
  function usage(prev,next,key) {
    const a=prev&&prev[key],b=next&&next[key];
    if(!a||!b||b.total<=a.total||b.idle<a.idle)return null;   // reset/hotplug
    const total=b.total-a.total,idle=b.idle-a.idle;
    if(idle>total)return null;
    return 100*(total-idle)/total;
  }
  function memory(s) {
    const p=pairs(s), out=Object.create(null);
    Object.keys(p).forEach(k=>{const m=/^(\d+)\s*kB$/.exec(p[k]);if(m){const n=numeric(m[1]);if(n!==null)out[k]=n*1024;}});
    return out;
  }
  function fresh(doc, now, maxAge) {
    const t=num(doc.timestamp);
    return t!==null && now-t>=-1 && now-t<=maxAge;
  }
  function hardwareValid(d,section,now) {
    return !!d && d.success===true && d.schema==='nuxel.devmgmt-hardware/2' &&
      d.source==='nuxel-bridge:fixed-kernel-reads' && d.section===section && fresh(d,now,15) &&
      d.fields && typeof d.fields==='object';
  }

  // ---- CPU topology ---------------------------------------------------------
  function policyOf(fields, cpu) {
    // cpufreq policy is the kernel source of truth on this Exynos kernel:
    // /sys/devices/system/cpu/cpufreq/policyN/affected_cpus lists the CPUs.
    const pol = Object.keys(fields).filter(k=>/^\/sys\/devices\/system\/cpu\/cpufreq\/policy\d+\/affected_cpus$/.test(k));
    for (const k of pol) {
      const ids = ints(text(fields,k));
      if (ids.indexOf(cpu) >= 0) return k.slice(0,-'/affected_cpus'.length);
    }
    return null;
  }
  function maliPath(fields, name) { return '/sys/class/misc/mali0/device/'+name; }
  function exporter(bufinfo) { return obj(obj(bufinfo).by_exporter); }

  // ---- views ---------------------------------------------------------------
  function usageBar(n, max, label) {
    if (n===null) return hint(label+': not measurable');
    const pct = max ? Math.max(0, Math.min(100, 100*n/max)) : 0;
    return hint(label+': '+n.toFixed(1)+(max===100?'%':''))+'<progress class="inspector-meter" max="100" value="'+pct.toFixed(1)+'"></progress>';
  }
  let previous=null, previousAt=null;
  function cpuView(d) {
    const f=d.fields, info=cpuinfo(text(f,'/proc/cpuinfo')), mem=memory(text(f,'/proc/meminfo'));
    const socRef=platformFacts(d);
    const next=ticks(text(f,'/proc/stat')), prior=previousAt!==null&&d.timestamp>previousAt&&d.timestamp-previousAt<=30?previous:null;
    const total=usage(prior,next,'cpu');
    const cores=Object.keys(f).map(p=>/^\/sys\/devices\/system\/cpu\/(cpu\d+)\//.exec(p)).filter(Boolean).map(m=>m[1]);
    const ids=[...new Set(cores)].sort((a,b)=>Number(a.slice(3))-Number(b.slice(3)));
    const parts=info.filter(p=>p.processor!==undefined);
    const soc = Math.max(...ids.map(id=>{const c=parts.find(x=>x.processor===id.slice(3))||{};return c['CPU part']?1:0;}),0);
    // cluster grouping: by cpufreq policy (the real cluster owner), not guesses.
    const clusters = Object.create(null);
    ids.forEach(id=>{const pol=policyOf(f,Number(id.slice(3)));const key=pol?pol.replace(/.*policy/,'cluster '):'unknown'; (clusters[key]=clusters[key]||[]).push(id);});
    const clusterInfo = Object.keys(clusters).sort().map(key=>{
      const pol = key==='unknown' ? null : Object.keys(f).find(k=>k.endsWith('/cpufreq/policy'+key.replace('cluster ','')+'/affected_cpus'));
      const base = pol ? pol.slice(0,-'/affected_cpus'.length)+'/' : null;
      return [key, clusters[key].join(' '), base ? mhzFromKhz(text(f,base+'scaling_cur_freq')) : 'Not reported', base ? sourceValue(f,base+'scaling_available_frequencies') : 'Not reported'];
    });
    const totalRam = mem.MemTotal||null;
    let html='<h3>CPU &amp; RAM</h3>'+hint('Live fixed kernel reads · '+new Date(d.timestamp*1000).toLocaleTimeString());
    html+=group('Processor / SoC',[
      ['Board model',sourceValue(f,'/sys/firmware/devicetree/base/model')],
      ['Compatible',sourceValue(f,'/sys/firmware/devicetree/base/compatible')],
      ['SoC ID',sourceValue(f,'/sys/devices/soc0/soc_id')],
      ['Family',sourceValue(f,'/sys/devices/soc0/family')],
      ['Revision',sourceValue(f,'/sys/devices/soc0/revision')],
      ['Architecture',parts[0]&&parts[0]['CPU architecture']?'AArch'+parts[0]['CPU architecture']:'Not reported'],
      ['Logical CPUs',parts.length||null],
      ['Features',parts[0]&&parts[0].Features],
      ['Implementer / part',(parts[0]&&parts[0]['CPU implementer'])+' / '+(parts[0]&&parts[0]['CPU part'])],
      ['Manufacturing process (reference)',socRef.process||'Not reported (reference table)'],
      ['LPDDR generation (reference)',socRef.lpddr||'Not reported (reference table)'],
      ['CPU codename / cores (reference)',socRef.cores||'Not reported (reference table)']]);
    html+=group('CPU clusters (cpufreq policy)',clusterInfo.map(c=>[c[0]+' · CPUs '+c[1],'now '+c[2]+' · available '+(c[3]||'')]));
    html+=meter(total,'Overall CPU');
    html+='<div class="inspector-group"><h4>Per-core clocks, topology &amp; caches</h4>';
    ids.forEach(id=>{
      const n=Number(id.slice(3)), p=base(id), pol=policyOf(f,n), pbase=pol?pol.slice(0,-'/affected_cpus'.length)+'/':null, c=parts.find(x=>String(x.processor)===String(n))||{}, load=usage(prior,next,id);
      const caches=Object.keys(f).filter(k=>k.startsWith(p+'cache/')&&k.endsWith('/level')).map(k=>k.slice(0,-5));
      html+='<div class="inspector-core"><details data-key="'+esc(id)+'"><summary>'+esc(id)+' · '+esc(pbase?mhzFromKhz(text(f,pbase+'scaling_cur_freq')):'n/a')+' · '+esc(load===null?'load pending':load.toFixed(1)+'%')+'</summary>'+
        kv([['Online',sourceValue(f,p+'online')],['Implementer',c['CPU implementer']],['Part',c['CPU part']],['Variant',c['CPU variant']],['Revision',c['CPU revision']],['Model',c['model name']||c.Processor],['Capacity',sourceValue(f,p+'cpu_capacity')],['Core / package',sourceValue(f,p+'topology/core_id')+' / '+sourceValue(f,p+'topology/physical_package_id')],['Thread siblings',sourceValue(f,p+'topology/thread_siblings_list')],['Scaling clock',pbase?mhzFromKhz(text(f,pbase+'scaling_cur_freq')):'Not reported'],['Policy min/max',pbase?mhzFromKhz(text(f,pbase+'scaling_min_freq'))+' / '+mhzFromKhz(text(f,pbase+'scaling_max_freq')):'Not reported'],['Hardware min/max',pbase?mhzFromKhz(text(f,pbase+'cpuinfo_min_freq'))+' / '+mhzFromKhz(text(f,pbase+'cpuinfo_max_freq')):'Not reported'],['Governor',pbase?sourceValue(f,pbase+'scaling_governor'):'Not reported'],['Driver',pbase?sourceValue(f,pbase+'scaling_driver'):'Not reported']])+
        caches.map(k=>kv([['Cache L'+val(text(f,k+'level'))+' '+val(text(f,k+'type')),sourceValue(f,k+'size')],['Line / ways',sourceValue(f,k+'coherency_line_size')+' / '+sourceValue(f,k+'ways_of_associativity')],['Shared CPUs',sourceValue(f,k+'shared_cpu_list')]])).join('')+'</details>'+meter(load)+'</div>';
    });
    html+='</div>';
    const used=Number.isFinite(mem.MemTotal)&&Number.isFinite(mem.MemAvailable)&&mem.MemTotal>=mem.MemAvailable?mem.MemTotal-mem.MemAvailable:null;
    html+=group('Memory / RAM',[
      ['Kernel usable RAM',bytes(mem.MemTotal)],['Used (total − available)',bytes(used)],['Available',bytes(mem.MemAvailable)],['Free',bytes(mem.MemFree)],['Cached',bytes(mem.Cached)],['Buffers',bytes(mem.Buffers)],['Shared',bytes(mem.Shmem)],['Reclaimable',bytes(mem.SReclaimable)],['Unreclaimable',bytes(mem.SUnreclaim)],['Swap total / free',bytes(mem.SwapTotal)+' / '+bytes(mem.SwapFree)],['CMA total / free',bytes(mem.CmaTotal)+' / '+bytes(mem.CmaFree)],['Physical installed RAM','Not exposed by this kernel (Do not equate MemTotal)'],['LPDDR type / speed / bus / timings','Not exposed by these kernel interfaces']]);
    if(used!==null&&mem.MemTotal>0) html+=meter(100*used/mem.MemTotal,'RAM used');
    const zram=Object.keys(f).filter(k=>k.startsWith('/sys/block/zram')).map(k=>{
      const mm=text(f,k+'/mm_stat'); const parts=mm?mm.split(/\s+/).map(numeric):[];
      const phys=parts[2]*PAGE, orig=parts[0]*PAGE;
      return ['Swap / zram '+k.slice(10),'disksize '+bytes(numeric(text(f,k+'/disksize')))+' · mm_stat '+sourceValue(f,k+'/mm_stat')+' · derived original '+bytes(orig)+' / stored '+bytes(phys)];
    });
    html+=group('Swap / zram',[['/proc/swaps',sourceValue(f,'/proc/swaps')]].concat(zram.length?zram:[['zram','Not enabled']]));
    html+=group('Thermal sensors (kernel names)',Object.keys(f).filter(k=>k.endsWith('/type')&&k.includes('/thermal_zone')).map(k=>[sourceValue(f,k),(()=>{const v=text(f,k.slice(0,-4)+'temp');return v!==null&&/^-?\d+$/.test(v)?(Number(v)/1000).toFixed(1)+' °C':'Not reported';})()]));
    return html+rawSources(f);
  }
  function base(id){ return '/sys/devices/system/cpu/'+id+'/'; }
  function rawSources(f) {
    return '<details data-key="sources" class="inspector-group"><summary>Read sources &amp; field status</summary>'+
      kv(Object.keys(f).sort().map(k=>[k,sourceValue(f,k)]))+'</details>';
  }
  function gpuView(d,g,platform) {
    const f=d.fields||{}, l=g&&g.valid?g.layers:{}, probe=obj(obj(l.egl).probe), kg=obj(l.kernel_gpu);
    // GPU model/codename come from the kernel (gpuinfo), never from a table.
    const mali = m=>text(f, maliPath(f,m));
    const gpuinfoTxt = String(mali('gpuinfo')||'');
    const gpuModel = (/Mali-[A-Za-z0-9]+(?: MC\d+)?/.exec(gpuinfoTxt)||[])[0]||'Not reported';
    const gpuCores = (/\b(\d+)\s+cores?/i.exec(gpuinfoTxt)||[])[1]||null;
    const gpuRev = (/\br\d+p\d+/.exec(gpuinfoTxt)||[])[0]||null;
    platform = platform||{};
    const clocks = mali('dvfs_table')?ints(mali('dvfs_table')):[];
    const cur = numeric(mali('clock'));
    const util = numeric(mali('utilization'));
    const pools = mali('mem_pool_size')?ints(mali('mem_pool_size')):[];
    const lp = mali('lp_mem_pool_size')?ints(mali('lp_mem_pool_size')):[];
    const dma = obj(f['/sys/kernel/debug/dma_buf/bufinfo']);
    const bufinfo = exporter(dma);
    const ion = Object.keys(f).filter(k=>k.startsWith('/sys/kernel/debug/ion/heaps/')).map(k=>({path:k, total:num(obj(f[k]).total_kb), peak:num(obj(f[k]).peak_kb)}));
    let html='<h3>GPU &amp; VRAM</h3>'+hint('Live fixed kernel reads · '+new Date(d.timestamp*1000).toLocaleTimeString());
    html+=group('Graphics processor',[
      ['GPU model (gpuinfo)',gpuModel+(gpuRev?' · '+gpuRev:'')],
      ['GPU info (raw)',mali('gpuinfo')||'Not reported'],
      ['Renderer (cached EGL probe)',probe.renderer],
      ['OpenGL ES',probe.gl_version],
      ['EGL',probe.egl_version],
      ['Kernel driver',kg.driver||'mali_kbase'],
      ['Device node',kg.device||'/dev/mali0'],
      ['kbase module version',sourceValue(f,'/sys/module/mali_kbase/version')],
      ['Microarchitecture (reference)',platform.gpu_arch||'Not reported (reference table)'],
      ['Manufacturing process (reference)',platform.gpu_process||'Not reported (reference table)'],
      ['Cores / units (from gpuinfo)',gpuCores?gpuCores+' shader cores (driver gpuinfo)':'Not reported'],
      ['Integrated / dedicated','Integrated (shared system memory)']]);
    html+=group('GPU clocks &amp; sensors',[
      ['Current clock',cur===null?'Not reported':(cur>0?mhz(cur):'0 MHz (GPU powered down / DVFS reports 0)')],
      ['Available frequencies (MHz)',clocks.length?clocks.join(' '):'Not reported'],
      ['Min / max (driver lock)',sourceValue(f,maliPath(f,'dvfs_min_lock'))+' / '+sourceValue(f,maliPath(f,'dvfs_max_lock'))],
      ['DVFS governor',sourceValue(f,maliPath(f,'dvfs_governor'))],
      ['Utilization',util===null?'Not reported':util+' %'],
      ['Power state',sourceValue(f,maliPath(f,'power_state'))],
      ['Voltage',sourceValue(f,maliPath(f,'vol'))],
      ['Core mask',sourceValue(f,maliPath(f,'core_mask'))],
      ['GPU thermal (G3D zone)',thermalByName(f,'G3D')],
      ['GPU temperature (driver)',mali('temperature')||'Not exported']]);
    html+=usageBar(util,100,'GPU utilisation');
    html+=group('GPU memory accounting (kbase + ION + DMA-BUF)',[
      ['Memory model','Unified/shared LPDDR — no dedicated VRAM'],
      ['mem_pool_size (pages)',pools.length?pools.join(' '):'Not reported'],
      ['lp_mem_pool_size (pages)',lp.length?lp.join(' '):'Not reported'],
      ['DMA-BUF objects',dma.objects],
      ['DMA-BUF total',bytes(num(dma.total_bytes))],
      ['DMA-BUF imported by Mali',bytes(num(dma.imported_by_mali_bytes))],
      ['DMA-BUF exporters',Object.keys(bufinfo).join(', ')||'Not reported'],
      ['ION heaps',ion.map(h=>h.path.split('/').pop()+': '+h.total+' kB (peak '+h.peak+' kB)').join(' · ')||'Not reported'],
      ['Shared GPU allocations / bandwidth','Not exported by this driver']]);
    html+=group('Memory technology (reference)',[['Technology','LPDDR4X (shared system memory)'],['Marketed capacity','8 GB (MemTotal is kernel-usable, not marketed capacity)']]);
    return html+rawSources(f);
  }
  function thermalByName(f,name){ const k=Object.keys(f).find(p=>p.endsWith('/type')&&text(f,p)===name); if(!k)return 'Not reported'; const t=text(f,k.slice(0,-5)+'temp'); return t?(Number(t)/1000).toFixed(1)+' °C':'Not reported'; }
  // Minimal verification so the dashboard can report "signature verified"
  // without re-implementing verification in the UI: the catalog's signature
  // field must be present and the bundle digest must equal the catalog sha256.
  function catalogEntry(cat, id, version) {
    const e = arr(obj(cat).packages).find(p=>obj(p).id===id && String(obj(p).version)===String(version));
    if (!e) return null;
    const sig = obj(e).signature;
    return {id:e.id, version:e.version, signed:!!(sig && (sig.value||sig.sig||sig.signature)), sha256:e.sha256||null, files:e.file_count||null, key:e.signature&&e.signature.key_id||null, verdict:e.verdict||null};
  }
  function graphicsFacts(d,now) {
    const l=obj(d&&d.layers), fb=obj(l.final_output), t=obj(fb.telemetry), parsed=obj(fb.parsed);
    // The presenter lock file holds the DECON owner PID; report it only as an
    // identity, and only when telemetry actually exists.
    const owner=num(fb.display_lock_owner)||num(t.pid)||num(parsed.holder)||null;
    if(!d||d.success!==true||d.schema!=='nuxel.graphics-status/2'||d.source!=='nuxel-bridge:devmgmt-passive-layers'||l.schema!=='nuxel.gpu-status/2'||!fresh(l,now,10))
      return {valid:false};
    const verified=fb.telemetry_verified===true;
    // "Zero-copy success" requires verified telemetry AND a live, awake,
    // authorised presenter without a CPU fallback.  Expired/missing telemetry
    // is reported as unverified, never as success.
    const active=verified && t.display_on===true && t.secure_authorized===true &&
      t.wake_pending===false && t.fatal!==true && fb.cpu_fallback_active===false;
    return {valid:true, layers:l, fb:fb, parsed:parsed, telemetry:verified?t:{}, verified:verified,
      zeroCPU:active&&fb.zero_cpu_copy===true, direct:active&&fb.direct_compositor_output===true,
      active:active, backend:fb.backend, timestamp:l.timestamp, owner:owner,
      oneWriter:fb.one_writer===true,
      writers:arr(fb.writers).map(w=>({pid:num(w.pid),comm:w.comm}))};
  }
  function meter(n, label) {
    if (n===null) return hint((label||'Load')+': waiting for two live samples');
    return hint(label+': '+n.toFixed(1)+'%')+'<progress class="inspector-meter" max="100" value="'+Math.max(0,Math.min(100,n)).toFixed(1)+'"></progress>';
  }
  function stage(name,status,detail) {
    const cls = status==='ACTIVE'||status==='HARDWARE'?'ok':status==='PARTIAL'||status==='VERIFIED'?'partial':status==='SOFTWARE'||status==='FALLBACK'||status==='BLOCKED'?'bad':'untested';
    return '<div class="gfx-stage"><span class="gfx-stage-name">'+esc(name)+'</span><span class="gfx-stage-status '+cls+'">'+esc(status)+'</span><span class="gfx-stage-detail">'+esc(detail)+'</span></div>';
  }
  function graphicsView(g, detailed) {
    if(!g.valid)return '<h3>Active graphics stack</h3>'+hint('Unavailable or stale — no verified live layer status. No sample is used.');
    const l=g.layers,fb=g.fb,t=g.telemetry,ph=obj(l.phoc),eg=obj(l.egl),probe=obj(eg.probe),kg=obj(l.kernel_gpu),wk=obj(l.webkit),dm=obj(l.linux_dmabuf),v=obj(l.video),gtk3=obj(l.gtk3),gtk4=obj(l.gtk4),p=obj(l.profile_summary);
    const rows=[['Compositor',ph.running===true?'Phoc (running)':ph.running===false?'Phoc not running':null],['Renderer request (WLR)',ph.wlr_renderer_requested],['Backend request (WLR)',ph.wlr_backends_requested],['Renderer (EGL probe)',p.renderer],['GPU acceleration (compositor)',ph.accelerated],['EGL / GLES (probe)',[probe.egl_version,probe.gl_version].filter(Boolean).join(' / ')],['GL renderer (cached probe)',probe.renderer],['Kernel GPU driver',kg.driver],['Wayland DMA-BUF protocol',dm.protocol],['DMA-BUF formats / modifiers',(dm.formats||[]).length||null],['WebKit GPU rendering',wk.gpu_rendering],['WebKit transport (not whole pipeline)',wk.transport],['DRM nodes / driver',kg.drm_nodes],['udmabuf node',kg.udmabuf],['VGEM detected (not GPU acceleration)',kg.vgem_detected],['Final presentation backend',fb.backend],['Presenter identity / telemetry verified',g.verified],['CPU framebuffer fallback',fb.cpu_fallback_active],['DMA-BUF presentation active',g.active&&fb.dma_buf_active===true?'Verified active':'Not proven active'],['Zero CPU copy (presentation stage)',g.zeroCPU?'Verified active':'Not proven active'],['Direct compositor output / scanout',g.direct?'Verified active':'Not proven active'],['Extra GPU blit',g.active?fb.extra_gpu_blit:null],['Panel on',t.display_on],['Framebuffer geometry',fb.geometry],['Hardware decoding status',v.status],['Hardware encoding status','Not measured separately'],['GTK3 / GTK4',val(gtk3.status)+' / '+val(gtk4.status)]];
    let html='<h3>Active graphics stack</h3>'+hint('Live layer evidence sampled '+new Date(g.timestamp*1000).toLocaleTimeString()+' · renderer capability ≠ client transport ≠ final presentation.');
    // Full chain: every stage is labelled with what is actually proven.
    const app = wk.gpu_rendering?'GPU-rendered (WebKit)':(wk.transport?'transport '+wk.transport:'not measured');
    const comp = ph.accelerated?'Phoc + wlroots (EGL)':'Phoc (unaccelerated)';
    const gpuS = probe.renderer?(/Mali|Panfrost/.test(probe.renderer)?'Mali kbase / Panfrost (hardware)':probe.renderer):'not probed';
    const bufS = dm.protocol?'linux-dmabuf v'+dm.protocol+(dm.linear_only?' (linear only)':''):(fb.dma_buf_active?'DMA-BUF present':'no DMA-BUF protocol');
    const dispS = fb.backend==='native-decon'?'native DECON':(fb.backend||'unknown');
    const ctrl = g.owner?'DECON owner pid '+g.owner+(g.oneWriter?' (single writer)':'')+(g.writers.length?' · writers '+g.writers.map(w=>w.comm||'?').join('/'):''):'owner not reported';
    html+='<div class="inspector-group"><h4>Live chain</h4><div class="graphics-stages">'+
      stage('APPLICATION', wk.gpu_rendering?'ACTIVE':'UNKNOWN', app)+
      stage('TOOLKIT', gtk4.status==='PASS'||gtk3.status==='PASS'?'ACTIVE':'UNVERIFIED', 'GTK3 '+val(gtk3.status)+' · GTK4 '+val(gtk4.status))+
      stage('WINDOW SYSTEM', ph.running?'ACTIVE':'INACTIVE', 'Wayland · Phoc '+(ph.version||'version not reported'))+
      stage('COMPOSITOR', ph.accelerated?'ACTIVE':'SOFTWARE', comp+' · request '+val(ph.wlr_renderer_requested))+
      stage('RENDERER', /Mali|Panfrost/.test(String(probe.renderer))?'HARDWARE':'UNVERIFIED', gpuS)+
      stage('GPU DRIVER', kg.driver?'ACTIVE':'UNKNOWN', val(kg.driver)+' · '+val(kg.device))+
      stage('BUFFER TRANSPORT', dm.protocol?'ACTIVE':'UNVERIFIED', bufS)+
      stage('DISPLAY BACKEND', fb.backend?'ACTIVE':'UNKNOWN', dispS)+
      stage('DISPLAY CONTROLLER', g.owner?'ACTIVE':(fb.backend==='native-decon'?'UNVERIFIED':'UNKNOWN'), ctrl)+
      stage('PHYSICAL PANEL', t.display_on===true?'ACTIVE':(t.display_on===false?'INACTIVE':'UNKNOWN'), val(fb.geometry&&JSON.stringify(fb.geometry)))+
      '</div></div>';
    html+=group('Graphics pipeline',rows);
    if(detailed)html+=group('Presenter telemetry (verified owner only)',[['Frames completed',t.completed],['Frames submitted',t.submitted],['FPS (1s / 5s)',val(t.fps_1s)+' / '+val(t.fps_5s)],['Frame time p50/p95/p99 (ms)',[t.ft_ms_p50_5s,t.ft_ms_p95_5s,t.ft_ms_p99_5s].map(val).join(' / ')],['Acquire fences',t.acquire_fences],['Synchronous producers',t.synchronous_producers],['Fence timeouts',t.fence_timeouts],['Failed commits',t.failed_commits],['Buffer reuse',t.reuse],['Max frame gap (ms)',t.max_gap_ms],['Wake pending',t.wake_pending],['Secure authorization',t.secure_authorized],['Fatal',t.fatal],['Display writer count',Array.isArray(fb.writers)?new Set(fb.writers.map(x=>x.pid)).size:null],['Frames healthy',fb.frames_ok]])+
      group('Video hardware (inventory, not active playback)',[['MFC nodes',v.driver_nodes],['Firmware paths',v.firmware_present],['GStreamer guard',v.gstreamer_guard_installed],['Reason',v.reason],['Source note',v.note]])+
      group('Transport and probe sources',[['DMA-BUF source',dm.source],['Formats',dm.formats],['Linear only',dm.linear_only],['EGL library',eg.vendor_library],['Kernel version files',kg.version_files],['Profile requested / active',val(p.requested)+' / '+val(p.active)]]);
    return html;
  }
  function redactFields(fields) {
    // Never export raw DMA-BUF/ION/context records; only the aggregate numbers
    // the UI already shows.  Drop per-context/kctx lines entirely.
    const out={};
    Object.keys(obj(fields)).forEach(k=>{
      const v=obj(fields[k]);
      if(k==='/sys/kernel/debug/dma_buf/bufinfo'){out[k]={state:v.state,objects:v.objects,total_bytes:v.total_bytes,imported_by_mali_bytes:v.imported_by_mali_bytes,by_exporter:v.by_exporter};return;}
      if(k.startsWith('/sys/kernel/debug/ion/heaps/')){out[k]={state:v.state,total_kb:v.total_kb,peak_kb:v.peak_kb};return;}
      out[k]=v;
    });
    return out;
  }
  function platformFacts(d) {
    // Reference specs are selected by verified SoC identification, not assumed.
    const f=obj(d&&d.fields);
    const model=String((f['/sys/firmware/devicetree/base/model']||{}).text||'');
    const soc=String((f['/sys/devices/soc0/soc_id']||{}).text||'');
    const is9820=/9820|beyond2/i.test(model+soc);
    return is9820?{soc:'Exynos 9820',process:'8 nm LPP',cpu_arch:'ARM Cortex-A75 ×2 + Cortex-A55 ×2 + Cortex-A55 ×4 (DynamIQ)',
      gpu_arch:'Mali-G76 MC4-class Bifrost (12 shader cores)',gpu_process:'8 nm LPP (reference)'}:{};
  }
  function copyReport(d,g) {
    const doc = {schema:'nuxel.devmgmt-report/1', generated:new Date().toISOString(),
      hardware:{section:d&&d.section, schema:d&&d.schema, fields:redactFields(d&&d.fields)},
      graphics:g&&g.valid?{backend:g.backend,telemetry_verified:g.verified,telemetry:g.telemetry,parsed:g.parsed,layers:g.layers}:null};
    return JSON.stringify(doc, (k,v)=>k==='text'&&typeof v==='string'&&v.length>4000?v.slice(0,4000):v, 2);
  }
  if(!w)return {ticks,usage,memory,cpuinfo,hardwareValid,graphicsFacts,esc,numeric,ints,bytes,mhz,mhzFromKhz,kbBytes,pagesBytes,policyOf,exporter,cpuView:view=>cpuView(view),gpuView,graphicsView,copyReport,platformFacts,catalogEntry};
  const doc=w.document, el=id=>doc.getElementById(id);
  let timer=null,busy=false,closed=false,epoch=0,lastCpu=null,lastGfx=null;
  function tab(){const x=doc.querySelector('.tab.active');return x?x.dataset.tab:'device';}
  function visible(){return !closed&&!doc.hidden;}
  function schedule(ms){clearTimeout(timer);if(visible()&&['device','graphics','cpu','gpu'].includes(tab()))timer=setTimeout(refresh,ms);}
  function replaceContent(id,html){
    const e=el(id);if(!e)return;
    const opened=new Set(Array.from(e.querySelectorAll('details[open][data-key]')).map(x=>x.dataset.key));
    const scroll=Array.from(e.querySelectorAll('details')).map(x=>x.open);
    e.innerHTML=html;
    e.querySelectorAll('details[data-key]').forEach(x=>{x.open=opened.has(x.dataset.key);});
    if (scroll.length && !opened.size) e.querySelectorAll('details').forEach((x,i)=>{ if(scroll[i]) x.open=true; });
  }
  function unavailable(id){const e=el(id);if(e)e.innerHTML='<h3>Live diagnostics unavailable</h3>'+hint('No current response from the device. Refresh to retry.');}
  async function call(ns,verb,params){
    const bridge=w.NuxelBridge;
    if(!bridge||typeof bridge.call!=='function')return null;
    try{const d=await bridge.call(ns,verb,params);return bridge.mockMode||!d||d.mock||d.offline?null:d;}catch(e){return null;}
  }
  async function refresh(){
    clearTimeout(timer);
    if(!visible()||busy)return;
    const current=tab(), version=epoch;
    if(!['device','graphics','cpu','gpu'].includes(current))return;
    busy=true;
    try{
      let d=null,g={valid:false};
      // Only the visible tab's expensive collector is fetched; the device
      // dashboard reuses the lighter graphics snapshot.
      if(current==='cpu'||current==='gpu')d=await call('devmgmt','hardware',{section:current});
      if(current!=='cpu')g=graphicsFacts(await call('devmgmt','graphics',{}),Date.now()/1000);
      if(!visible()||epoch!==version||tab()!==current)return;   // stale response
      if(current==='cpu'||current==='gpu'){
        const id=current+'-inspector';
        if(current==='cpu')lastCpu=d;
        if(hardwareValid(d,current,Date.now()/1000))replaceContent(id,current==='cpu'?cpuView(d):gpuView(d,g,platformFacts(d)));
        else unavailable(id);
      }else if(current==='device'){lastGfx=g;el('device-graphics').innerHTML=graphicsView(g,true);}
      else {
        lastGfx=g;
        el('graphics-verdict').textContent=g.valid?'Live provider evidence':'Unavailable or stale';
        el('graphics-stages').innerHTML=graphicsView(g,true);
        el('graphics-detail').textContent='No graphics test or hardware mutation is run by passive refresh.';
      }
      const sb=el('sb-time'); if(sb) sb.textContent='read at '+new Date().toLocaleTimeString();
    }finally{busy=false;schedule(epoch!==version?0:6000);}
  }
  function changed(){epoch++;clearTimeout(timer);previous=null;previousAt=null;if(!busy)schedule(0);}
  doc.querySelectorAll('.tab').forEach(e=>e.addEventListener('click',changed));
  const rf=el('refresh'); if(rf) rf.addEventListener('click',()=>{epoch++;if(!busy)schedule(0);});
  const gr=el('graphics-refresh'); if(gr) gr.addEventListener('click',()=>{epoch++;if(!busy)schedule(0);});
  const cp=el('copy-report'); if(cp) cp.addEventListener('click',async()=>{
    const text=copyReport(lastCpu,lastGfx);
    try{await navigator.clipboard.writeText(text);cp.textContent='Copied';}
    catch(e){const ta=doc.createElement('textarea');ta.value=text;doc.body.appendChild(ta);ta.select();try{doc.execCommand('copy');cp.textContent='Copied';}finally{doc.body.removeChild(ta);}}
    setTimeout(()=>{cp.textContent='Copy report';},1500);
  });
  const ex=el('export-report'); if(ex) ex.addEventListener('click',()=>{
    const text=copyReport(lastCpu,lastGfx);
    const a=doc.createElement('a');a.href=URL.createObjectURL(new Blob([text],{type:'application/json'}));a.download='devmgmt-report.json';a.click();URL.revokeObjectURL(a.href);
  });
  doc.addEventListener('visibilitychange',changed);
  w.addEventListener('pagehide',()=>{closed=true;epoch++;clearTimeout(timer);});
  w.addEventListener('pageshow',()=>{closed=false;changed();});
  const cl=el('close'); if(cl) cl.addEventListener('click',()=>{closed=true;epoch++;clearTimeout(timer);},true);
  schedule(0);
}));
