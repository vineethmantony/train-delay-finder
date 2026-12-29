// The mountain range under the search: today's most delayed trains in Germany (today.json), the latest one is the peak.
{const T={de:{top:d=>`Spätester Zug ${d} in Deutschland`,today:'heute',yes:'gestern',on:d=>'am '+d,min:(n,m)=>`${n}: ${m} Min. zu spät`},en:{top:d=>`Most delayed train in Germany ${d}`,today:'today',yes:'yesterday',on:d=>'on '+d,min:(n,m)=>`${n}: ${m} min late`}};
let J=null;const el=document.getElementById('berge'),esc=s=>String(s).replace(/[&<>"']/g,c=>'&#'+c.charCodeAt()+';');
const nice=s=>s.replace(/\s*(\([^)]*\))\s*/g,' $1 ').trim();
const iso=d=>`${d.getFullYear()}-${String(d.getMonth()+1).padStart(2,'0')}-${String(d.getDate()).padStart(2,'0')}`;
const draw=()=>{if(!J||J.trains.length<2)return;el.hidden=false;const lang=document.documentElement.lang==='en'?'en':'de',t=T[lang],W=Math.max(320,el.clientWidth||360),H=172,P=J.trains.map((r,i)=>({x:(i+.5)/J.trains.length,v:r[0],l:r[1],way:r[4]&&r[5]?nice(r[4])+' → '+nice(r[5]):''})),top=Math.max(...P.map(p=>p.v));
 const now=new Date,y=new Date(now-864e5),d=J.day===iso(now)?t.today:J.day===iso(y)?t.yes:t.on(new Date(J.day+'T12:00').toLocaleDateString(lang==='de'?'de-DE':'en-GB',{day:'numeric',month:'long'}));
 const pad=10,X=p=>pad+p.x*(W-2*pad),h=p=>12+p.v/top*74,wide=p=>(20+h(p)*.6)*Math.min(1.6,Math.max(1,W/600)),hi=P.reduce((a,p)=>p.v>a.v?p:a),r=(p,k)=>Math.sin(p.x*97+p.v*13+k*7)*4;let g='';
 for(const p of [...P].sort((a,b)=>b.v-a.v)){const x=X(p),w=wide(p),u=h(p),R=`L${x+w*.42+r(p,3)} ${H-u*.54}L${x+w} ${H}`;
  g+=`<path class="m1" d="M${x-w} ${H}L${x-w*.45+r(p,2)} ${H-u*.5}L${x} ${H-u}${R}z"/><path class="m2" d="M${x} ${H-u}${R}L${x+r(p,1)} ${H}L${x+r(p,1)-5} ${H-u*.45}z"/>`;
  if(p===hi){const q=u*.34,s=w*.29;g+=`<path class="m3" d="M${x} ${H-u-1}L${x+s} ${H-u+q}l${-s*.44} -4l${-s*.4} 7l${-s*.4} -7l${-s*.36} 5L${x-s} ${H-u+q}z"/>`}}
 const hx=X(hi),half=W<600?170:200,tx=Math.min(W-half,Math.max(half,hx)),a=t.top(d),b=t.min(hi.l,hi.v);
 el.innerHTML=`<svg viewBox="0 0 ${W} ${H}" width="100%" height="${H}" role="img" aria-label="${esc(a+': '+b+(hi.way?', '+hi.way:''))}">${g}<text x="${tx}" y="24" text-anchor="middle" class="s">${esc(a)}</text><text x="${tx}" y="48" text-anchor="middle">${esc(b)}</text><text x="${tx}" y="70" text-anchor="middle" class="s"${hi.way.length>50?` textLength="${2*half-10}" lengthAdjust="spacingAndGlyphs"`:''}>${esc(hi.way)}</text></svg>`};
fetch('today.json').then(r=>r.ok?r.json():null).then(j=>{J=j;draw()}).catch(()=>{});
new MutationObserver(draw).observe(document.documentElement,{attributes:true,attributeFilter:['lang']});let w=innerWidth;addEventListener('resize',()=>{if(w!==innerWidth){w=innerWidth;draw()}})}
