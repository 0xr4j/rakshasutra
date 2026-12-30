// A continuous trefoil, with dyed strands winding around the tube.
(() => {
  const T=window.RS3D, box=document.querySelector('.thread-art');
  if (!T || !box) return;
  const cover=box.closest('header'), control=cover.querySelector('.thread-motion');
  const reduce=matchMedia('(prefers-reduced-motion: reduce)');
  let renderer;
  try {
    renderer=new T.WebGLRenderer({alpha:true,antialias:true,powerPreference:'low-power'});
  } catch { return; }
  const canvas=renderer.domElement;
  const scene=new T.Scene(), camera=new T.PerspectiveCamera(36,1,.1,50);
  camera.position.z=12.25;
  const points=[];
  for(let i=0;i<240;i++){
    const t=i*Math.PI/120;
    points.push(new T.Vector3(Math.sin(t)+2*Math.sin(2*t),
      Math.cos(t)-2*Math.cos(2*t),-1.18*Math.sin(3*t)));
  }
  const curve=new T.CatmullRomCurve3(points,true);
  const tube=new T.TubeGeometry(curve,360,.245,28,true);
  const cloth=document.createElement('canvas');
  cloth.width=1536;
  cloth.height=384;
  const ctx=cloth.getContext('2d');
  const palette=['#981320','#ed4320','#ff7540','#c51d14','#870b23','#ed321d','#ffbd46','#ffecad','#b96913','#bf1816','#ff5530','#f63c19'];
  for(let i=-36;i<12;i++){
    const y=i*32;
    const grad=ctx.createLinearGradient(0,y,0,y+32);
    grad.addColorStop(0,'#681322');
    grad.addColorStop(.16,palette[(i+36)%12]);
    grad.addColorStop(.75,palette[(i+36)%12]);
    grad.addColorStop(1,'#721522');
    ctx.fillStyle=grad;
    ctx.save();
    ctx.transform(1,.75,0,1,0,0);
    ctx.fillRect(0,y,1536,32);
    ctx.fillStyle='#fff6ca48';
    for(let k=0;k<4;k++)ctx.fillRect(0,y+5+5*k,1536,1.4);
    ctx.restore();
  }
  const map=new T.CanvasTexture(cloth);
  map.colorSpace=T.SRGBColorSpace;
  const knot=new T.Mesh(tube,new T.MeshStandardMaterial({map,roughness:.44,metalness:.12}));
  scene.add(knot,new T.HemisphereLight(0xffefd5,0xb14c47,1.5));
  const sun=new T.DirectionalLight(0xfff3e1,2.7);
  sun.position.set(-4,6,4);
  scene.add(sun);
  const rim=new T.DirectionalLight(0xff9349,3.2);
  rim.position.set(4,1,-4);
  scene.add(rim);
  box.append(canvas);
  let raf=0, visible=false, paused=reduce.matches, last=0, time=0, tx=0, ty=0, x=0, y=0;
  function draw(now){
    raf=0;
    if(!visible || document.hidden || renderer.getContext().isContextLost())return;
    const dt=Math.min(.05,Math.max(0,(now-last)/1000));
    last=now;
    if(!paused){
      time+=dt;
      x+=(tx-x)*(1-Math.exp(-dt*4));
      y+=(ty-y)*(1-Math.exp(-dt*4));
    }
    knot.rotation.set(-.29+y+.13*Math.sin(time*.51),.24+x+.28*Math.sin(time*.34),.45+.17*Math.sin(time*.39));
    renderer.render(scene,camera);
    box.classList.add('woven');
    if(!paused)request();
  }
  function request(){if(!raf && visible && !document.hidden)raf=requestAnimationFrame(draw)}
  function update(){
    control.textContent=paused?'Play motion':'Pause motion';
    control.hidden=false;
    request();
  }
  control.onclick=()=>{paused=!paused;update()};
  reduce.addEventListener('change',e=>{paused=e.matches;update()});
  cover.addEventListener('pointermove',e=>{
    if(paused || e.pointerType==='touch')return;
    tx=(e.clientX/innerWidth-.5)*.69;
    ty=(e.clientY/innerHeight-.5)*.46;
  });
  cover.addEventListener('pointerleave',()=>{tx=ty=0});
  new ResizeObserver(()=>{
    const size=box.clientWidth;
    renderer.setPixelRatio(Math.min(devicePixelRatio,1.65,1500/Math.max(1,size)));
    renderer.setSize(size,size,false);
    request();
  }).observe(box);
  new IntersectionObserver(([entry])=>{visible=entry.isIntersecting;request()}).observe(cover);
  document.addEventListener('visibilitychange',request);
  canvas.addEventListener('webglcontextlost',()=>{box.classList.remove('woven');control.hidden=true});
  canvas.addEventListener('webglcontextrestored',update);
  update();
})();
