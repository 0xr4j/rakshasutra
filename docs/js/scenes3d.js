// Rakshasutra 3D scenes: the route as a mountain, the wristband taken apart, and a pole's radio dome.
// Loaded as an ES module by docs/index.html and docs/explorer.html. Three.js comes from a CDN through an import map;
// if it cannot load, each scene's container keeps its static fallback text. Every scene renders only while on screen,
// and holds still for people who ask for reduced motion.
import * as THREE from "three";
import { OrbitControls } from "three/addons/controls/OrbitControls.js";
import { RoundedBoxGeometry } from "three/addons/geometries/RoundedBoxGeometry.js";

const STILL = matchMedia("(prefers-reduced-motion: reduce)").matches;
const COARSE = matchMedia("(pointer: coarse)").matches;
const C = { plum: 0x121a23, maroon: 0x22303d, sindoor: 0xb5121b, saffron: 0xd99a1e, marigold: 0xe3ac3b,
  cream: 0xf4f5f1, mint: 0x7fc8a9, ink: 0x0f161e };

function glowTexture(inner = "rgba(255,226,170,1)", outer = "rgba(255,138,31,0)") {
  const c = document.createElement("canvas"); c.width = c.height = 64;
  const g = c.getContext("2d"), r = g.createRadialGradient(32, 32, 0, 32, 32, 32);
  r.addColorStop(0, inner); r.addColorStop(0.35, inner.replace(/[\d.]+\)$/, "0.55)")); r.addColorStop(1, outer);
  g.fillStyle = r; g.fillRect(0, 0, 64, 64);
  const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; return t;
}

// one renderer per scene, sized to its container, drawing only while visible
function stage(el, { fov = 40, alpha = true } = {}) {
  const renderer = new THREE.WebGLRenderer({ antialias: true, alpha, powerPreference: "high-performance" });
  renderer.setPixelRatio(Math.min(devicePixelRatio || 1, 1.75));
  renderer.outputColorSpace = THREE.SRGBColorSpace;
  renderer.toneMapping = THREE.ACESFilmicToneMapping;
  el.appendChild(renderer.domElement);
  el.classList.add("live");
  const scene = new THREE.Scene(), camera = new THREE.PerspectiveCamera(fov, 1, 0.05, 2000);
  const size = () => { const w = el.clientWidth, h = el.clientHeight; renderer.setSize(w, h, false);
    camera.aspect = w / Math.max(1, h); camera.updateProjectionMatrix(); };
  new ResizeObserver(size).observe(el); size();
  let visible = false, frame = null, last = performance.now();
  const kick = () => { if (!frame) frame = requestAnimationFrame(loop); };
  new IntersectionObserver(es => { visible = es[0].isIntersecting; if (visible) kick(); },
    { rootMargin: "100px" }).observe(el);
  const ticks = [];
  function loop(now) {
    frame = null;
    const dt = Math.max(0, Math.min(0.05, (now - last) / 1000)); last = Math.max(last, now);   // rAF time can precede the start
    ticks.forEach(f => f(dt, now / 1000));
    renderer.render(scene, camera);
    if (visible && !STILL && !document.hidden) kick();
  }
  document.addEventListener("visibilitychange", () => { if (!document.hidden && visible) kick(); });
  return { renderer, scene, camera, ticks, kick };
}

// HTML labels that follow points in the scene
function labels(el, camera, items) {
  const box = document.createElement("div"); box.className = "s3-labels"; el.appendChild(box);
  const nodes = items.map(it => { const d = document.createElement("div"); d.className = "s3-label " + (it.cls || "");
    d.innerHTML = it.html; box.appendChild(d); return { ...it, d }; });
  const v = new THREE.Vector3();
  return () => {
    const w = el.clientWidth, h = el.clientHeight;
    nodes.forEach(n => { v.copy(n.pos).project(camera);
      const off = v.z > 1 || v.x < -1.1 || v.x > 1.1 || v.y < -1.1 || v.y > 1.1;
      n.d.style.opacity = off ? 0 : 1;
      const shift = n.side === "r" ? "translate(16px, -50%)" : n.side === "l" ? "translate(calc(-100% - 16px), -50%)" : "translate(-50%, -130%)";
      n.d.style.transform = `translate(${(v.x * 0.5 + 0.5) * w}px, ${(-v.y * 0.5 + 0.5) * h}px) ${shift}`; });
  };
}

