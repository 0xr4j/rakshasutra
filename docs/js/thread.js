// A continuous trefoil, with dyed strands winding around the tube.
(() => {
  const T=window.RS3D, box=document.querySelector('.thread-art');
  if (!T || !box) return;
  const cover=box.closest('header'), control=cover.querySelector('.thread-motion');
  const reduce=matchMedia('(prefers-reduced-motion: reduce)');
  let renderer;
  try {
    renderer=new T.WebGLRenderer({alpha:true,antialias:true,powerPreference:'high-performance'});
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
  // Bound every possible rotation by a sphere around the rotation origin.
  // Crop transparent pixels only, keeping the original projection and texel scale.
  const vertex=new T.Vector3(), positions=tube.attributes.position;
  let radius=0;
  for(let i=0;i<positions.count;i++)
    radius=Math.max(radius,vertex.fromBufferAttribute(positions,i).length());
  const coverage=radius/Math.sqrt(camera.position.z**2-radius**2)/Math.tan(camera.fov*Math.PI/360);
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
  let lost=false;
  function draw(now){
    raf=0;
    if(!visible || document.hidden || lost)return;
    const dt=Math.min(.05,Math.max(0,(now-last)/1000));
    last=now;
    if(!paused){
      time+=dt;
      x+=(tx-x)*(1-Math.exp(-dt*4));
      y+=(ty-y)*(1-Math.exp(-dt*4));
    }
    knot.rotation.set(-.29+y+.13*Math.sin(time*.51),.24+x+.28*Math.sin(time*.34),.45+.17*Math.sin(time*.39));
    renderer.render(scene,camera);
    if(!box.classList.contains('woven'))box.classList.add('woven');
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
  const mast=document.querySelector('#mast .mast-row');
  let observer;
  const resize=new ResizeObserver(()=>{
    const size=box.getBoundingClientRect().width;
    if(!size)return;
    const ratio=Math.min(devicePixelRatio,1.65,1500/size);
    const full=Math.max(1,Math.floor(Math.round(size)*ratio));
    let inset=Math.max(0,Math.floor(full*(1-coverage)/2)-2);
    // Prefer a whole physical pixel at each edge on fractional-DPR screens.
    const scale=size*devicePixelRatio/full;
    const error=i=>Math.abs(i*scale-Math.round(i*scale));
    for(let i=inset-1, limit=Math.max(0,inset-10);i>=limit;i--)
      if(error(i)<error(inset))inset=i;
    const side=full-2*inset, margin=100*inset/full;
    camera.setViewOffset(full,full,inset,inset,side,side);
    renderer.setSize(side,side,false);
    canvas.style.inset=margin+'%';
    canvas.style.width=canvas.style.height=(100-2*margin)+'%';
    // The fixed navigation can cover the last strip of canvas above the map.
    if(observer)observer.disconnect();
    observer=new IntersectionObserver(entries=>{
      visible=entries[entries.length-1].isIntersecting;
      request();
    },{rootMargin:'-'+(mast?.offsetHeight || 0)+'px 0px 0px'});
    observer.observe(canvas);
    request();
  });
  resize.observe(box);
  if(mast)resize.observe(mast);
  document.addEventListener('visibilitychange',request);
  canvas.addEventListener('webglcontextlost',()=>{lost=true;box.classList.remove('woven');control.hidden=true});
  canvas.addEventListener('webglcontextrestored',()=>{lost=false;update()});
  update();
})();
