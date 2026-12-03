/* Optional Nuxel Home companion: fixed media operations, no unlock or credentials. */
(function () {
  'use strict';
  const lock = document.getElementById('lockscreen');
  const meta = lock && lock.querySelector('.lockscreen-meta');
  const auth = document.getElementById('lockscreen-auth');
  if (window.parent !== window || !meta || !window.NuxelHost || !window.NuxelHost.available) return;
  const card = document.createElement('div'); card.id = 'amp-lock-media'; card.hidden = true;
  card.setAttribute('role','group'); card.setAttribute('aria-label','Nuxel Amp playback');
  const label = document.createElement('span'); label.textContent = 'Nuxel Amp';
  const button = document.createElement('button'); button.type = 'button'; button.textContent = 'Pause';
  const canvas = document.createElement('canvas'); canvas.hidden=true; canvas.width=320;canvas.height=120;
  canvas.setAttribute('aria-hidden','true'); const ctx=canvas.getContext('2d');
  card.append(label,button,canvas); meta.after(card);
  let playing=false, timer=null, busy=false, epoch=0, phase=0, lastStatus=0, history=[];
  const colors=['#14efff','#f42bda','#5966ff','#80ff45'];
  const active=()=>!lock.hidden && document.body.classList.contains('lockscreen-active') &&
    !document.body.classList.contains('display-off') && !lock.classList.contains('lockscreen-panel-open') &&
    (!auth || auth.hidden) && !document.hidden;
  function clearFrame(){canvas.hidden=true;history=[];if(ctx)ctx.clearRect(0,0,320,120);}
  function schedule(delay){clearTimeout(timer);timer=active()?setTimeout(refresh,delay):null;}
  const valid=(a,n)=>Array.isArray(a)&&a.length===n&&a.every(v=>Number.isInteger(v)&&v>=0&&v<=255);
  function render(frame){
    if(!ctx||!frame.ok||!frame.available||!valid(frame.levels,24)||!valid(frame.wave,128)||!Number.isInteger(frame.preset)||frame.preset<0||frame.preset>13){clearFrame();return false;}
    canvas.hidden=false;
    const w=320,h=120,cx=160,cy=60,r=57,lv=frame.levels.map(v=>v/255),wave=frame.wave.map(v=>v/127.5-1),bass=(lv[0]+lv[1]+lv[2])/3;
    phase=(phase+.07+bass*.14)%(2*Math.PI);history.push(wave);if(history.length>18)history.shift();
    ctx.fillStyle='#020510';ctx.fillRect(0,0,w,h);ctx.lineWidth=1.5;
    function line(points,k,alpha=1){ctx.globalAlpha=alpha;ctx.strokeStyle=colors[k%4];ctx.beginPath();points.forEach((p,i)=>i?ctx.lineTo(...p):ctx.moveTo(...p));ctx.stroke();ctx.globalAlpha=1;}
    if(frame.preset===0||frame.preset===1){const n=frame.preset===0?8:14;for(let k=0;k<n;k++){let pts=[];for(let i=0;i<=72;i++){const a=i*Math.PI/36+phase+k*.13,d=r*(.08+.88*k/n)*(1+.17*lv[i%24]+.12*wave[i]);pts.push([cx+Math.cos(a)*d,cy+Math.sin(a)*d]);}line(pts,k,.55);}}
    else if(frame.preset===2){for(let k=0;k<3;k++)line(wave.map((v,i)=>[i*w/127,cy+v*h*(.29-k*.055)]),k,k? .35:1);}
    else if(frame.preset===3){lv.forEach((v,i)=>{ctx.fillStyle=colors[Math.floor(i/6)];ctx.fillRect(i*w/24+1,h*.8-v*h*.7,w/24-2,v*h*.7);ctx.globalAlpha=.22;ctx.fillRect(i*w/24+1,h*.8,w/24-2,v*h*.17);ctx.globalAlpha=1;});}
    else if(frame.preset===4){lv.forEach((v,i)=>{const a=i*Math.PI/12+phase;line([[cx+Math.cos(a)*r*.18,cy+Math.sin(a)*r*.18],[cx+Math.cos(a)*r*(.25+.7*v),cy+Math.sin(a)*r*(.25+.7*v)]],Math.floor(i/6));});}
    else if(frame.preset===5){[9,17,31].forEach((d,k)=>line(wave.map((v,i)=>[cx+v*r,cy+wave[(i+d)%128]*r]),k,.8));}
    else if(frame.preset<8) {history.forEach((f,k)=>line(f.map((v,i)=>[i*w/127,(frame.preset===6?cy+(k-history.length)*1.6:h*.1+k*4.5)+v*h*.2]),Math.floor(k/4),.15+.65*k/history.length));}
    else {
      // Compact CPU-bounded versions of the six Studio presets.
      const tau=2*Math.PI, energy=lv.reduce((a,b)=>a+b,0)/24;
      const polar=(a,d)=>[cx+Math.cos(a)*d,cy+Math.sin(a)*d];
      const neon=['#19efff','#5e52ff','#fa26a6','#fa8f24','#7aff57','#ad3dff'];
      function trace(points,k,alpha=.7){ctx.strokeStyle=neon[k%6];ctx.globalAlpha=alpha;ctx.lineWidth=1;ctx.beginPath();points.forEach((p,i)=>i?ctx.lineTo(...p):ctx.moveTo(...p));ctx.stroke();ctx.globalAlpha=1;}
      if(frame.preset===8){
        for(let k=0;k<18;k++){let pts=[];for(let i=0;i<=72;i++){const a=i*tau/72+phase*.32,d=r*(.27+.70*k/17)*(1+.11*lv[(Math.floor(i/3)+k)%24]+.055*wave[(i+k*3)%128]),x=d*Math.cos(a),y=d*Math.sin(a)*(.34+.11*bass),tilt=-.36+.10*Math.sin(phase);pts.push([cx+x*Math.cos(tilt)-y*Math.sin(tilt),cy+x*Math.sin(tilt)+y*Math.cos(tilt)]);}trace(pts,Math.floor(k/3),.25+.5*energy);}
        for(let k=0;k<12;k++){const a=k*tau/12+phase,d=r*(.37+.49*lv[k*2]);trace([polar(a,r*.31),polar(a+.15,d),polar(a+.27,d+r*.055)],k,.7);}
      }else if(frame.preset===9){
        const horizon=h*.40;for(let k=0;k<10;k++){const z=((k+phase/tau)/10)%1,y=horizon+(h-horizon)*z*z;trace([[0,y],[w,y]],k%3?1:0,.2+.45*z);}
        for(let k=-8;k<=8;k++)trace([[cx+k*w*.017,horizon],[cx+k*w*.15,h]],0,.24);
        for(let k=8;k>=1;k--){const z=k/8,span=w*(.12+.8*z),y=horizon+(h-horizon)*z*z;trace(Array.from({length:48},(_,i)=>[cx+span*(i/47-.5),y-h*(.055+.16*z)*lv[(Math.floor(i/2)+k)%24]]),Math.floor(k/2)+2,.3+.6*z);}
        for(let k=0;k<7;k++){const y=horizon-h*.035-k*h*.021,rr=r*(.33-.025*k)*(1+.12*bass);trace([[cx-rr,y],[cx+rr,y]],3,.55);}
      }else if(frame.preset===10){
        for(let k=0;k<12;k++){let pts=[];for(let i=0;i<=96;i++){const a=i*tau/96,d=r*(.18+.055*k)*(.70+.26*Math.cos((5+k%3)*a+phase*(k%2?1:-1))+.15*lv[(Math.floor(i/4)+k)%24]+.08*wave[(i+k)%128]);pts.push(polar(a+phase*.18+k*.075,d));}trace(pts,k,.25+.6*energy);}
      }else if(frame.preset===11){
        for(let k=0;k<12;k++){let pts=[];for(let i=0;i<80;i++){const t=i/79,a=k*tau/12+t*7.7+phase*.48,d=r*(.10+.86*t)*(1+.08*lv[(Math.floor(t*23)+k)%24]+.07*wave[(i+k*5)%128]);pts.push(polar(a,d));}trace(pts,k,.3+.6*energy);const t=(phase/tau+k*.17)%1,a=k*tau/12+t*7.7+phase*.48,d=r*(.10+.86*t);trace([polar(a-.09,d*.98),polar(a,d),polar(a+.09,d*1.02)],k+3,.9);}
      }else if(frame.preset===12){
        for(let sector=0;sector<8;sector++){const center=sector*tau/8+phase*.24;for(let k=0;k<5;k++){let pts=[],other=[];for(let i=0;i<=24;i++){const a=(i/24-.5)*.70,d=r*(.12+k*.145+.19*Math.abs(wave[(i*3+k*7)%128])+.09*lv[(i+k*3)%24]);pts.push(polar(center+a,d));other.push(polar(center-a,d));}trace(pts.concat(other.reverse(),[pts[0]]),sector+k,.3+.5*energy);}}
      }else if(frame.preset===13){
        for(let k=0;k<18;k++){let pts=[];for(let i=0;i<=64;i++){const t=i/64,a=t*tau*1.25+k*.37+phase*.27,d=r*(.12+.70*t)*(.73+.20*Math.sin(a*3+k*.8)+.20*lv[(Math.floor(i/3)+k)%24]);pts.push([cx+Math.cos(a)*d,cy+Math.sin(a)*d*.82+wave[(i+k*5)%128]*r*.12]);}trace(pts,k,.2+.4*energy);}
        for(let i=0;i<48;i++){const a=i*2.399963+phase*.14,v=lv[i%24],d=r*(.20+.73*((i*37%73)/73));trace([polar(a,d),polar(a+.022+.025*v,d+r*(.015+.05*v))],i,.2+.6*v);}
      }
    }
    return true;
  }
  async function refresh(){
    if(!active()){card.hidden=true;clearFrame();return;}
    if(busy){schedule(200);return;}busy=true;const generation=epoch;let delay=1500;
    try{
      if(Date.now()-lastStatus>1500 || card.hidden){
        const reply=await window.NuxelHost.call('amp-lock.status',{});
        if(generation!==epoch||!active())return;
        lastStatus=Date.now();card.hidden=!(reply.ok&&reply.available&&typeof reply.playing==='boolean');
        playing=!card.hidden&&reply.playing;button.textContent=playing?'Pause':'Play';
      }
      if(!card.hidden&&playing){const frame=await window.NuxelHost.call('amp-lock.frame',{});if(generation!==epoch||!active())return;delay=render(frame)?100:1500;}
      else clearFrame();
    }catch(_){card.hidden=true;clearFrame();}
    finally{busy=false;schedule(delay);}
  }
  function reconcile(){epoch++;lastStatus=0;if(!active()){card.hidden=true;clearFrame();}schedule(0);}
  for(const name of ['pointerdown','pointerup','pointermove','pointercancel'])card.addEventListener(name,e=>e.stopPropagation());
  button.addEventListener('click',async e=>{
    e.stopPropagation();if(!e.isTrusted||!active()||card.hidden)return;
    // Invalidate outstanding frame replies; the request loop will reconcile.
    epoch++;const generation=epoch;button.disabled=true;
    try{await window.NuxelHost.call(playing?'amp-lock.pause':'amp-lock.play',{});}
    finally{button.disabled=false;if(generation===epoch){lastStatus=0;clearFrame();schedule(0);}}
  });
  const observer=new MutationObserver(reconcile);
  observer.observe(lock,{attributes:true,attributeFilter:['hidden','class']});
  observer.observe(document.body,{attributes:true,attributeFilter:['class']});
  if(auth)observer.observe(auth,{attributes:true,attributeFilter:['hidden','class']});
  document.addEventListener('visibilitychange',reconcile);
  document.addEventListener('nuxel:lockscreen-shown',reconcile);
  document.addEventListener('nuxel:lockscreen-hidden',reconcile);
  reconcile();
})();