/* ======================================================================= the route as a mountain */
// Plan layout of each segment (km, schematic) and the order the segments are drawn in. Heights are the data's.
const PLAN = {
  "old-track": [[0, 0], [0.9, -1.2], [0.3, -2.4], [1.3, -3.3], [0.9, -4.4], [2.0, -5.1], [2.6, -5.5]],
  "tarakote": [[0, 0], [1.5, -0.6], [3.0, -1.7], [3.6, -3.2], [3.2, -4.6], [2.6, -5.5]],
  "adhkuwari": [[2.6, -5.5], [2.75, -5.75], [2.9, -6.0]],
  "himkoti": [[2.9, -6.0], [3.9, -6.4], [4.5, -7.2], [4.4, -8.1]],
  "sanjichhat": [[2.9, -6.0], [2.6, -6.9], [3.3, -7.7], [4.4, -8.1]],
  "bhawan": [[4.4, -8.1], [4.7, -8.35], [4.9, -8.6]],
  "bhairon": [[4.9, -8.6], [5.5, -8.9], [5.3, -9.4], [5.9, -9.8]],
};
const VERT = 0.0024;          // km of height per metre, i.e. heights exaggerated about 2.4 times
const H0 = 762;

function mountain(el) {
  const R = window.RS_ROUTE; if (!R) return;
  const backdrop = el.dataset.mode === "backdrop";
  const { scene, camera, ticks, renderer, kick } = stage(el, { fov: backdrop ? 34 : 38 });
  scene.fog = new THREE.FogExp2(0x16202b, backdrop ? 0.07 : 0.05);

  // every pole at its plan position (along its segment's curve) and its height from the data
  const curves = {}, segs = {};
  for (const [name, pts] of Object.entries(PLAN))
    curves[name] = new THREE.CatmullRomCurve3(pts.map(([x, z]) => new THREE.Vector3(x, 0, z)), false, "centripetal");
  R.poles.forEach(p => { (segs[p.seg] = segs[p.seg] || []).push(p); });
  const pos = [];
  for (const [name, list] of Object.entries(segs)) {
    const len = R.length[name];
    list.forEach(p => { const q = curves[name].getPointAt(Math.min(1, p.along / len));
      p.v = new THREE.Vector3(q.x, (p.alt - H0) * VERT, q.z); pos.push(p); });
  }
  const route = {};                                  // per segment, a 3D curve through its poles, ends joined
  for (const [name, list] of Object.entries(segs)) {
    const pts = list.map(p => p.v.clone());
    const a = curves[name].getPointAt(0), b = curves[name].getPointAt(1);
    const first = list[0], lastp = list[list.length - 1];
    pts.unshift(new THREE.Vector3(a.x, first.v.y, a.z)); pts.push(new THREE.Vector3(b.x, lastp.v.y, b.z));
    route[name] = new THREE.CatmullRomCurve3(pts);
  }

  // terrain: the route's own heights spread out, rising into ridges away from the path, and three peaks
  const X0 = -2.2, X1 = 8.2, Z0 = -11.6, Z1 = 2.2, NX = backdrop ? 110 : 170, NZ = backdrop ? 140 : 220;
  const geo = new THREE.PlaneGeometry(X1 - X0, Z1 - Z0, NX, NZ); geo.rotateX(-Math.PI / 2);
  geo.translate((X0 + X1) / 2, 0, (Z0 + Z1) / 2);
  const P = geo.attributes.position, col = new Float32Array(P.count * 3), tmp = new THREE.Color();
  const peaks = [[6.3, -10.2, 1.55], [5.5, -10.8, 1.75], [7.1, -10.9, 1.6], [-1.2, -6.5, 1.0], [7.6, -3.5, 0.9]];
  const noise = (x, z) => Math.sin(x * 2.1 + Math.sin(z * 1.3)) * Math.cos(z * 1.7 - x * 0.6) * 0.5 +
    Math.sin(x * 5.3 - z * 4.1) * 0.18 + Math.cos(x * 9.7 + z * 8.3) * 0.06;
  for (let i = 0; i < P.count; i++) {
    const x = P.getX(i), z = P.getZ(i);
    let dmin = 1e9, wsum = 0, hsum = 0;
    for (const p of pos) { const dx = p.v.x - x, dz = p.v.z - z, d2 = dx * dx + dz * dz;
      if (d2 < dmin) dmin = d2; const w = 1 / (d2 * d2 + 1e-4); wsum += w; hsum += w * p.v.y; }
    const d = Math.sqrt(dmin);
    let h = hsum / wsum - 0.025 + (1 - Math.exp(-d / 0.8)) * (0.55 + 0.35 * noise(x, z)) * 1.1;
    for (const [px, pz, ph] of peaks) h += ph * Math.exp(-((x - px) ** 2 + (z - pz) ** 2) / 1.1);
    h += Math.max(0, z - 0.6) * 0.15 + d * 0.02 * noise(z, x);
    P.setY(i, h);
    const t = Math.min(1, Math.max(0, h / 3.2));
    tmp.setRGB(0.07 + 0.20 * t, 0.10 + 0.22 * t, 0.13 + 0.24 * t);
    if (h > 2.4) tmp.lerp(new THREE.Color(0xe9d6cb), Math.min(1, (h - 2.4) * 1.4));
    col.set([tmp.r, tmp.g, tmp.b], i * 3);
  }
  geo.setAttribute("color", new THREE.BufferAttribute(col, 3)); geo.computeVertexNormals();
  const land = new THREE.Mesh(geo, new THREE.MeshStandardMaterial({ vertexColors: true, flatShading: true,
    roughness: 0.95, metalness: 0 }));
  scene.add(land);
  if (!backdrop) {
    const wire = new THREE.Mesh(geo, new THREE.MeshBasicMaterial({ color: C.saffron, wireframe: true, transparent: true,
      opacity: 0.035 }));
    scene.add(wire);
  }

  // light: moonlight, a warm glow at the Bhawan, the sky
  scene.add(new THREE.HemisphereLight(0x8fa3b8, 0x121a23, 0.9));
  const moon = new THREE.DirectionalLight(0xc9b8ff, 1.3); moon.position.set(-6, 9, 4); scene.add(moon);
  const bh = segs["bhawan"][Math.floor(segs["bhawan"].length / 2)].v;
  const temple = new THREE.PointLight(0xffb040, 9, 5, 1.6); temple.position.copy(bh).add(new THREE.Vector3(0, 0.25, 0));
  scene.add(temple);

  // the thread: each segment as a glowing tube
  const threadMat = new THREE.MeshBasicMaterial({ color: 0xe0423a });
  const haloMat = new THREE.MeshBasicMaterial({ color: C.sindoor, transparent: true, opacity: 0.25,
    blending: THREE.AdditiveBlending, depthWrite: false });
  for (const c of Object.values(route)) {
    scene.add(new THREE.Mesh(new THREE.TubeGeometry(c, 160, 0.018, 6), threadMat));
    scene.add(new THREE.Mesh(new THREE.TubeGeometry(c, 160, 0.055, 6), haloMat));
  }

  // poles: points that twinkle, gold on fibre; a lit pole flares when a band passes
  const glow = glowTexture();
  const pg = new THREE.BufferGeometry(), pp = new Float32Array(pos.length * 3), pc = new Float32Array(pos.length * 3);
  pos.forEach((p, i) => { pp.set([p.v.x, p.v.y + 0.03, p.v.z], i * 3);
    const c = new THREE.Color(p.fibre ? C.marigold : 0xffd9b0); pc.set([c.r, c.g, c.b], i * 3); });
  pg.setAttribute("position", new THREE.BufferAttribute(pp, 3)); pg.setAttribute("color", new THREE.BufferAttribute(pc, 3));
  const poleMat = new THREE.PointsMaterial({ size: backdrop ? 0.09 : 0.11, map: glow, vertexColors: true, transparent: true,
    depthWrite: false, blending: THREE.AdditiveBlending });
  scene.add(new THREE.Points(pg, poleMat));

  // bands walking the route: particles following the segment curves along real branch choices
  const ORDER = [["old-track", "tarakote"], ["adhkuwari"], ["himkoti", "sanjichhat"], ["bhawan"], ["bhairon"]];
  const N = STILL ? 0 : (backdrop ? 140 : (COARSE ? 180 : 320));
  const walkers = [], wg = new THREE.BufferGeometry(), wp = new Float32Array(Math.max(1, N) * 3);
  for (let i = 0; i < N; i++) walkers.push({ leg: Math.floor(Math.random() * 5), u: Math.random(),
    pick: ORDER.map(o => o[Math.floor(Math.random() * o.length)]), v: 0.02 + Math.random() * 0.03 });
  wg.setAttribute("position", new THREE.BufferAttribute(wp, 3));
  scene.add(new THREE.Points(wg, new THREE.PointsMaterial({ size: 0.055, map: glowTexture("rgba(255,243,220,1)"),
    transparent: true, depthWrite: false, blending: THREE.AdditiveBlending })));

  // SOS pulses: a red ring rising off a random pole now and then
  const rings = [];
  const ringGeo = new THREE.RingGeometry(0.06, 0.075, 48); ringGeo.rotateX(-Math.PI / 2);
  function pulse() {
    const p = pos[Math.floor(Math.random() * pos.length)];
    const m = new THREE.Mesh(ringGeo, new THREE.MeshBasicMaterial({ color: 0xff4d5e, transparent: true, opacity: 1,
      side: THREE.DoubleSide, depthWrite: false, blending: THREE.AdditiveBlending }));
    m.position.copy(p.v).add(new THREE.Vector3(0, 0.04, 0)); scene.add(m); rings.push({ m, t: 0 });
  }

  // stars
  const sg = new THREE.BufferGeometry(), sp = new Float32Array(900 * 3);
  for (let i = 0; i < 900; i++) { const th = Math.random() * Math.PI * 2, ph = Math.random() * 0.45 * Math.PI, r = 40;
    sp.set([3 + r * Math.cos(th) * Math.cos(ph), 2 + r * Math.sin(ph), -5 + r * Math.sin(th) * Math.cos(ph)], i * 3); }
  sg.setAttribute("position", new THREE.BufferAttribute(sp, 3));
  scene.add(new THREE.Points(sg, new THREE.PointsMaterial({ size: 0.12, color: 0xfff3dc, transparent: true, opacity: 0.8,
    fog: false })));
  const bhawanGlow = new THREE.Sprite(new THREE.SpriteMaterial({ map: glow, color: 0xffc060, transparent: true,
    blending: THREE.AdditiveBlending, depthWrite: false }));
  bhawanGlow.position.copy(temple.position); bhawanGlow.scale.setScalar(0.9); scene.add(bhawanGlow);

  // camera and controls
  const target = new THREE.Vector3(3.0, 0.9, -5.4);
  camera.position.set(backdrop ? -6.5 : -5.5, backdrop ? 4.2 : 5.2, backdrop ? 5.5 : 4.8);
  camera.lookAt(target);
  let controls = null;
  if (!backdrop) {
    controls = new OrbitControls(camera, renderer.domElement);
    controls.target.copy(target); controls.enableDamping = true; controls.dampingFactor = 0.06;
    controls.minDistance = 3; controls.maxDistance = 18; controls.maxPolarAngle = 1.35; controls.enablePan = false;
    controls.enableZoom = false; controls.autoRotate = !STILL; controls.autoRotateSpeed = 0.45;
    if (COARSE) controls.enabled = false;                      // let the page scroll; a button turns it on
    controls.addEventListener("change", kick);
    const tog = el.parentElement.querySelector("[data-s3-rotate]");
    if (tog) tog.addEventListener("click", () => { controls.enabled = !controls.enabled;
      tog.setAttribute("aria-pressed", controls.enabled); tog.textContent = controls.enabled ? "Done" : "Rotate the mountain"; });
    el.parentElement.querySelectorAll("[data-s3-zoom]").forEach(b => b.addEventListener("click", () => {
      const k = b.dataset.s3Zoom === "in" ? 0.8 : 1.25, off = camera.position.clone().sub(controls.target);
      const len = Math.min(controls.maxDistance, Math.max(controls.minDistance, off.length() * k));
      camera.position.copy(controls.target).add(off.setLength(len)); controls.update(); kick(); }));
  }
  const L = backdrop ? null : labels(el, camera, [
    { pos: segs["old-track"][0].v.clone().add(new THREE.Vector3(0, 0.12, 0)), html: "Banganga <b>762 m</b>" },
    { pos: segs["adhkuwari"][10].v.clone().add(new THREE.Vector3(0, 0.15, 0)), html: "Adhkuwari" },
    { pos: segs["himkoti"][16].v.clone().add(new THREE.Vector3(0, 0.12, 0)), html: "Himkoti", cls: "dim" },
    { pos: segs["sanjichhat"][14].v.clone().add(new THREE.Vector3(0, 0.12, 0)), html: "Sanjichhat", cls: "dim" },
    { pos: bh.clone().add(new THREE.Vector3(0, 0.3, 0)), html: "Bhawan", cls: "hot" },
    { pos: segs["bhairon"][13].v.clone().add(new THREE.Vector3(0, 0.15, 0)), html: "Bhairon Ghati <b>2,017 m</b>" },
  ]);

  let nextPulse = 1.5;
  ticks.push((dt, t) => {
    walkers.forEach((w, i) => {
      const name = w.pick[w.leg], c = route[name], len = R.length[name] / 1000;
      w.u += (w.v * dt) / len;
      if (w.u >= 1) { w.u = 0; w.leg += 1; if (w.leg >= ORDER.length) { w.leg = 0; w.pick = ORDER.map(o => o[Math.floor(Math.random() * o.length)]); } }
      const q = route[w.pick[w.leg]].getPointAt(Math.max(0, Math.min(1, w.u)));
      wp[i * 3] = q.x; wp[i * 3 + 1] = q.y + 0.035; wp[i * 3 + 2] = q.z;
    });
    wg.attributes.position.needsUpdate = true;
    poleMat.size = (backdrop ? 0.09 : 0.11) * (1 + 0.12 * Math.sin(t * 2.3));
    temple.intensity = 8 + 2.5 * Math.sin(t * 1.7) + Math.random() * 0.6;
    if (!backdrop && (nextPulse -= dt) <= 0) { pulse(); nextPulse = 2.2 + Math.random() * 2.5; }
    for (let k = rings.length - 1; k >= 0; k--) { const r = rings[k]; r.t += dt;
      r.m.scale.setScalar(1 + r.t * 4); r.m.position.y += dt * 0.08; r.m.material.opacity = Math.max(0, 1 - r.t / 1.6);
      if (r.t > 1.6) { scene.remove(r.m); r.m.material.dispose(); rings.splice(k, 1); } }
    if (backdrop) { const a = t * 0.04; camera.position.set(3 + Math.cos(a) * 9.5, 4.4, -5.4 + Math.sin(a) * 9.5); camera.lookAt(target); }
    if (controls) controls.update();
    if (L) L();
  });
  kick();
}

