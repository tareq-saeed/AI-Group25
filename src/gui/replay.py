import json


from gui.graph_view import circular_positions, colour_css


def replay_html(graph, edges, frames):
    """Embed the topology once; each frame supplies vertex colours and cut membership."""
    index = {v: i for i, v in enumerate(graph.vertices)}
    positions = circular_positions(graph.vertices)
    colours = {c for f in frames for c in f["colors"]}
    payload = dict(points=[positions[v] for v in graph.vertices],
                   palette={c: colour_css(c) for c in colours}, labels=graph.vertices, edges=[(index[u], index[v]) for u, v in edges],
                   frames=frames)
    return PAGE.replace("PAYLOAD", json.dumps(payload).replace("<", r"\u003c"))


PAGE = """<!DOCTYPE html><meta charset="utf-8">
<style>
*{box-sizing:border-box}body{margin:0;padding:10px;background:#fff;color:#17212c;
font:15px system-ui,sans-serif}h3,p{margin:2px 0 5px}canvas{width:100%;height:270px;display:block}
.controls{display:flex;align-items:center;gap:6px}input{min-width:30px;flex:1}
button{padding:4px 9px}#legend{font-size:13px}
</style>
<h3 id="stage"></h3><p id="details"></p><canvas id="graph" aria-label="Candidate graph colouring"></canvas>
<p id="legend"></p><div class="controls"><button id="prev" aria-label="Previous step">◀</button>
<button id="play">Play</button><button id="next" aria-label="Next step">▶</button>
<input id="seek" type="range" min="0" value="0" aria-label="Replay step"><span id="step"></span></div>
<script>
const data=PAYLOAD;
const get=id=>document.getElementById(id), canvas=get('graph'), ctx=canvas.getContext('2d');
const slider=get('seek'), last=data.frames.length-1;
let i=0, timer=null;
slider.max=last;
function draw(){
  const f=data.frames[i], w=canvas.clientWidth, h=canvas.clientHeight, d=window.devicePixelRatio||1;
  canvas.width=w*d; canvas.height=h*d; ctx.scale(d,d);
  const n=data.labels.length, r=Math.max(1,Math.min(w,h)/2-24);
  const dot=Math.min(16,Math.max(4,Math.PI*r/n*0.8));
  const points=data.points.map(([x,y])=>[w/2+r*x,h/2-r*y]);
  let conflicts=0;
  for(const [u,v] of data.edges){
    const rejected=f.clash && f.clash.includes(data.labels[u]) && f.clash.includes(data.labels[v]);
    const clash=rejected || (f.colors[u]!==0 && f.colors[u]===f.colors[v]);
    if(clash) conflicts++;
    ctx.strokeStyle=clash?'#cc2431':'#adb6bf';ctx.lineWidth=clash?3:1;
    ctx.beginPath();ctx.moveTo(...points[u]);ctx.lineTo(...points[v]);ctx.stroke();
  }
  points.forEach(([x,y],j)=>{
    ctx.beginPath();ctx.arc(x,y,dot,0,2*Math.PI);
    ctx.fillStyle=data.palette[f.colors[j]];ctx.fill();
    ctx.strokeStyle=f.side?(f.side[j]?'#983b90':'#18578c'):'#45505c';ctx.lineWidth=3;ctx.stroke();
    ctx.fillStyle='#121820';ctx.textAlign='center';ctx.textBaseline='middle';
    ctx.font=Math.max(8,dot*0.8)+'px sans-serif';ctx.fillText(data.labels[j],x,y,dot*1.75);
  });
  get('stage').textContent=f.stage;
  get('details').textContent=f.clash?'Rejected assignment':conflicts+' conflicting edge'+(conflicts===1?'':'s');
  get('legend').textContent='Red edge = conflict'+(f.side?' · Blue outline = side A · Purple outline = side B':'');
  get('step').textContent='Frame '+(i+1)+' of '+(last+1);slider.value=i;
  get('prev').disabled=i===0;get('next').disabled=i===last;
}
function stop(){clearInterval(timer);timer=null;get('play').textContent='Play';}
function play(){
  if(i===last)i=0;draw();get('play').textContent='Pause';
  timer=setInterval(()=>{i++;draw();if(i===last)stop();},1050);
}
get('play').onclick=()=>timer?stop():play();
get('prev').onclick=()=>{stop();i=Math.max(0,i-1);draw();};
get('next').onclick=()=>{stop();i=Math.min(last,i+1);draw();};
slider.oninput=()=>{stop();i=Number(slider.value);draw();};
window.addEventListener('resize',draw);
get('play').disabled=last===0;slider.disabled=last===0;
draw();if(last>0 && !window.matchMedia('(prefers-reduced-motion: reduce)').matches)play();
</script>"""
