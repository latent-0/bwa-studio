"""Ravi's daily metrics as graphs on the dashboard: clicks, Get Quote clicks, cost and revenue per day for each ad network.
Loads in the background from /api/networks. One small chart per measure (never two scales on one chart), with a table view."""
import ui

ui.CSS = ui.CSS + """
.nwh{display:flex;align-items:baseline;gap:10px;flex-wrap:wrap;margin:0 0 10px}.nwh h2{margin:0;font:600 19px var(--fd)}.nwh span{color:var(--mut);font-size:12.5px}
.nwh select{margin-left:auto;height:32px}
.nwg{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:12px;margin-bottom:10px}
.nwc{background:var(--surface);border:1px solid var(--line);border-radius:14px;padding:14px 16px;position:relative}
.nwc h3{margin:0;font:600 13px var(--fb);color:var(--mut)}.nwc b.t{display:block;font:600 24px/1.2 var(--fd);color:var(--ink);margin-bottom:6px}
.nwc svg{display:block;width:100%;height:auto;overflow:visible}.nwc svg text{font:14px var(--fb);fill:var(--mut)}
.nwc .gl{stroke:var(--line)}.nwc .bar{fill:var(--accent)}.nwc g:hover .bar,.nwc g:focus .bar{fill:var(--accent2)}.nwc g{outline:none}
.nwtip{position:absolute;pointer-events:none;background:var(--ink);color:var(--surface);border-radius:8px;padding:5px 9px;font:12px var(--fb);white-space:nowrap;transform:translate(-50%,-100%);display:none;z-index:3}
.nwt{margin-bottom:22px;font-size:13px}.nwt summary{cursor:pointer;color:var(--mut)}.nwt div{max-height:340px;overflow:auto;margin-top:8px}
@media(max-width:900px){.nwg{grid-template-columns:1fr}}
"""


def section():
    return ("""<section id="nw"><div class="nwh"><h2>Daily ad network numbers</h2><span id="nwnote">Loading from Everflow...</span>
<select id="nwsel" aria-label="Ad network"><option value="">All ad networks</option></select></div><div class="nwg" id="nwg"></div>
<details class="nwt"><summary>Show as a table</summary><div id="nwtab"></div></details></section>
<script>(function(){var M=[['clicks','Clicks',0],['quotes','Get Quote clicks',0],['cost','Cost recorded in Everflow',1],['revenue','Revenue',1]],D;
function f(v,m){return (m?'$':'')+Number(v).toLocaleString('en-US',m?{minimumFractionDigits:2,maximumFractionDigits:2}:{});}
function ax(v,m){var s=v>=1e6?(v/1e6)+'M':v>=1e3?(v/1e3)+'K':v;return (m?'$':'')+s;}
function top(v){if(v<=0)return 1;var p=Math.pow(10,Math.floor(Math.log10(v))),n=v/p;return (n<=1?1:n<=2?2:n<=5?5:10)*p;}
function day(s){return new Date(s+'T12:00:00').toLocaleDateString('en-US',{month:'short',day:'numeric'});}
function vals(k){var n=document.getElementById('nwsel').value,L=n?[n]:Object.keys(D.networks);return D.days.map(function(_,i){return L.reduce(function(a,x){return a+D.networks[x][k][i];},0);});}
function draw(){var g=document.getElementById('nwg');g.innerHTML='';var all={};
M.forEach(function(m){var v=all[m[0]]=vals(m[0]),sum=v.reduce(function(a,b){return a+b;},0),t=top(Math.max.apply(0,v)),W=520,H=170,L=58,B=26,ph=H-B-6,st=(W-L)/v.length,w=Math.min(24,st-2);
var s='';[0,.5,1].forEach(function(q){var y=6+ph*(1-q);if(q===.5&&!m[2]&&t<2)return;s+='<line class="gl" x1="'+L+'" x2="'+W+'" y1="'+y+'" y2="'+y+'"/><text x="'+(L-6)+'" y="'+(y+4)+'" text-anchor="end">'+ax(t*q,m[2])+'</text>';});
v.forEach(function(x,i){var X=L+i*st+(st-w)/2,h=x>0?Math.max(1.5,ph*x/t):0,y=6+ph-h,r=Math.min(4,h,w/2);
s+='<g tabindex="0" data-i="'+i+'" aria-label="'+day(D.days[i])+': '+f(x,m[2])+'"><rect x="'+(L+i*st)+'" y="0" width="'+st+'" height="'+(H-B)+'" fill="transparent"/>'+(h?'<path class="bar" d="M'+X+','+(y+h)+'V'+(y+r)+'Q'+X+','+y+' '+(X+r)+','+y+'H'+(X+w-r)+'Q'+(X+w)+','+y+' '+(X+w)+','+(y+r)+'V'+(y+h)+'Z"/>':'')+'</g>';
if(i%7===1)s+='<text x="'+(L+i*st+st/2)+'" y="'+(H-4)+'" text-anchor="middle">'+day(D.days[i])+'</text>';});
var c=document.createElement('div');c.className='nwc';c.innerHTML='<h3>'+m[1]+'</h3><b class="t">'+f(sum,m[2])+'</b><svg viewBox="0 0 '+W+' '+H+'" role="group" aria-label="'+m[1]+' per day">'+s+'</svg><div class="nwtip"></div>';
var tip=c.querySelector('.nwtip');c.querySelectorAll('g').forEach(function(e){function on(){var i=+e.getAttribute('data-i'),a=e.getBoundingClientRect(),b=c.getBoundingClientRect(),p=e.querySelector('.bar'),y=p?p.getBoundingClientRect().top:a.bottom;
tip.textContent=day(D.days[i])+': '+f(v[i],m[2]);tip.style.display='block';var hw=tip.offsetWidth/2;tip.style.left=Math.min(b.width-hw-6,Math.max(hw+6,a.left-b.left+a.width/2))+'px';tip.style.top=(y-b.top-6)+'px';}
function off(){tip.style.display='none';}e.onmouseenter=on;e.onfocus=on;e.onmouseleave=off;e.onblur=off;});g.appendChild(c);});
document.getElementById('nwtab').innerHTML='<table class="sbt"><thead><tr><th>Day</th>'+M.map(function(m){return '<th class="n">'+m[1]+'</th>';}).join('')+'</tr></thead><tbody>'+D.days.map(function(d,i){return '<tr><td>'+day(d)+'</td>'+M.map(function(m){return '<td class="n">'+f(all[m[0]][i],m[2])+'</td>';}).join('')+'</tr>';}).reverse().join('')+'</tbody></table>';}
fetch('/api/networks').then(function(r){return r.json();}).then(function(j){var n=document.getElementById('nwnote');if(!j.ok||j.error){n.textContent=j.error||'Could not load';if(!j.ok)return;}
D=j;if(!j.error)n.textContent='Last '+j.days.length+' days, from Everflow. Updated '+j.made.slice(5,16)+'.';var s=document.getElementById('nwsel');Object.keys(j.networks).forEach(function(k){s.add(new Option(k,k));});s.onchange=draw;draw();
}).catch(function(){document.getElementById('nwnote').textContent='Daily numbers could not load.';});})();</script>""")
