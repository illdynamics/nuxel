// DevMgmt hardware inspector. Only live, typed bridge responses are accepted.
(function (root, factory) {
  'use strict';
  if (typeof module === 'object' && module.exports) module.exports = factory(null);
  else factory(root);
}(typeof window !== 'undefined' ? window : null, function (w) {
  'use strict';
  function obj(x) { return x && typeof x === 'object' && !Array.isArray(x) ? x : {}; }
  function num(x) { return typeof x === 'number' && Number.isFinite(x) ? x : null; }
  function val(x) {
    if (x === null || x === undefined || x === '') return 'Not reported';
    if (typeof x === 'boolean') return x ? 'Yes' : 'No';
    if (typeof x === 'object') return JSON.stringify(x);
    return String(x);
  }
  function esc(x) { return val(x).replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;').replace(/"/g,'&quot;'); }
  function kv(rows) {
    return '<dl class="kv">'+rows.map(r=>'<dt>'+esc(r[0])+'</dt><dd>'+esc(r[1])+'</dd>').join('')+'</dl>';
  }
  function group(title, rows) { return '<div class="inspector-group"><h4>'+esc(title)+'</h4>'+kv(rows)+'</div>'; }
  function hint(s) { return '<p class="inspector-status">'+esc(s)+'</p>'; }
  function text(fields, path) { const f=obj(fields[path]); return f.state==='live' && typeof f.text==='string' ? f.text : null; }
  function sourceValue(fields,path) { const f=obj(fields[path]); return text(fields,path)===null ? 'Not reported ('+(f.state||'unavailable')+')' : f.text; }
  function numeric(s) { return typeof s==='string' && /^\d+$/.test(s.trim()) && Number.isSafeInteger(Number(s)) ? Number(s) : null; }
  function bytes(n) { return n===null || !Number.isFinite(n) ? 'Not reported' : (n/1048576).toFixed(1)+' MiB'; }
  function mhz(s, divisor) { const n=numeric(s); return n===null ? 'Not reported' : (n/divisor).toFixed(1)+' MHz'; }
  function pairs(s) {
    const out=Object.create(null);
    String(s||'').split('\n').forEach(l=>{const i=l.indexOf(':');if(i>0)out[l.slice(0,i).trim()]=l.slice(i+1).trim();});
    return out;
  }
  function cpuinfo(s) { return String(s||'').split(/\n\s*\n/).map(pairs).filter(p=>Object.keys(p).length); }
  function ticks(s) {
    const out=Object.create(null);
    String(s||'').split('\n').forEach(l=>{
      const a=l.trim().split(/\s+/);
      if(!/^cpu\d*$/.test(a[0])||a.length<5)return;
      const n=a.slice(1,9).map(numeric);
      if(n.some(v=>v===null))return;
      out[a[0]]={total:n.reduce((x,y)=>x+y,0),idle:n[3]+(n[4]||0)};
    }); return out;
  }
  function usage(prev,next,key) {
    const a=prev&&prev[key],b=next&&next[key];
    if(!a||!b||b.total<=a.total||b.idle<a.idle)return null;
    const total=b.total-a.total,idle=b.idle-a.idle;
    return idle>total?null:100*(total-idle)/total;
  }
  function memory(s) {
    const p=pairs(s), out=Object.create(null);
    Object.keys(p).forEach(k=>{const m=/^(\d+)\s+kB$/.exec(p[k]);if(m){const n=numeric(m[1]);if(n!==null)out[k]=n*1024;}});
    return out;
  }
  function fresh(doc, now, maxAge) {
    const t=num(doc.timestamp);
    return t!==null && now-t>=-1 && now-t<=maxAge;
  }
  function hardwareValid(d,section,now) {
    return !!d && d.success===true && d.schema==='nuxel.devmgmt-hardware/1' &&
      d.source==='nuxel-bridge:fixed-kernel-reads' && d.section===section && fresh(d,now,15) &&
      d.fields && typeof d.fields==='object';
  }
  function graphicsFacts(d,now) {
    const l=obj(d&&d.layers), fb=obj(l.final_output), t=obj(fb.telemetry);
    if(!d||d.success!==true||d.schema!=='nuxel.graphics-status/2'||d.source!=='nuxel-bridge:devmgmt-passive-layers'||l.schema!=='nuxel.gpu-status/2'||!fresh(l,now,10))
      return {valid:false};
    const verified=fb.telemetry_verified===true;
    const active=verified && t.display_on===true && t.secure_authorized===true &&
      t.wake_pending===false && t.fatal===false && fb.cpu_fallback_active===false;
    return {valid:true, layers:l, fb:fb, telemetry:verified?t:{}, verified:verified,
      zeroCPU:active&&fb.zero_cpu_copy===true, direct:active&&fb.direct_compositor_output===true,
      active:active, backend:fb.backend, timestamp:l.timestamp};
  }
  function meter(n, label) { return n===null ? hint('Load: waiting for two live samples') :
    hint((label||'Load')+': '+n.toFixed(1)+'%')+'<progress class="inspector-meter" max="100" value="'+n.toFixed(1)+'"></progress>'; }
  let previous=null, previousAt=null;
  function cpuView(d) {
    const f=d.fields, base='/sys/devices/system/cpu/', info=cpuinfo(text(f,'/proc/cpuinfo')), mem=memory(text(f,'/proc/meminfo'));
    const next=ticks(text(f,'/proc/stat')), prior=previousAt!==null&&d.timestamp>previousAt&&d.timestamp-previousAt<=30?previous:null;
    const total=usage(prior,next,'cpu'); previous=next; previousAt=d.timestamp;
    const cores=Object.keys(f).map(p=>/^\/sys\/devices\/system\/cpu\/(cpu\d+)\//.exec(p)).filter(Boolean).map(m=>m[1]);
    const ids=[...new Set(cores)].sort((a,b)=>Number(a.slice(3))-Number(b.slice(3)));
    const parts=info.filter(p=>p.processor!==undefined);
    let html='<h3>CPU &amp; RAM</h3>'+hint('Live fixed kernel reads · '+new Date(d.timestamp*1000).toLocaleTimeString())+
      group('Processor / SoC',[['Board model',sourceValue(f,'/sys/firmware/devicetree/base/model')],['Compatible',sourceValue(f,'/sys/firmware/devicetree/base/compatible')],['SoC ID',sourceValue(f,'/sys/devices/soc0/soc_id')],['Family',sourceValue(f,'/sys/devices/soc0/family')],['Revision',sourceValue(f,'/sys/devices/soc0/revision')],['Architecture',parts[0]&&parts[0]['CPU architecture']],['Online CPU range',sourceValue(f,base+'online')],['Present CPU range',sourceValue(f,base+'present')],['Logical CPUs in cpuinfo',parts.length||null],['Features',parts[0]&&parts[0].Features],['Process node / TDP','Not exposed by this kernel']])+meter(total);
    html+='<div class="inspector-group"><h4>Per-core clocks, topology &amp; caches</h4>';
    ids.forEach(id=>{
      const p=base+id+'/', c=parts.find(x=>x.processor===id.slice(3))||{}, load=usage(prior,next,id);
      const caches=Object.keys(f).filter(k=>k.startsWith(p+'cache/')&&k.endsWith('/level')).map(k=>k.slice(0,-5));
      html+='<div class="inspector-core"><details data-key="'+esc(id)+'"><summary>'+esc(id)+' · '+esc(mhz(text(f,p+'cpufreq/scaling_cur_freq'),1000))+' · '+esc(load===null?'load pending':load.toFixed(1)+'%')+'</summary>'+
        kv([['Online',sourceValue(f,p+'online')],['Implementer',c['CPU implementer']],['Part',c['CPU part']],['Variant',c['CPU variant']],['Revision',c['CPU revision']],['Model',c['model name']||c.Processor],['Capacity',sourceValue(f,p+'cpu_capacity')],['Core / package',sourceValue(f,p+'topology/core_id')+' / '+sourceValue(f,p+'topology/physical_package_id')],['Cluster',sourceValue(f,p+'topology/cluster_id')],['Thread siblings',sourceValue(f,p+'topology/thread_siblings_list')],['Scaling clock',mhz(text(f,p+'cpufreq/scaling_cur_freq'),1000)],['Hardware clock',mhz(text(f,p+'cpufreq/cpuinfo_cur_freq'),1000)],['Policy min/max',mhz(text(f,p+'cpufreq/scaling_min_freq'),1000)+' / '+mhz(text(f,p+'cpufreq/scaling_max_freq'),1000)],['Hardware min/max',mhz(text(f,p+'cpufreq/cpuinfo_min_freq'),1000)+' / '+mhz(text(f,p+'cpufreq/cpuinfo_max_freq'),1000)],['Governor',sourceValue(f,p+'cpufreq/scaling_governor')],['Driver',sourceValue(f,p+'cpufreq/scaling_driver')]])+
        caches.map(k=>kv([['Cache L'+val(text(f,k+'level'))+' '+val(text(f,k+'type')),sourceValue(f,k+'size')],['Line / ways',sourceValue(f,k+'coherency_line_size')+' / '+sourceValue(f,k+'ways_of_associativity')],['Shared CPUs',sourceValue(f,k+'shared_cpu_list')]])).join('')+'</details>'+meter(load)+'</div>';
    });
    html+='</div>';
    const used=Number.isFinite(mem.MemTotal)&&Number.isFinite(mem.MemAvailable)&&mem.MemTotal>=mem.MemAvailable?mem.MemTotal-mem.MemAvailable:null;
    html+=group('Memory / RAM',[['Kernel usable RAM',bytes(mem.MemTotal)],['Used (total − available)',bytes(used)],['Available',bytes(mem.MemAvailable)],['Free',bytes(mem.MemFree)],['Cached',bytes(mem.Cached)],['Buffers',bytes(mem.Buffers)],['Shared',bytes(mem.Shmem)],['Reclaimable slab',bytes(mem.SReclaimable)],['Swap total',bytes(mem.SwapTotal)],['Swap free',bytes(mem.SwapFree)],['CMA total / free',bytes(mem.CmaTotal)+' / '+bytes(mem.CmaFree)],['Physical installed RAM / LPDDR type / timings / channels','Not exposed by these kernel interfaces']]);
    if(used!==null&&mem.MemTotal>0)html+=meter(100*used/mem.MemTotal,'RAM used');
    html+=group('Swap / zram',[['/proc/swaps',sourceValue(f,'/proc/swaps')],...Object.keys(f).filter(k=>k.startsWith('/sys/block/zram')).map(k=>[k,sourceValue(f,k)])]);
    html+=group('Thermal sensors (kernel names)',Object.keys(f).filter(k=>k.endsWith('/type')&&k.includes('/thermal_zone')).map(k=>[sourceValue(f,k),(()=>{const v=text(f,k.slice(0,-4)+'temp');return v!==null&&/^-?\d+$/.test(v)?(Number(v)/1000).toFixed(1)+' °C':'Not reported';})()]));
    return html+rawSources(f);
  }
  function rawSources(f) {
    return '<details data-key="sources" class="inspector-group"><summary>Read sources &amp; field status</summary>'+
      kv(Object.keys(f).sort().map(k=>[k,sourceValue(f,k)]))+'</details>';
  }
  function graphicsView(g, detailed) {
    if(!g.valid)return '<h3>Active graphics stack</h3>'+hint('Unavailable or stale — no verified live layer status. No sample is used.');
    const l=g.layers,fb=g.fb,t=g.telemetry,ph=obj(l.phoc),eg=obj(l.egl),probe=obj(eg.probe),kg=obj(l.kernel_gpu),wk=obj(l.webkit),dm=obj(l.linux_dmabuf),v=obj(l.video),gtk3=obj(l.gtk3),gtk4=obj(l.gtk4),p=obj(l.profile_summary);
    const rows=[['Compositor',ph.running===true?'Phoc (running)':ph.running===false?'Phoc not running':null],['Renderer request (WLR)',ph.wlr_renderer_requested],['Backend request (WLR)',ph.wlr_backends_requested],['Renderer (EGL probe)',p.renderer],['GPU acceleration (compositor)',ph.accelerated],['EGL / GLES (probe)',[probe.egl_version,probe.gl_version].filter(Boolean).join(' / ')],['GL renderer (cached probe)',probe.renderer],['Kernel GPU driver',kg.driver],['Wayland DMA-BUF protocol',dm.protocol],['DMA-BUF formats / modifiers',(dm.formats||[]).length||null],['WebKit GPU rendering',wk.gpu_rendering],['WebKit transport (not whole pipeline)',wk.transport],['DRM directory detected',kg.dri_present],['DRM nodes / driver',kg.drm_nodes],['udmabuf node',kg.udmabuf],['GBM library mapped in Phoc (not import proof)',ph.gbm_library],['VGEM detected (not GPU acceleration)',kg.vgem_detected],['GBM import active','Not independently measured'],['Final presentation backend',fb.backend],['Presenter identity / telemetry verified',g.verified],['CPU framebuffer fallback',fb.cpu_fallback_active],['DMA-BUF presentation active',g.active&&fb.dma_buf_active===true?'Verified active':'Not proven active'],['Zero CPU copy (presentation stage)',g.zeroCPU?'Verified active':'Not proven active'],['Direct compositor output / scanout',g.direct?'Verified active':'Not proven active'],['Extra GPU blit',g.active?fb.extra_gpu_blit:null],['Panel on',t.display_on],['Framebuffer geometry',fb.geometry],['Hardware decoding status',v.status],['Hardware encoding status','Not measured separately'],['GTK3 / GTK4',val(gtk3.status)+' / '+val(gtk4.status)]];
    let html='<h3>Active graphics stack</h3>'+hint('Live layer evidence sampled '+new Date(g.timestamp*1000).toLocaleTimeString()+' · renderer capability ≠ client transport ≠ final presentation.')+group('Graphics pipeline',rows);
    if(detailed)html+=group('Presenter telemetry (verified owner only)',[['Frames completed',t.completed],['Frames submitted',t.submitted],['FPS (1s / 5s)',val(t.fps_1s)+' / '+val(t.fps_5s)],['Frame time p50/p95/p99 (ms)',[t.ft_ms_p50_5s,t.ft_ms_p95_5s,t.ft_ms_p99_5s].map(val).join(' / ')],['Acquire fences',t.acquire_fences],['Synchronous producers',t.synchronous_producers],['Fence timeouts',t.fence_timeouts],['Failed commits',t.failed_commits],['Buffer reuse',t.reuse],['Wake pending',t.wake_pending],['Fatal',t.fatal],['Display writer count',Array.isArray(fb.writers)?new Set(fb.writers.map(x=>x.pid)).size:null],['Frames healthy',fb.frames_ok]])+
      group('Video hardware (inventory, not active playback)',[['MFC nodes',v.driver_nodes],['Firmware paths',v.firmware_present],['GStreamer guard',v.gstreamer_guard_installed],['Reason',v.reason],['Source note',v.note]])+
      group('Transport and probe sources',[['DMA-BUF source',dm.source],['Formats',dm.formats],['Linear only',dm.linear_only],['EGL library',eg.vendor_library],['Kernel version files',kg.version_files],['Profile requested / active',val(p.requested)+' / '+val(p.active)]]);
    return html;
  }
  function gpuView(d,g) {
    const f=d.fields,l=g.valid?g.layers:{},probe=obj(obj(l.egl).probe),kg=obj(l.kernel_gpu);
    let html='<h3>GPU &amp; VRAM</h3>'+hint('Live fixed kernel reads · '+new Date(d.timestamp*1000).toLocaleTimeString())+
      group('Graphics processor',[['Renderer (cached EGL probe)',probe.renderer],['OpenGL ES',probe.gl_version],['EGL',probe.egl_version],['Kernel driver',kg.driver],['Device node',kg.device],['Driver version',sourceValue(f,'/sys/module/mali/version')],['kbase version',sourceValue(f,'/sys/module/mali_kbase/version')],['GPU info',sourceValue(f,'/sys/class/misc/mali0/device/gpuinfo')],['Shader count / process / bus width / Vulkan','Not independently measured']]);
    const dirs=[...new Set(Object.keys(f).filter(p=>p.startsWith('/sys/class/devfreq/')).map(p=>p.slice(0,p.lastIndexOf('/')+1)))];
    html+=group('GPU clocks &amp; sensors',dirs.flatMap(p=>[[p,sourceValue(f,p+'name')],['Current clock',mhz(text(f,p+'cur_freq'),1e6)],['Min / max',mhz(text(f,p+'min_freq'),1e6)+' / '+mhz(text(f,p+'max_freq'),1e6)],['Available frequencies (Hz)',sourceValue(f,p+'available_frequencies')],['Governor',sourceValue(f,p+'governor')],['Driver load (raw; units driver-specific)',sourceValue(f,p+'load')]]));
    const cards=[...new Set(Object.keys(f).filter(p=>p.endsWith('/mem_info_vram_total')).map(p=>p.slice(0,p.lastIndexOf('/')+1)))];
    html+=group('VRAM / GPU memory',[['Memory model','Integrated GPUs may use shared system RAM; a dedicated capacity is not inferred.'],['Mali GPU memory (raw driver units)',sourceValue(f,'/sys/class/misc/mali0/device/gpu_memory')],['kbase aggregate (raw; units need target ABI confirmation)',sourceValue(f,'/sys/kernel/debug/mali0/gpu_memory')],['Mali mem_usage (raw)',sourceValue(f,'/sys/class/misc/mali0/device/mem_usage')],...cards.flatMap(p=>[[p+'vendor / device',sourceValue(f,p+'vendor')+' / '+sourceValue(f,p+'device')],['Dedicated VRAM total',bytes(numeric(text(f,p+'mem_info_vram_total')))],['Dedicated VRAM used',bytes(numeric(text(f,p+'mem_info_vram_used')))],['GTT total / used',bytes(numeric(text(f,p+'mem_info_gtt_total')))+' / '+bytes(numeric(text(f,p+'mem_info_gtt_used')))],['GPU busy (%)',sourceValue(f,p+'gpu_busy_percent')]]),['Shared allocations / bandwidth','Not reported unless a driver exports accounting; not equal to total RAM.']]);
    html+=group('Vendor GPU attributes (raw; driver-specific units)',Object.keys(f).filter(k=>k.startsWith('/sys/devices/')&&/gpu|mali|g3d/i.test(k)).map(k=>[k,sourceValue(f,k)]));
    return html+graphicsView(g,false)+rawSources(f);
  }
  if(!w)return {ticks,usage,memory,cpuinfo,hardwareValid,graphicsFacts,esc};
  const doc=w.document, el=id=>doc.getElementById(id);
  let timer=null,busy=false,closed=false,epoch=0;
  function tab(){const x=doc.querySelector('.tab.active');return x?x.dataset.tab:'device';}
  function visible(){return !closed&&!doc.hidden;}
  function schedule(ms){clearTimeout(timer);if(visible()&&['device','graphics','cpu','gpu'].includes(tab()))timer=setTimeout(refresh,ms);}
  function replaceContent(id,html){
    const e=el(id);if(!e)return;
    const opened=new Set(Array.from(e.querySelectorAll('details[open][data-key]')).map(x=>x.dataset.key));
    e.innerHTML=html;
    e.querySelectorAll('details[data-key]').forEach(x=>{x.open=opened.has(x.dataset.key);});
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
      if(current==='cpu'||current==='gpu')d=await call('devmgmt','hardware',{section:current});
      if(current!=='cpu')g=graphicsFacts(await call('devmgmt','graphics',{}),Date.now()/1000);
      if(!visible()||epoch!==version||tab()!==current)return;
      if(current==='cpu'||current==='gpu'){
        const id=current+'-inspector';
        if(hardwareValid(d,current,Date.now()/1000))replaceContent(id,current==='cpu'?cpuView(d):gpuView(d,g));
        else unavailable(id);
      }else if(current==='device')el('device-graphics').innerHTML=graphicsView(g,true);
      else {
        el('graphics-verdict').textContent=g.valid?'Live provider evidence':'Unavailable or stale';
        el('graphics-stages').innerHTML=graphicsView(g,true);
        el('graphics-detail').textContent='No graphics test or hardware mutation is run by passive refresh.';
      }
    }finally{busy=false;schedule(epoch!==version?0:6000);}
  }
  function changed(){epoch++;clearTimeout(timer);previous=null;previousAt=null;if(!busy)schedule(0);}
  doc.querySelectorAll('.tab').forEach(e=>e.addEventListener('click',changed));
  el('refresh').addEventListener('click',()=>{epoch++;if(!busy)schedule(0);});
  el('graphics-refresh').addEventListener('click',()=>{epoch++;if(!busy)schedule(0);});
  doc.addEventListener('visibilitychange',changed);
  w.addEventListener('pagehide',()=>{closed=true;epoch++;clearTimeout(timer);});
  w.addEventListener('pageshow',()=>{closed=false;changed();});
  el('close').addEventListener('click',()=>{closed=true;epoch++;clearTimeout(timer);},true);
  schedule(0);
}));
