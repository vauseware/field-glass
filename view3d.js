// Immersive mode in 3D (docs/adr/0028-immersive-mode-in-3d.md). app.js imports this, and three.js with it, only when
// immersive mode first wants it.
//
// The skins stay as they are. app.js draws the same frame it always draws, in four parts, onto four square canvases
// that look straight down at the ground the 3D camera can see: the ground, the units, what floats over them (smoke,
// muzzle flashes), and what flies (aircraft, canopies). This file drapes the ground over a mesh of the battle's
// elevation, stands the units up from it as solid blocks (the unit drawing repeated at rising heights, the lower copies
// darkened as the blocks' sides), lets them cast a shadow, and floats the third canvas above them. The fourth lies on a
// level sheet, clear of the highest ground the aircraft cross: an aircraft keeps its shape, and its shadow, drawn on
// the ground canvas, follows the relief (docs/adr/0031-what-flies-keeps-its-shape.md).
// Outside the square the skin's baked layer
// shows, without units. app.js draws the names itself, upright, at the points `project` gives it.
//
// A battle with a band.json has a band of real ground round its map (docs/adr/0037-a-band-of-real-ground-round-the-map.md):
// a ring of mesh that meets the map's rim vertex for vertex, wearing the skin's plain relief of the band
// (themes/paint.js bandLayer) and fading to the skin's paper at its outer edge. It takes the place of the wall, and the
// view keeps to the band inside its fade, not to the map.
//
// The 2D camera still decides everything: Follow, the opening shot and a drag move `cam`, and the 3D camera looks at the
// same point from the same distance, tilted south of overhead by `amount` (0 overhead, 1 the full tilt). Where that
// view would look past the map's edge, it first lowers its tilt, down to a floor, and eases there (sim.js tiltAim and
// easeTilt, docs/adr/0036-tilt-lowers-before-it-slides.md). Where it still would, the 3D camera stands at the nearest
// place that keeps the map over the whole window (sim.js tiltFit, docs/adr/0030-tilted-view-keeps-to-the-map.md).
//
// Quality steps down, never up, when frames run slower than 30 a second for a while: first fewer block sides and a
// plainer pixel ratio, then canvases of half the side.
import * as THREE from './vendor/three/three.module.min.js';
import { terrainGrid, inZone, tiltShow, tiltAim, easeTilt, bandGround, BAND_FADE } from './sim.js';
import { bandLayer } from './themes/paint.js';

THREE.ColorManagement.enabled = false; // the canvases hold display colours; pass them through untouched

const FOV = 30; // degrees
const LEVELS = [{ size: 2048, sides: 6, ratio: 1.5 }, { size: 2048, sides: 3, ratio: 1 }, { size: 1024, sides: 3, ratio: 1 }]; // quality: the canvases' side in px, the copies that make a block's sides, the most device pixels a CSS px
const BLOCK = 9, FLOAT = 1.7, AIR = 4; // a unit's height in screen px at the middle of the view; how high the third canvas floats, and how far the fourth clears the ground, in unit heights

const VERT = `
uniform float lift;
varying vec2 vW; varying float vDist; varying float vLit;
void main() {
  vW = vec2(position.x, -position.z);
  vec4 mv = modelViewMatrix * vec4(position.x, position.y + lift, position.z, 1.0);
  vDist = -mv.z;
  vLit = 1.0 + 0.6 * (dot(normalize(normal), normalize(vec3(-1.0, 1.2, -1.0))) - 0.64); // lit from the north-west, as the skins' hillshade is
  gl_Position = projectionMatrix * mv;
}`;
const FRAG = `
uniform sampler2D base, live, units;
uniform vec3 tc; // the canvases' camera: world x, y of the middle, px per metre
uniform float size, extent, fogA, fogB;
uniform vec3 paper;
uniform vec2 sun; // the shadow's offset in canvas uv
uniform int mode; // 0 the ground, 1 a block's side, 2 a block's top or the floating canvas, 3 the band round the map
uniform sampler2D band; uniform vec3 ring; // the band's layer; its side, the width of its fade, and how far the view has tilted
varying vec2 vW; varying float vDist; varying float vLit;
void main() {
  vec2 uv = (vW - tc.xy) * tc.z / size + 0.5;
  vec2 e = min(uv, 1.0 - uv);
  float inside = smoothstep(0.0, 0.02, min(e.x, e.y));
  vec4 c;
  if (mode == 0) {
    c = vec4(mix(texture2D(base, vW / extent + 0.5).rgb, texture2D(live, uv).rgb, inside) * vLit, 1.0);
    c.rgb *= 1.0 - 0.38 * inside * texture2D(units, uv + sun).a;
  } else if (mode == 3) {
    float rim = 0.5 * ring.x - max(abs(vW.x), abs(vW.y));
    c = vec4(mix(paper, texture2D(band, vW / ring.x + 0.5).rgb * vLit, ring.z * smoothstep(0.0, ring.y, rim)), 1.0);
  } else {
    c = texture2D(live, uv);
    c.a *= inside;
    if (mode == 1) { if (c.a < 0.5) discard; c = vec4(c.rgb * 0.5, 1.0); }
    else if (c.a < 0.01) discard;
  }
  c.rgb = mix(c.rgb, paper, smoothstep(fogA, fogB, vDist));
  gl_FragColor = c;
}`;

