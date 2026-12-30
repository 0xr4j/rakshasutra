// An illustrative relief, independent of the radio and route models.
(() => {
  const T = window.RS3D, root = document.querySelector('.mounts');
  if (!T || !root) return;
  const canvas = root.querySelector('canvas'), controls = root.querySelector('.flight');
  const stops = [...root.querySelectorAll('[data-detail]')];
  const motion = matchMedia('(prefers-reduced-motion: reduce)');
  let renderer;
  try {
    renderer = new T.WebGLRenderer({canvas, alpha:true, antialias:true, powerPreference:'high-performance'});
  } catch { return; }

  const scene = new T.Scene();
  const camera = new T.PerspectiveCamera(2*Math.atan(370/2050)*180/Math.PI,1000/740,10,5000);
  const V = (x,y,z) => new T.Vector3(x,y,z);
  const {sin,cos,PI,max,min,abs} = Math;
  const clamp = (x,low,high) => max(low,min(high,x));
  let seed = 145;
  const pick = () => (seed = seed*16807%2147483647)/2147483647;
  const ink = hex => new T.Color(hex);
  const basic = opts => new T.MeshBasicMaterial(opts);
  const mesh = (geometry,material) => {
    const object = new T.Mesh(geometry,material);
    scene.add(object);
    return object;
  };

  // Parameterize a sloping surface by horizontal position and descent.
  const crest = x => 192 + abs(x-825)*(x < 825 ? .618 : .39)
    + (sin(x*.045)*8+cos(x*.11)*4+sin(x*.58)*2)*min(1,abs(x-825)/70);
  function ground(x,y,lift=0){
    const fold = x+.65*y;
    const z = (y-415)*1.15 + 28*sin(fold*.033)+11*sin(fold*.083)+4*cos(.18*x+.092*y)
      + 15*cos(.042*y-.029*x);
    return V(x,740-y+lift,z+lift*.62);
  }
  // Bake the facets and conifers into a single draw call.
  const pos=[], rgb=[];
  function tri(p,q,r,c) {
    pos.push(p.x,p.y,p.z, q.x,q.y,q.z, r.x,r.y,r.z);
    // Each triangle is a single flat colour. Encode it once, rather than
    // performing the same linear-to-sRGB conversion for every covered pixel.
    const display=c.clone().convertLinearToSRGB();
    for(let j=0;j<3;j++) rgb.push(display.r,display.g,display.b);
  }
  function rock(a,b,c) {
    const normal = b.clone().sub(a).cross(c.clone().sub(a)).normalize();
    if(normal.z<0) normal.negate();
    const edge = Math.exp(-abs(740-a.y-crest(a.x))/70);
    const sun = max(0,-normal.x*.77+normal.y*.53-normal.z*.22);
    const base = ink(0x0b202e).lerp(ink(0x325869),.13+.66*sun+.17*pick());
    base.lerp(ink(0xce8052),edge*(.18+.66*sun));
    tri(a,b,c,base);
  }
  let prev;
  for(let i=0;i<=108;i++){
    const x=-230+15*i, row=[];
    for(let j=0;j<=56;j++){
      const u=x+pick()*7, h=crest(u);
      const y=h+(995-h)*j/56+(j?pick()*7:0);
      const p=ground(u,y);
      row.push(p);
      if(i && j){
        rock(prev[j-1],prev[j],p);
        rock(p,row[j-1],prev[j-1]);
      }
    }
    prev=row;
  }

  const knots=[[100,790],[199,674],[266,593],[365,564],[411,525],[389,508],
    [474,473],[556,454],[636,439],[588,405],[679,380],[744,351],
    [711,326],[810,291],[792,267],[824,247]];
  const spine = new T.CatmullRomCurve3(knots.map(([x,y])=>V(x,y,0)));
  const samples = spine.getPoints(180);
  const trail = new T.CatmullRomCurve3(samples.map(p=>ground(p.x,p.y,13)));
  const markers = [2,6,11,15].map(i=>ground(...knots[i],13));

  function fir(x,y,size) {
    const p=ground(x,y);
    const color = ink(0x071923).lerp(ink(0x214658),pick()*.55);
    for(let k=0;k<3;k++){
      const h=size*(.06+k*.23), r=size*(.205-k*.038);
      const top=V(x,p.y+h+.51*size,p.z);
      const point=i=>V(x+cos(i*PI/3)*r,p.y+h,p.z+sin(i*PI/3)*r);
      for(let i=0;i<6;i++) tri(point(i),point(i+1),top,color.clone().multiplyScalar(i===2?1.55:.85));
    }
  }
  for(let i=0;i<1370;i++){
    const x=30+pick()*1110, y=crest(x)+pick()**1.6*485;
    const h=(8+pick()**2*29)*(y>520?1.65:1);
    if(abs(x-825)<75 && y<293)continue;
    if(!samples.some(p=>abs(p.x-x)<h*.21+7 && y>p.y-8 && y<p.y+h+7))fir(x,y,h);
  }
  for(let i=0;i<51;i++) fir(485+pick()*480,764-pick()*65,60+pick()*147);
  const geo=new T.BufferGeometry();
  geo.setAttribute('position',new T.BufferAttribute(new Float32Array(pos),3));
  geo.setAttribute('color',new T.BufferAttribute(new Float32Array(rgb),3));
  const terrain=basic({vertexColors:true,side:T.DoubleSide});
  terrain.onBeforeCompile=shader=>{
    shader.fragmentShader=shader.fragmentShader.replace('#include <colorspace_fragment>','');
  };
  mesh(geo,terrain);

  const stone = color=>new T.MeshStandardMaterial({color,roughness:.87,flatShading:true});
  const wall=stone(0xd59959), roof=stone(0x653129), ledge=stone(0x283947);
  const gold=basic({color:0xffc062});
  scene.add(new T.HemisphereLight(0xffe3c4,0x43506a,1.1));
  const key=new T.DirectionalLight(0xffdda1,2.3);
  key.position.set(-510,730,80);
  scene.add(key);
  // Bake translations only. Keep every original triangle, winding and normal.
  const buildings=new Map();
  const block=(geometry,material,x,y,z)=>{
    if(!buildings.has(material)) buildings.set(material,{positions:[],normals:[],indices:[]});
    const {positions,normals,indices}=buildings.get(material);
    const offset=positions.length/3;
    geometry.translate(x,y,z);
    positions.push(...geometry.attributes.position.array);
    normals.push(...geometry.attributes.normal.array);
    for(const i of geometry.index.array) indices.push(offset+i);
  };
  const at = (geo,mat,x,y,z) => {
    const m=mesh(geo,mat);
    m.position.set(x,y,z);
    return m;
  };
  const box=(w,h,d,...args)=>block(new T.BoxGeometry(w,h,d),...args);
  const cone=(a,b,h,...args)=>block(new T.CylinderGeometry(a,b,h,8),...args);
  const base=ground(824,210);
  const Z=base.z+25;
  box(124,28,64,ledge,824,515,Z);
  box(132,5,66,wall,824,530,Z);
  for (const [x,s] of [[777,.45],[795,.68],[824,1.15],[852,.72],[870,.52]]){
    box(27*s,31*s,27*s,wall,x,531+15*s,Z);
    box(10*s,21*s,4,ledge,x,531+10*s,Z+14*s);
    box(4*s,15*s,5,gold,x,531+8*s,Z+14*s);
    for(let i=0;i<4;i++){
      const radius=(20-4*i)*s;
      cone(radius*.65,radius,11*s,roof,x,531+(35+10*i)*s,Z);
      cone(radius,radius,1.4*s,wall,x,531+(31+10*i)*s,Z);
    }
    cone(0,5*s,16*s,gold,x,531+78*s,Z);
  }
  box(2,49,2,ledge,824,646,Z);
  const cloth = new T.PlaneGeometry(52,17,18,3);
  at(cloth,basic({color:0xc22912,side:T.DoubleSide}),798,660,Z);
  const flag=cloth.attributes.position;
  const rest=flag.array.slice();

  // Bhawan sits on its own terrace beside the junction below Bhairon Ghati.
  const ivory=basic({color:0xfff4dd}), shade=basic({color:0xd7c5b3});
  const trim=basic({color:0xc34320}), lamp=basic({color:0xffce70});
  const terrace=markers[2].z+47;
  const windows=[];
  for(const [x,y,w,floors] of [[793,384,54,2],[841,392,44,3],[888,400,54,2]]){
    box(w,9,39,ledge,x,y-5,terrace);
    for(let j=-2;j<=2;j++){
      const height=16+pick()*24;
      cone(w*.16,w*.07,height,ledge,x+j*w*.19,y-6-height/2,terrace+8);
    }
    box(w+4,4,42,shade,x,y,terrace);
    for(let i=0;i<floors;i++){
      const h=y+8+i*13;
      box(w,13,31,ivory,x,h,terrace);
      box(w+3,2,35,trim,x,h+6,terrace);
      for(let j=0;j<5;j++){
        const u=x+(j-2)*w/5.6;
        windows.push(V(u,h,terrace+16));
      }
    }
  }
  // Batch the recessed openings and lit windows to limit draw calls on phones.
  for(const [w,h,z,mat] of [[6,9,0,ledge],[4,6,1,lamp]]){
    const panes=new T.BufferGeometry(), vertices=[];
    for(const v of windows){
      for(const [dx,dy] of [[-1,-1],[1,-1],[1,1],[-1,-1],[1,1],[-1,1]])
        vertices.push(v.x+dx*w/2,v.y+dy*h/2,v.z+z);
    }
    panes.setAttribute('position',new T.BufferAttribute(new Float32Array(vertices),3));
    mesh(panes,mat);
  }
  for(const [x,y,r] of [[789,411,9],[841,432,13],[884,427,8]]){
    cone(r*.42,r,r*1.45,ivory,x,y+r*.7,terrace);
    cone(0,r*.55,r*.85,gold,x,y+r*1.8,terrace);
  }
  box(1.6,22,1.6,trim,841,470,terrace);
  for(const [mat,{positions,normals,indices}] of buildings){
    const g=new T.BufferGeometry();
    g.setAttribute('position',new T.BufferAttribute(new Float32Array(positions),3));
    g.setAttribute('normal',new T.BufferAttribute(new Float32Array(normals),3));
    g.setIndex(indices);
    mesh(g,mat);
  }
  buildings.clear();
  const pennant=at(cloth,basic({color:0xe74913,side:T.DoubleSide}),825.4,475,terrace);
  pennant.scale.setScalar(.6);
  const lightAtBhawan=new T.PointLight(0xffaf48,850,85,1.5);
  lightAtBhawan.position.set(828,401,terrace+32);
  scene.add(lightAtBhawan);

  // A luminous inlaid thread with a traveling highlight.
  for(const [radius,color,opacity] of [[3.8,0xff4f1b,1],[8,0xff5814,.18],[14,0xff7b12,.075]]){
    mesh(new T.TubeGeometry(trail,280,radius,6),basic({color,opacity,transparent:opacity<1,depthWrite:opacity===1}));
  }
  const light=mesh(new T.SphereGeometry(5.8,14,10),basic({color:0xfff8dc}));
  const halo=mesh(new T.SphereGeometry(13,14,10),basic({color:0xffb132,transparent:true,opacity:.38}));
  const alternate=new T.CatmullRomCurve3([knots[2],[380,600],[474,525],knots[6],
    [525,414],[606,382],[649,355],knots[11]].map(([x,y])=>V(x,y,0)));
  const branch=alternate.getPoints(130).map(p=>ground(p.x,p.y,14));
  const marks = trail.getSpacedPoints(72).map(p=>p.add(V(0,3,4)));
  const points=new T.BufferGeometry().setFromPoints([...marks,...branch.filter((_,i)=>i%2===0)]);
  scene.add(new T.Points(points,new T.PointsMaterial({color:0xffedb0,size:2.25,sizeAttenuation:false})));

  let time=0, last=0, frame=0, visible=false, lost=false;
  let paused=motion.matches, target=0, pan=0, zoom=1, cx=500, cy=370;
  let width=0, height=0;
  const screenPoint=V(0,0,0);
  const toggle=controls.querySelector('button');
  function label() {
    toggle.textContent=paused?'▶  Play':'Ⅱ  Pause';
    toggle.setAttribute('aria-label',paused?'Play mountain animation':'Pause mountain animation');
  }
  function draw(now){
    frame=0;
    if(!visible || document.hidden || lost)return;
    // A frame timestamp can precede setup when the first render is expensive.
    const dt=clamp((now-last)/1000,0,.065);
    last=now;
    if(!paused)time+=dt;
    const active=stops.findIndex(b=>b.getAttribute('aria-pressed')==='true');
    const focus=markers[active];
    const smooth=paused?1:1-Math.exp(-dt*5);
    if(!paused)pan+=(target+sin(time*.48)*.063-pan)*smooth;
    const level=focus?1.125:1;
    zoom+=(level-zoom)*smooth;
    cx+=((focus?500+(focus.x-500)*.28:500)-cx)*smooth;
    cy+=((focus?370+(focus.y-370)*.34:370)-cy)*smooth;
    camera.position.set(cx+2050*sin(pan),cy+sin(time*.72)*46,2050*cos(pan));
    camera.lookAt(cx,cy,0);
    camera.zoom=zoom;
    camera.updateProjectionMatrix();
    camera.updateMatrixWorld();
    for(let i=0;i<flag.count;i++){
      const d=(26-rest[3*i])/52, wave=sin(9*d-time*4);
      flag.setY(i,rest[3*i+1]+d*(wave*4-2));
      flag.setZ(i,d*wave*7);
    }
    flag.needsUpdate=true;
    trail.getPointAt((time/12+.21)%1,light.position);
    halo.position.copy(light.position);
    halo.scale.setScalar(.86+.21*sin(time*5));
    renderer.render(scene,camera);
    markers.forEach((m,i)=>{
      const p=screenPoint.copy(m).project(camera);
      stops[i].style.transform='translate3d('+((p.x+1)*width/2)+'px,'+((1-p.y)*height/2)+'px,0) translate(-50%,-50%)';
    });
    if(!paused)request();
  }
  function request(){
    if(!frame && visible && !document.hidden && !lost)frame=requestAnimationFrame(draw);
  }
  const size=()=>{
    width=root.clientWidth;
    height=root.clientHeight;
    renderer.setPixelRatio(min(devicePixelRatio,1.6));
    renderer.setSize(width,height,false);
    request();
  };
  root.addEventListener('pointermove',e=>{
    if(e.pointerType==='touch'||e.target.closest('button'))return;
    const rect=root.getBoundingClientRect();
    target=clamp(((e.clientX-rect.left)/rect.width-.55)*.32,-.14,.14);
  });
  root.addEventListener('pointerleave',()=>target=0);
  toggle.onclick=()=>{paused=!paused;label();request()};
  motion.addEventListener('change',e=>{paused=e.matches;label();request()});
  new MutationObserver(request).observe(root,{subtree:true,attributes:true,attributeFilter:['aria-pressed']});
  new ResizeObserver(size).observe(root);
  new IntersectionObserver(([entry])=>{visible=entry.isIntersecting;request()}).observe(canvas);
  document.addEventListener('visibilitychange',request);
  canvas.addEventListener('webglcontextlost',()=>{
    lost=true;
    root.classList.remove('relief');
    stops.forEach(el=>{el.style.transform=''});
  });
  canvas.addEventListener('webglcontextrestored',()=>{lost=false;root.classList.add('relief');size()});
  label();
  size();
  root.classList.add('relief');
})();