/* ======================================================================= the wristband, taken apart */
function band(el) {
  const { scene, camera, ticks, renderer, kick } = stage(el, { fov: 32 });
  scene.add(new THREE.HemisphereLight(0xffe6c8, 0x2a0f1a, 1.2));
  const key = new THREE.DirectionalLight(0xffffff, 2.2); key.position.set(3, 5, 4); scene.add(key);
  const rim = new THREE.DirectionalLight(0xff8a1f, 1.6); rim.position.set(-4, 1, -3); scene.add(rim);
  const root = new THREE.Group(); scene.add(root);

  // the strap: a soft red loop, wrapped by a two-colour thread like a raksha sutra
  const strap = new THREE.Mesh(new THREE.TorusGeometry(1.25, 0.16, 24, 120),
    new THREE.MeshStandardMaterial({ color: 0xb01e32, roughness: 0.55 }));
  strap.scale.set(1, 0.82, 1); strap.rotation.x = Math.PI / 2; root.add(strap);
  for (const [colr, phase] of [[C.marigold, 0], [0xfff3dc, Math.PI]]) {
    const pts = [];
    for (let i = 0; i <= 900; i++) { const a = (i / 900) * Math.PI * 2, s = a * 36 + phase;
      const r = 1.25 + Math.cos(s) * 0.17; pts.push(new THREE.Vector3(Math.cos(a) * r, Math.sin(s) * 0.17, Math.sin(a) * r * 0.82)); }
    root.add(new THREE.Mesh(new THREE.TubeGeometry(new THREE.CatmullRomCurve3(pts, true), 900, 0.022, 6, true),
      new THREE.MeshStandardMaterial({ color: colr, roughness: 0.4, emissive: colr, emissiveIntensity: 0.15 })));
  }

  // the pod and its layers, which drift apart and back
  const pod = new THREE.Group(); pod.position.set(0, 0.05, 1.02); root.add(pod);
  const layer = (mesh, home, out) => { mesh.position.copy(home); pod.add(mesh); return { mesh, home, out }; };
  const shellMat = new THREE.MeshPhysicalMaterial({ color: 0x2a0f1a, roughness: 0.25, transmission: 0.25, thickness: 0.2,
    transparent: true, opacity: 0.92, clearcoat: 1 });
  const L = [
    layer(new THREE.Mesh(new RoundedBoxGeometry(0.95, 0.16, 0.7, 4, 0.07), shellMat), new THREE.Vector3(0, 0.17, 0), new THREE.Vector3(0, 1.25, 0)),
    layer(new THREE.Mesh(new RoundedBoxGeometry(0.82, 0.04, 0.58, 2, 0.02),
      new THREE.MeshStandardMaterial({ color: 0x0b4d45, roughness: 0.6 })), new THREE.Vector3(0, 0.07, 0), new THREE.Vector3(0, 0.62, 0)),
    layer(new THREE.Mesh(new THREE.CylinderGeometry(0.24, 0.24, 0.05, 48),
      new THREE.MeshStandardMaterial({ color: 0xd9d9e0, metalness: 0.9, roughness: 0.25 })), new THREE.Vector3(0, 0.0, 0), new THREE.Vector3(0, 0.05, 0)),
    layer(new THREE.Mesh(new RoundedBoxGeometry(0.95, 0.1, 0.7, 4, 0.05), shellMat), new THREE.Vector3(0, -0.06, 0), new THREE.Vector3(0, -0.55, 0)),
  ];
  const pcb = L[1].mesh;
  const chip = new THREE.Mesh(new THREE.BoxGeometry(0.16, 0.035, 0.16), new THREE.MeshStandardMaterial({ color: 0x111111, roughness: 0.4 }));
  chip.position.set(-0.15, 0.035, 0.02); pcb.add(chip);
  const acc = new THREE.Mesh(new THREE.BoxGeometry(0.08, 0.03, 0.08), new THREE.MeshStandardMaterial({ color: 0x222222 }));
  acc.position.set(0.12, 0.03, 0.12); pcb.add(acc);
  const antPts = [[0.25, -0.2], [0.36, -0.2], [0.36, -0.1], [0.27, -0.1], [0.27, 0.0], [0.36, 0.0], [0.36, 0.1], [0.27, 0.1], [0.27, 0.2], [0.36, 0.2]]
    .map(([x, z]) => new THREE.Vector3(x, 0.025, z));
  pcb.add(new THREE.Mesh(new THREE.TubeGeometry(new THREE.CatmullRomCurve3(antPts, false, "catmullrom", 0), 80, 0.008, 4),
    new THREE.MeshStandardMaterial({ color: 0xffc860, metalness: 1, roughness: 0.2, emissive: 0x553300 })));
  const btn = new THREE.Mesh(new THREE.CylinderGeometry(0.07, 0.07, 0.05, 32),
    new THREE.MeshStandardMaterial({ color: C.sindoor, emissive: C.sindoor, emissiveIntensity: 0.6 }));
  btn.rotation.z = Math.PI / 2; btn.position.set(0.5, 0.0, 0); L[0].mesh.add(btn);

  // what it says: rings of radio leaving the antenna every 0.8 s
  const waves = [];
  const wmat = () => new THREE.MeshBasicMaterial({ color: C.marigold, transparent: true, opacity: 0.6, side: THREE.DoubleSide,
    blending: THREE.AdditiveBlending, depthWrite: false });
  const wgeo = new THREE.TorusGeometry(0.3, 0.006, 6, 96); wgeo.rotateX(Math.PI / 2);

  const tagsPos = [0, 1, 2, 3].map(() => new THREE.Vector3());
  const tags = labels(el, camera, [
    { pos: tagsPos[0], html: "Sealed shell · <b>no battery door</b>", side: "r" },
    { pos: tagsPos[1], html: "BLE radio + <b>fall sensor</b>", side: "l" },
    { pos: tagsPos[2], html: "CR2450 coin cell", side: "r" },
    { pos: tagsPos[3], html: "SOS button", cls: "hot", side: "l" },
  ]);
  const anchors = [L[0].mesh, chip, L[2].mesh, btn];

  camera.position.set(2.9, 2.0, 4.4); camera.lookAt(0, 0.45, 0.9);
  const controls = new OrbitControls(camera, renderer.domElement);
  controls.target.set(0, 0.45, 0.9); controls.enableZoom = false; controls.enablePan = false; controls.enableDamping = true;
  controls.autoRotate = !STILL; controls.autoRotateSpeed = 1.1; if (COARSE) controls.enabled = false;
  controls.addEventListener("change", kick);

  let nextWave = 0, tt = 0;
  const wp = new THREE.Vector3(), lbl = el.querySelectorAll(".s3-label");
  ticks.push((dt, t) => {
    tt += dt;
    const k = STILL ? 1 : (Math.sin(tt * 0.6) * 0.5 + 0.5) ** 1.5;      // how far apart the layers are
    L.forEach(l => l.mesh.position.lerpVectors(l.home, l.home.clone().add(l.out), k));
    btn.material.emissiveIntensity = 0.4 + 0.6 * (Math.sin(t * 4) * 0.5 + 0.5);
    if (!STILL && (nextWave -= dt) <= 0) { nextWave = 0.8;
      const m = new THREE.Mesh(wgeo, wmat()); pcb.getWorldPosition(m.position); scene.add(m); waves.push({ m, t: 0 }); }
    for (let i = waves.length - 1; i >= 0; i--) { const w = waves[i]; w.t += dt;
      w.m.scale.setScalar(1 + w.t * 6); w.m.material.opacity = Math.max(0, 0.9 * (1 - w.t / 1.6));
      if (w.t > 1.6) { scene.remove(w.m); w.m.material.dispose(); waves.splice(i, 1); } }
    controls.update();
    anchors.forEach((a, i) => a.getWorldPosition(tagsPos[i]));
    tags();
    lbl.forEach(d => { if (k < 0.35) d.style.opacity = 0; });
  });
  kick();
}

