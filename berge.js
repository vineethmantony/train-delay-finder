// The mountain range under the search: real delays, the highest peak carries the snow and its name.
// P: [{x: 0..1, v: minutes, l: name}], el: container, say: text for the highest peak
window.berge=(el,P,say,hint)=>{P=P.filter(p=>p.v>=0);if(P.length<2){el.hidden=true;el.innerHTML='';return}el.hidden=false;
 const W=Math.max(320,el.clientWidth||360),H=118,B=H,top=Math.max(6,...P.map(p=>p.v)),pad=24,X=p=>pad+p.x*(W-2*pad),h=p=>10+Math.max(0,p.v)/top*62,wide=p=>(22+h(p)*.62)*Math.min(1.5,Math.max(1,W/600));
 const hi=P.reduce((a,p)=>p.v>a.v?p:a),r=(p,k)=>{const s=Math.sin(p.x*97+p.v*13+k*7);return s*4};let g='';
 for(const p of [...P].sort((a,b)=>b.v-a.v)){const x=X(p),y=B-h(p),w=wide(p),m=x+r(p,1),f=p===hi;
  g+=`<path class="m1" d="M${x-w} ${B}L${x-w*.45+r(p,2)} ${B-h(p)*.5}L${x} ${y}L${x+w*.42+r(p,3)} ${B-h(p)*.54}L${x+w} ${B}z"/><path class="m2" d="M${x} ${y}L${x+w*.42+r(p,3)} ${B-h(p)*.54}L${x+w} ${B}L${m} ${B}L${m-5} ${B-h(p)*.45}z"/>`;
  if(f){const q=h(p)*.36;g+=`<path class="m3" d="M${x} ${y-1}L${x+w*.3} ${y+q}l${-w*.13} -4l${-w*.12} 7l${-w*.12} -7l${-w*.1} 5L${x-w*.3} ${y+q}z"/>`}}
 const hx=X(hi),a=hx<W*.3?'start':hx>W*.7?'end':'middle',tx=a==='start'?Math.max(4,hx-14):a==='end'?Math.min(W-4,hx+14):hx;
 el.innerHTML=`<svg viewBox="0 0 ${W} ${H}" width="100%" height="${H}" role="img" aria-label="${say(hi)}. ${hint}">${g}<text x="${tx}" y="${B-h(hi)-12}" text-anchor="${a}">${say(hi)}</text></svg>`};