export function make(el, b, terrain, sheet, skin, { ex = 3, tilt = 50, floor = 30, band = null } = {}) {
  const E = b.extent, { Z, zmin, sample } = terrainGrid(terrain, E);
  const renderer = new THREE.WebGLRenderer({ canvas: el, antialias: true });
  renderer.outputColorSpace = THREE.LinearSRGBColorSpace;
  const paper = new THREE.Color(skin.paper);
  renderer.setClearColor(paper);
  const scene = new THREE.Scene(), camera = new THREE.PerspectiveCamera(FOV, 1, 1, 10);
  camera.up.set(0, 0, -1); // north is up the screen, overhead and tilted alike

  // The ground: a grid of at most 256 cells a side over the whole extent. x east, y up, z south. Water lies flat at the
  // battle's water level, as the skins paint it: the elevation is today's, and a harbour filled since the battle would
  // otherwise stand up out of the sea.
  const nx = Math.min(256, terrain.cols), ny = Math.min(256, terrain.rows), G = new Float32Array((nx + 1) * (ny + 1)), pos = new Float32Array(G.length * 3), idx = [];
  const pools = b.water == null ? [] : (b.features ?? []).filter(f => f.type === 'water' && f.poly && f.from == null && f.until == null).map(f => {
    const xs = f.poly.map(q => q[0]), ys = f.poly.map(q => q[1]);
    return { poly: f.poly, x0: Math.min(...xs), x1: Math.max(...xs), y0: Math.min(...ys), y1: Math.max(...ys) };
  });
  for (let i = 0, p = 0; i <= ny; i++) for (let j = 0; j <= nx; j++) {
    const x = -E / 2 + (E * j) / nx, y = E / 2 - (E * i) / ny;
    let z = sample(Z, x, y);
    if (b.water != null && (z <= b.water || pools.some(q => x >= q.x0 && x <= q.x1 && y >= q.y0 && y <= q.y1 && inZone(q.poly, x, y)))) z = b.water;
    G[i * (nx + 1) + j] = (z - zmin) * ex;
    pos[p++] = x; pos[p++] = G[i * (nx + 1) + j]; pos[p++] = -y;
  }
  const onMap = (x, y) => { // the ground's height as the map's mesh has it, at world metres
    const fj = Math.max(0, Math.min(nx - 1e-3, ((x + E / 2) / E) * nx)), fi = Math.max(0, Math.min(ny - 1e-3, ((E / 2 - y) / E) * ny));
    const j = Math.floor(fj), i = Math.floor(fi), u = fj - j, v = fi - i, k = i * (nx + 1) + j;
    return (G[k] * (1 - u) + G[k + 1] * u) * (1 - v) + (G[k + nx + 1] * (1 - u) + G[k + nx + 2] * u) * v;
  };
  for (let i = 0; i < ny; i++) for (let j = 0; j < nx; j++) {
    const a = i * (nx + 1) + j, c = a + nx + 1;
    idx.push(a, c, a + 1, a + 1, c, c + 1);
  }
  const geo = new THREE.BufferGeometry();
  geo.setAttribute('position', new THREE.BufferAttribute(pos, 3));
  geo.setIndex(idx); geo.computeVertexNormals();
  const round = band && bandGround(b, terrain, band, ex, onMap), height = round ? round.height : onMap; // the ground's height at world metres, on the band too

  // The table's edge: a wall from the ground's rim down, so the field reads as a slab and not a floating sheet. It shows
  // only while the view tilts: at the full tilt the camera keeps to the map. `low` and `high` are the rim's heights. A
  // band takes its place: there the view keeps to the band, and the band's rim is what counts.
  let low = Infinity, high = -Infinity;
  if (round) ({ lo: low, hi: high } = round);
  else {
    const rim = [], v = [], ix = [], deep = -0.03 * E;
    for (let j = 0; j <= nx; j++) rim.push(j);
    for (let i = 1; i <= ny; i++) rim.push(i * (nx + 1) + nx);
    for (let j = nx - 1; j >= 0; j--) rim.push(ny * (nx + 1) + j);
    for (let i = ny - 1; i >= 0; i--) rim.push(i * (nx + 1));
    rim.forEach((r, k) => {
      low = Math.min(low, G[r]); high = Math.max(high, G[r]);
      v.push(pos[r * 3], pos[r * 3 + 1], pos[r * 3 + 2], pos[r * 3], deep, pos[r * 3 + 2]);
      if (k) ix.push(2 * k - 2, 2 * k - 1, 2 * k, 2 * k, 2 * k - 1, 2 * k + 1);
    });
    const wall = new THREE.BufferGeometry();
    wall.setAttribute('position', new THREE.Float32BufferAttribute(v, 3)); wall.setIndex(ix);
    scene.add(new THREE.Mesh(wall, new THREE.MeshBasicMaterial({ color: paper.clone().multiplyScalar(0.55), side: THREE.DoubleSide })));
  }

  const tex = c => { const t = new THREE.CanvasTexture(c); t.anisotropy = 4; return t; };
  const canvases = [0, 1, 2, 3].map(() => document.createElement('canvas'));
  const ctx = canvases.map(c => c.getContext('2d')), [ground, units, floats, aloft] = canvases.map(tex);
  const shared = { base: { value: tex(sheet.layer) }, units: { value: units }, tc: { value: new THREE.Vector3() }, size: { value: 0 }, extent: { value: E },
    fogA: { value: 1 }, fogB: { value: 2 }, paper: { value: paper }, sun: { value: new THREE.Vector2() } };
  const sheetOf = (live, mode, order, shape = geo, more = {}) => {
    const lift = { value: 0 };
    const m = new THREE.Mesh(shape, new THREE.ShaderMaterial({ vertexShader: VERT, fragmentShader: FRAG, uniforms: { ...shared, ...more, live: { value: live }, mode: { value: mode }, lift },
      transparent: mode === 2, depthWrite: mode !== 2 }));
    m.renderOrder = order; m.frustumCulled = false; scene.add(m);
    return { m, lift };
  };
  sheetOf(ground, 0, 0);
  const ring = round && { value: new THREE.Vector3(round.S, ((round.S - E) / 2) * BAND_FADE, 0) }, rings = [];
  if (round) {
    // The band: one grid whose lines are the map mesh's own across the map and k even steps across the band on each
    // side, less the cells over the map. So its inner edge is the map's rim, vertex for vertex: no crack and no step.
    // Where the two meshes share a rim vertex, they share its normal too, so the light does not change at the seam.
    const w = (round.S - E) / 2, k = Math.max(2, Math.min(64, Math.round(w / band.spacing)));
    const steps = (n, s) => [...Array.from({ length: k }, (_, i) => -round.S / 2 + (w * i) / k), ...Array.from({ length: n + 1 }, (_, j) => -E / 2 + (E * j) / n), ...Array.from({ length: k }, (_, i) => E / 2 + (w * (i + 1)) / k)].map(v => v * s);
    const xs = steps(nx, 1), ys = steps(ny, -1), NX = xs.length, ring3 = new Float32Array(NX * ys.length * 3), ix = [], seam = [];
    for (let i = 0, p = 0; i < ys.length; i++) for (let j = 0; j < NX; j++) {
      const mi = i - k, mj = j - k, on = mi >= 0 && mi <= ny && mj >= 0 && mj <= nx;
      if (on && (!mi || !mj || mi === ny || mj === nx)) seam.push([i * NX + j, mi * (nx + 1) + mj]);
      ring3[p++] = xs[j]; ring3[p++] = on ? G[mi * (nx + 1) + mj] : round.height(xs[j], ys[i]); ring3[p++] = -ys[i];
    }
    for (let i = 0; i < ys.length - 1; i++) for (let j = 0; j < NX - 1; j++) {
      if (i >= k && i < k + ny && j >= k && j < k + nx) continue; // over the map
      const a = i * NX + j, c = a + NX;
      ix.push(a, c, a + 1, a + 1, c, c + 1);
    }
    const shape = new THREE.BufferGeometry();
    shape.setAttribute('position', new THREE.BufferAttribute(ring3, 3)); shape.setIndex(ix); shape.computeVertexNormals();
    const nr = shape.attributes.normal, nm = geo.attributes.normal, v = new THREE.Vector3();
    for (const [r, m] of seam) {
      v.set(nr.getX(r) + nm.getX(m), nr.getY(r) + nm.getY(m), nr.getZ(r) + nm.getZ(m)).normalize();
      nr.setXYZ(r, v.x, v.y, v.z); nm.setXYZ(m, v.x, v.y, v.z);
    }
    const layer = tex(bandLayer(b, terrain, band, skin));
    rings.push(shape, layer);
    sheetOf(ground, 3, 0, shape, { band: { value: layer }, ring });
  }
  const sides = LEVELS[0].sides, walls = Array.from({ length: sides }, (_, i) => sheetOf(units, 1, i + 1)), top = sheetOf(units, 2, sides + 1), over = sheetOf(floats, 2, sides + 2);
  // What flies: a level sheet, wide enough for the canvases wherever they lie. `lift` is its height. It is drawn over
  // everything, so a hill nearer the camera never cuts an aircraft in two.
  const flat = new THREE.PlaneGeometry(4 * E, 4 * E).rotateX(-Math.PI / 2), air = sheetOf(aloft, 2, sides + 3, flat);
  air.m.material.depthTest = false; air.m.visible = false;

  let level = -1, size = 0, slow = 0, block = 0;
  let sky = null, flown = null; // the highest ground under what flies now (null: nothing flies), and that height eased
  function setLevel(n) {
    level = n; slow = 0; size = LEVELS[n].size;
    for (const c of canvases) c.width = c.height = size;
    for (const t of [ground, units, floats, aloft]) t.dispose(); // a canvas of a new size needs a new texture on the card
    shared.size.value = size;
    walls.forEach((w, i) => { w.m.visible = i < LEVELS[n].sides; });
    renderer.setPixelRatio(Math.min(LEVELS[n].ratio, devicePixelRatio || 1));
  }
  setLevel(0);

  let ty = null; // the height the camera looks at, eased so a pan over a ridge does not bob the view
  let seen = null, tilted = 0, angle = 0; // the camera the view last showed, how far it had tilted (0 to 1) and by what angle
  let eased = {}; // the tilt the full tilt has eased to near the map's edge (sim.js easeTilt), before `tilted` scales it
  const RAD = Math.PI / 180, FULL = tilt * RAD, FLOOR = Math.min(floor, tilt) * RAD;
  const KEEP = round ? round.keep : E; // the side of the square the view keeps to: the map, or the band inside its fade
  const corner = new THREE.Vector3(), W2 = new THREE.Vector2();
  // The camera the view shows for the 2D camera `c`: as the view tilts it gives way to the nearest one that keeps to the
  // map, or to the band, at the tilt it has eased to, half a ground cell inside the edge, and at the full tilt it is that one.
  const fit = c => {
    const f = tiltShow(c, W2.x, W2.y, KEEP, { a: tilted * FULL, fov: FOV * RAD, look: ty, lo: low, hi: high, inset: E / 512 }, angle), mix = (p, q) => p + (q - p) * tilted;
    return { x: mix(c.x, f.x), y: mix(c.y, f.y), zoom: Math.exp(mix(Math.log(c.zoom), Math.log(f.zoom))) };
  };
  return {
    get size() { return size; }, get level() { return level; }, get cam() { return seen; }, get angle() { return angle / RAD; }, keep: KEEP, ctx,
    // The view is overhead again: the next tilt starts from the aim, not from where the last one eased to.
    rest() { eased = {}; },
    // What `fit` gives as the view now stands, for a drag or a zoom to start from what the viewer sees.
    fit: c => (seen ? fit(c) : c),
    // Point the 3D camera where the 2D camera `cam` looks, and return the camera the three canvases are drawn with.
    aim(cam, W, H, amount, dt) {
      slow = dt > 1 / 30 ? slow + 1 : Math.max(0, slow - 2); // two seconds' worth of slow frames, not one hitch
      if (slow > 60 && level < LEVELS.length - 1) setLevel(level + 1);
      renderer.getSize(W2);
      if (W2.x !== W || W2.y !== H) renderer.setSize(W, H, false);
      W2.set(W, H);
      const h = seen ? height(seen.x, seen.y) : height(cam.x, cam.y);
      ty = ty == null ? h : ty + (h - ty) * Math.min(1, dt * 2);
      const full = easeTilt(eased, tiltAim(cam, W, H, KEEP, { a: FULL, floor: FLOOR, fov: FOV * RAD, look: ty, lo: low, hi: high, inset: E / 512 }), dt, FLOOR, FULL);
      const a = amount * full; // the tilt in and out scales the eased tilt, so the change from the flat map is one move
      tilted = amount; angle = a;
      if (ring) ring.value.z = amount; // the band comes in with the tilt, from the paper the flat map has round it
      cam = seen = fit(cam);
      const d = H / cam.zoom / (2 * Math.tan((FOV * Math.PI) / 360));
      camera.aspect = W / H; camera.near = d / 40; camera.far = d * 12; camera.updateProjectionMatrix();
      camera.position.set(cam.x, ty + d * Math.cos(a), -cam.y + d * Math.sin(a));
      camera.lookAt(cam.x, ty, -cam.y); camera.updateMatrixWorld();
      // The ground the camera sees: its four corner rays cut the plane at the height it looks at. The canvases cover a square round that.
      let x0 = Infinity, x1 = -Infinity, z0 = Infinity, z1 = -Infinity;
      for (const [u, v] of [[-1, -1], [1, -1], [-1, 1], [1, 1]]) {
        corner.set(u, v, 0.5).unproject(camera).sub(camera.position);
        const k = (ty - camera.position.y) / Math.min(-1e-6, corner.y);
        const x = camera.position.x + corner.x * k, z = camera.position.z + corner.z * k;
        x0 = Math.min(x0, x); x1 = Math.max(x1, x); z0 = Math.min(z0, z); z1 = Math.max(z1, z);
      }
      const span = Math.min(2 * E, 1.08 * Math.max(x1 - x0, z1 - z0)), tc = { x: (x0 + x1) / 2, y: -(z0 + z1) / 2, zoom: size / span };
      shared.tc.value.set(tc.x, tc.y, tc.zoom);
      block = (BLOCK / cam.zoom) * amount; // the blocks rise as the view tilts, so the change from the flat map is smooth
      const n = LEVELS[level].sides;
      walls.forEach((w, i) => { w.lift.value = (block * (i + 1)) / (n + 1); });
      top.lift.value = block; over.lift.value = block * FLOAT;
      // The sheet of what flies rises with the tilt from the height the camera looks at, where the flat map has it.
      flown = sky == null ? null : flown == null ? sky : flown + (sky - flown) * Math.min(1, dt * 2);
      if (flown != null) air.lift.value = ty + (flown - ty) * amount + block * AIR;
      shared.sun.value.set(-0.9 * block / span, 0.9 * block / span); // the sun in the north-west throws the shadow south-east
      shared.fogA.value = d * 2.2; shared.fogB.value = d * 6;
      return tc;
    },
    // The highest of the ground at the points [x, y, x, y, ...] in world metres, as the mesh has it.
    peak(pts) { let h = pts.length ? -Infinity : 0; for (let i = 0; i < pts.length; i += 2) h = Math.max(h, height(pts[i], pts[i + 1])); return h; },
    // Before `aim`: the highest ground under what flies this frame (see `peak`), or null when nothing flies. The fourth
    // canvas is drawn and shown only then.
    fly(h) { sky = h; },
    render() {
      ground.needsUpdate = units.needsUpdate = floats.needsUpdate = true;
      air.m.visible = aloft.needsUpdate = sky != null;
      renderer.render(scene, camera);
    },
    // Where a point of the map stands in the window, at the height of a block's top: [x, y] in CSS px, or null when it is out of sight.
    project(x, y) {
      corner.set(x, height(x, y) + block, -y).project(camera);
      return Math.abs(corner.x) > 1.1 || Math.abs(corner.y) > 1.1 || corner.z > 1 ? null : [((corner.x + 1) / 2) * W2.x, ((1 - corner.y) / 2) * W2.y];
    },
    // The ground under a point of the window, in world metres: the ray is cut at a height, the ground is read there, and again.
    ground(mx, my) {
      corner.set((mx / W2.x) * 2 - 1, 1 - (my / W2.y) * 2, 0.5).unproject(camera).sub(camera.position);
      let x = 0, z = 0, h = ty ?? 0;
      for (let i = 0; i < 4; i++) {
        const k = (h - camera.position.y) / Math.min(-1e-6, corner.y);
        x = camera.position.x + corner.x * k; z = camera.position.z + corner.z * k; h = height(x, -z);
      }
      return [x, -z];
    },
    dispose() { renderer.dispose(); geo.dispose(); flat.dispose(); for (const r of rings) r.dispose(); },
  };
}