/* ======================================================================= a pole's radio dome (explorer) */
function coverage(el) {
  const { scene, camera, ticks, renderer, kick } = stage(el, { fov: 36 });
  scene.fog = new THREE.Fog(0x121a23, 70, 150);
  scene.add(new THREE.HemisphereLight(0xb89cff, 0x1a0812, 1.0));
  const sun = new THREE.DirectionalLight(0xffe0c0, 1.4); sun.position.set(5, 12, 8); scene.add(sun);
  const S = 0.1;                                          // scene units per metre
  // the track and a long steel shelter over it
  const ground = new THREE.Mesh(new THREE.PlaneGeometry(80, 30), new THREE.MeshStandardMaterial({ color: 0x1a2430, roughness: 1 }));
  ground.rotation.x = -Math.PI / 2; scene.add(ground);
  const path = new THREE.Mesh(new THREE.PlaneGeometry(64, 1.6), new THREE.MeshStandardMaterial({ color: 0x2c3a47, roughness: 0.9 }));
  path.rotation.x = -Math.PI / 2; path.position.y = 0.01; scene.add(path);
  const roofGeo = new THREE.PlaneGeometry(64, 2.6, 640, 1); roofGeo.rotateX(-Math.PI / 2);
  const rp = roofGeo.attributes.position; for (let i = 0; i < rp.count; i++) rp.setY(i, 0.04 * Math.sin(rp.getX(i) * 18));
  roofGeo.computeVertexNormals();
  const roof = new THREE.Mesh(roofGeo, new THREE.MeshStandardMaterial({ color: 0xc8c4cc, metalness: 0.85, roughness: 0.35,
    transparent: true, opacity: 0.55, side: THREE.DoubleSide }));
  roof.position.y = 0.45; scene.add(roof);
  // poles every 108 m; the listening one in the middle
  const poleMat = new THREE.MeshStandardMaterial({ color: 0xc9a89a, roughness: 0.6 });
  const poles = [];
  for (const k of [-2, -1, 0, 1, 2]) {
    const g = new THREE.Group(); g.position.set(k * 108 * S, 0, 0.9);
    const post = new THREE.Mesh(new THREE.CylinderGeometry(0.03, 0.03, 0.44, 12), poleMat); post.position.y = 0.22; g.add(post);
    const boxm = new THREE.MeshStandardMaterial({ color: k === 0 ? C.marigold : 0x3a2030, emissive: k === 0 ? C.saffron : 0x000000,
      emissiveIntensity: k === 0 ? 0.8 : 0 });
    const box = new THREE.Mesh(new THREE.BoxGeometry(0.16, 0.12, 0.1), boxm); box.position.y = 0.36; g.add(box);
    scene.add(g); poles.push({ k, box, m: boxm });
  }
  // the dome: everywhere a wristband reaches this pole with 98% delivery
  const domeMat = new THREE.MeshStandardMaterial({ color: C.saffron, transparent: true, opacity: 0.18, emissive: C.saffron,
    emissiveIntensity: 0.35, side: THREE.DoubleSide, depthWrite: false });
  const dome = new THREE.Mesh(new THREE.SphereGeometry(1, 64, 32, 0, Math.PI * 2, 0, Math.PI / 2), domeMat);
  dome.position.set(0, 0, 0.9); scene.add(dome);
  const edge = new THREE.Mesh(new THREE.RingGeometry(0.985, 1, 128), new THREE.MeshBasicMaterial({ color: C.marigold, side: THREE.DoubleSide }));
  edge.rotation.x = -Math.PI / 2; edge.position.set(0, 0.02, 0.9); scene.add(edge);
  const wire = new THREE.Mesh(dome.geometry, new THREE.MeshBasicMaterial({ color: C.marigold, wireframe: true, transparent: true, opacity: 0.12 }));
  wire.position.copy(dome.position); scene.add(wire);

  camera.position.set(-30, 21, 36); camera.lookAt(0, 0, 0);
  const controls = new OrbitControls(camera, renderer.domElement);
  controls.enableZoom = false; controls.enablePan = false; controls.enableDamping = true; controls.maxPolarAngle = 1.45;
  if (COARSE) controls.enabled = false;
  controls.addEventListener("change", kick);
  let want = 174, now = 1, above = false;
  const read = el.parentElement.querySelector("[data-s3-read]");
  addEventListener("rs:range", e => { want = e.detail.d; above = e.detail.roof > 0; kick(); });
  ticks.push((dt, t) => {
    now += (Math.min(want, 320) * S - now) * Math.min(1, dt * 5);
    dome.scale.setScalar(Math.max(0.05, now)); wire.scale.copy(dome.scale); edge.scale.setScalar(Math.max(0.05, now));
    domeMat.color.set(above ? 0xff4d5e : C.saffron); domeMat.emissive.set(above ? 0xd7263d : C.saffron);
    domeMat.opacity = 0.14 + 0.05 * Math.sin(t * 2);
    poles.forEach(p => { if (p.k === 0) return; const inside = Math.abs(p.k) * 108 <= want;
      p.m.emissive.set(inside ? C.mint : 0x000000); p.m.emissiveIntensity = inside ? 0.9 : 0; p.m.color.set(inside ? C.mint : 0x3a2030); });
    const n = [1, 2].filter(k => k * 108 <= want).length;
    if (read) read.textContent = `${Math.round(want)} m · ` + (n ? `reaches ${n === 1 ? "the next pole" : "two poles"} on each side` : "reaches no other pole");
    controls.update();
  });
  kick();
}

const SCENES = { mountain, band, coverage };
document.querySelectorAll("[data-scene]").forEach(el => {
  try { SCENES[el.dataset.scene](el); } catch (err) { console.warn("3D scene", el.dataset.scene, err); }
});
