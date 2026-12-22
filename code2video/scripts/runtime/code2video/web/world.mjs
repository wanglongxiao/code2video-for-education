/* Deterministic dimensional teaching worlds; no external media or services. */
import * as THREE from "/three.mjs";
import {buildMath} from "/mathematics.mjs";
import {digestiveModel} from "/digestion.mjs";
import {farm} from "/farm.mjs";
import {articulation, presenterRig} from "/presenter.mjs";
import {performanceRig} from "/performance.mjs";

let cfg, renderer, scene, camera, output, ctx, active = -1, updateWorld, modelState;
let cast = [], places = [], beat = null;
let presenters = [];
const V = (x = 0, y = 0, z = 0) => new THREE.Vector3(x, y, z);
const clamp = x => Math.min(1, Math.max(0, x));
const ease = x => { const a = clamp(x); return a * a * (3 - 2 * a); };
const mix = (a, b, p) => a + (b - a) * p;
const TAU = Math.PI * 2;
let seed = 31;
function random() { seed = (1664525 * seed + 1013904223) >>> 0; return seed / 4294967296; }
function lattice(x, y) {
  let k = Math.imul(x, 374761393) + Math.imul(y, 668265263);
  k = Math.imul(k ^ (k >>> 13), 1274126177);
  return ((k ^ (k >>> 16)) >>> 0) / 4294967295;
}
function coherent(x, y) {
  const ix = Math.floor(x), iy = Math.floor(y), a = ease(x - ix), b = ease(y - iy);
  return mix(mix(lattice(ix, iy), lattice(ix + 1, iy), a),
    mix(lattice(ix, iy + 1), lattice(ix + 1, iy + 1), a), b) * 2 - 1;
}
function noise(x, y) {
  return coherent(x, y) * .58 + coherent(x * 2.07, y * 2.07) * .25 +
    coherent(x * 4.11, y * 4.11) * .12 + coherent(x * 8.23, y * 8.23) * .05;
}
function material(color, roughness = .55, metalness = .05, map = null) {
  const stylized = cfg?.options.style && cfg.options.style !== "realistic";
  return new THREE.MeshStandardMaterial({color, roughness: stylized ? .65 : roughness,
    metalness: stylized ? .02 : metalness, map: stylized ? null : map});
}
function mesh(geometry, mat, at = [0, 0, 0], parent = scene) {
  const m = new THREE.Mesh(geometry, mat); m.position.set(...at);
  m.castShadow = m.receiveShadow = true; parent.add(m); return m;
}
function texture(kind) {
  const c = document.createElement("canvas"); c.width = c.height = 512;
  const d = c.getContext("2d"), data = d.createImageData(512, 512);
  for (let y = 0; y < 512; y++) for (let x = 0; x < 512; x++) {
    const n = noise(x / 47, y / 47);
    const jitter = random() * .07, i = (y * 512 + x) * 4;
    let rgb;
    if (kind === "stone") {
      const vein = Math.pow(Math.abs(Math.sin(y / 74 + n * 1.3)), 27);
      rgb = [184 - vein * 40 + n * 23, 165 - vein * 37 + n * 21, 138 - vein * 31 + n * 17];
    } else if (kind === "planet") {
      const k = .42 + n * .8 + jitter;
      rgb = k > .51 ? [125 + k * 60, 97 + k * 39, 67 + k * 29]
        : [25 + k * 27, 67 + k * 62, 90 + k * 72];
    } else if (kind === "strata") {
      const stripe = .91 + .045 * Math.sin(y / 14 + Math.sin(x / 90) * .8);
      rgb = [173 * stripe + n * 20, 137 * stripe + n * 17, 94 * stripe + n * 13];
    } else {
      rgb = [150 + n * 24, 145 + n * 23, 135 + n * 19];
    }
    for (let j = 0; j < 3; j++) data.data[i + j] = Math.max(0, Math.min(255, rgb[j] + jitter * 30));
    data.data[i + 3] = 255;
  }
  d.putImageData(data, 0, 0);
  const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace;
  t.wrapS = t.wrapT = THREE.RepeatWrapping; t.anisotropy = 4; return t;
}
function rod(a, b, radius, color, parent = scene) {
  const av = V(...a), bv = V(...b), delta = bv.clone().sub(av);
  const r = mesh(new THREE.CylinderGeometry(radius, radius, delta.length(), 12),
    material(color, .32, .55), av.clone().add(bv).multiplyScalar(.5).toArray(), parent);
  r.quaternion.setFromUnitVectors(V(0, 1, 0), delta.normalize());
  return r;
}
function label(text, size = 1.2, color = "#ffffff", parent = scene) {
  const c = document.createElement("canvas"); c.width = 1024; c.height = 256;
  const d = c.getContext("2d"), face = '600 108px Arial, "Hiragino Sans GB", sans-serif';
  d.font = face;
  const lines = []; let line = "";
  // Preserve complete long statements instead of compressing them into unreadable text.
  for (const char of text) {
    if (d.measureText(line + char).width > 915 && line) { lines.push(line); line = ""; }
    line += char;
  }
  if (line) lines.push(line);
  c.height = 256 + Math.max(0, lines.length - 1) * 128; d.font = face;
  const width = Math.min(1008, Math.max(...lines.map(v => d.measureText(v).width)) + 54);
  d.fillStyle = "rgba(12,22,29,.76)"; d.beginPath();
  d.roundRect((1024 - width) / 2, 29, width, c.height - 88, 23); d.fill();
  d.textAlign = "center"; d.textBaseline = "middle"; d.fillStyle = color;
  lines.forEach((value, i) => d.fillText(value, 512, 116 + i * 128, 924));
  const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace;
  const s = new THREE.Sprite(new THREE.SpriteMaterial({map: t, transparent: true, depthTest: true}));
  s.scale.set(size * 5.6, size * 1.4 * c.height / 256, 1); parent.add(s); return s;
}
function arrow(a, b, color, scale = 1) {
  const from = V(...a), to = V(...b), dir = to.sub(from);
  const obj = new THREE.ArrowHelper(dir.clone().normalize(), from, dir.length(), color,
    .25 * scale, .15 * scale);
  scene.add(obj); return obj;
}
function base(space = false) {
  if (scene) scene.traverse(obj => {
    obj.geometry?.dispose();
    if (obj.material) for (const mat of [].concat(obj.material)) {
      mat.map?.dispose(); mat.dispose();
    }
  });
  scene = new THREE.Scene();
  const ambient = ({warm:"#e6c99f",cool:"#a4c2d2",neutral:"#bfbdaf"})[cfg.options.tone] || "#bfbdaf";
  scene.background = new THREE.Color(space ? "#02070f" : ambient);
  if (!space) scene.fog = new THREE.FogExp2(ambient, .013);
  scene.add(new THREE.HemisphereLight(space ? "#b0ddff" : "#e2edff", "#363028", space ? 1.2 : 1.7));
  const sun = new THREE.DirectionalLight("#fff0d4", space ? 4.3 : 3.5);
  sun.position.set(-7, 13, 6); sun.castShadow = true;
  sun.shadow.mapSize.set(2048, 2048); sun.shadow.camera.left = -18;
  sun.shadow.camera.right = 18; sun.shadow.camera.top = 18; sun.shadow.camera.bottom = -18;
  sun.shadow.normalBias = .035; sun.shadow.bias = -.0001; scene.add(sun);
  const rim = new THREE.DirectionalLight("#8bbfff", .9); rim.position.set(7, 5, -8); scene.add(rim);
  camera = new THREE.PerspectiveCamera(38, cfg.width / cfg.height, .1, 160);
  if (!space) {
    const floor = mesh(new THREE.PlaneGeometry(200, 200),
      material(cfg.options.tone==="warm"?"#dbbe91":"#b0b4ad", .93, 0, texture("concrete")), [0, -.13, 0]);
    floor.rotation.x = -Math.PI / 2;
    floor.material.map?.repeat.set(12, 12);
    if (places.length) {
      floor.material.map?.dispose(); floor.material.dispose();
      floor.material = new THREE.ShadowMaterial({opacity: .24});
      floor.castShadow = false;
    }
  } else {
    const coords = [];
    for (let i = 0; i < 1100; i++) {
      const a = random() * TAU, b = Math.acos(random() * 2 - 1), r = 55 + random() * 15;
      coords.push(Math.sin(b) * Math.cos(a) * r, Math.cos(b) * r, Math.sin(b) * Math.sin(a) * r);
    }
    const g = new THREE.BufferGeometry();
    g.setAttribute("position", new THREE.Float32BufferAttribute(coords, 3));
    scene.add(new THREE.Points(g, new THREE.PointsMaterial({color: "#dbe8ff", size: .065,
      transparent: true, opacity: .72})));
  }
}
function frameCamera(shot, p, target = V(0, 0, 0), radius = 18, kind = "") {
  const aspects = Math.max(1, (16 / 9) / (cfg.width / cfg.height));
  const presets = {
    wide: [.82, .68, 1.10], detail: [-.70, .60, 1.03],
    overhead: [.16, 1.57, .05], section: [.03, .40, 1.30],
  };
  const a = presets[shot] || presets.wide;
  const yaw = (p - .5) * .11;
  const r = radius * aspects * (kind === "gravitation" && shot === "overhead" ? 1.06 : 1);
  camera.position.set(target.x + r * (a[0] * Math.cos(yaw) + a[2] * Math.sin(yaw)),
    target.y + r * a[1], target.z + r * (a[2] * Math.cos(yaw) - a[0] * Math.sin(yaw)));
  camera.lookAt(target); camera.updateMatrixWorld();
}
function geometry(index) {
  base();
  const stage = cfg.lesson.scenes[index].stage;
  const [a, b] = cfg.lesson.scenes[index].values.length ? cfg.lesson.scenes[index].values : [3, 4];
  const c = Math.hypot(a, b), scale = 4 / Math.max(a, b), h = .18;
  const group = new THREE.Group(); scene.add(group); group.scale.setScalar(scale);
  const stone = texture("stone"), metal = material("#dcc7a0", .3, .62, stone);
  const shape = new THREE.Shape(); shape.moveTo(0, 0); shape.lineTo(b, 0); shape.lineTo(0, a); shape.closePath();
  const prism = new THREE.ExtrudeGeometry(shape, {depth: .20, bevelEnabled: true,
    bevelSize: .045, bevelThickness: .035, bevelSegments: 2, steps: 1});
  const triangle = mesh(prism, material("#e8e1cb", .68, .05), [0, h + .2, 0], group);
  triangle.rotation.x = Math.PI / 2;
  const points = [[0, h + .23, 0], [b, h + .23, 0], [0, h + .23, a]];
  rod(points[0], points[1], .045, "#b15c32", group);
  rod(points[1], points[2], .045, "#c6ae5b", group);
  rod(points[2], points[0], .045, "#347e93", group);
  rod([.32, h + .24, 0], [.32, h + .24, .32], .014, "#2b393a", group);
  rod([.32, h + .24, .32], [0, h + .24, .32], .014, "#2b393a", group);
  const tiles = [], targets = [], u = V(-b / c, 0, a / c), v = V(a / c, 0, b / c);
  // Unit cubes preserve exact area in the reviewed 3–4–5 demonstration.
  // Other leg lengths use three continuous extruded squares with exact sides.
  const integers = [a, b, c].every(n => Math.abs(n - Math.round(n)) < 1e-7 && n <= 12);
  function tile(x, z, color, edge = 1) {
    let solid = new THREE.BoxGeometry(edge * .965, .18, edge * .965);
    if(cfg.options.style==="pixar") {
      const outline=new THREE.Shape(), r=edge*.445;
      outline.moveTo(-r,-r);outline.lineTo(r,-r);outline.lineTo(r,r);outline.lineTo(-r,r);outline.closePath();
      solid.dispose(); solid=new THREE.ExtrudeGeometry(outline,{depth:.12,bevelEnabled:true,
        bevelThickness:.043,bevelSize:Math.min(edge*.035,.05),bevelSegments:3});
      solid.translate(0,0,-.06);solid.rotateX(-Math.PI/2);
    }
    const cube = mesh(solid,
      material(color, .4, .18, stone), [x, .19, z], group);
    tiles.push({cube, from: V(x, .19, z)}); return cube;
  }
  if (integers) {
    for (let z = 0; z < a; z++) for (let x = 0; x < a; x++) tile(-a + x + .5, z + .5, "#39778d");
    for (let z = 0; z < b; z++) for (let x = 0; x < b; x++) tile(x + .5, -b + z + .5, "#b96036");
    for (let y = 0; y < c; y++) for (let x = 0; x < c; x++)
      targets.push(V(b, .19, 0).addScaledVector(u, x + .5).addScaledVector(v, y + .5));
  } else {
    tile(-a / 2, a / 2, "#39778d", a);
    tile(b / 2, -b / 2, "#b96036", b);
    const center = V(b, .19, 0).addScaledVector(u, c / 2).addScaledVector(v, c / 2);
    const sq = tile(center.x, center.z, "#8a9359", c); sq.rotation.y = -Math.atan2(a, -b);
  }
  const boundary = [V(b, .07, 0), V(0, .07, a),
    V(0, .07, a).addScaledVector(v, c), V(b, .07, 0).addScaledVector(v, c)];
  for (let i = 0; i < 4; i++) rod(boundary[i].toArray(), boundary[(i + 1) % 4].toArray(),
    .015, "#a9915a", group).visible = stage > 0;
  const labels = [
    [stage ? `a² = ${a * a}` : `a = ${a}`, [stage ? -a / 2 - .2 : -.4, .9, a / 2]],
    [stage ? `b² = ${b * b}` : `b = ${b}`, [b / 2, .9, stage ? -b / 2 : -.4]],
    [stage >= 3 ? `c = ${Number(c.toFixed(3))}` : "c", [b / 2 + 1.3, 1.0, a / 2 + 1.5]],
  ];
  const signs=labels.map(([text, at])=>{
    const sign=label(text,.64,"#ffffff",group);sign.position.set(...at);return sign;
  });
  const cursor = mesh(new THREE.SphereGeometry(.1, 20, 12), material("#fff1c0", .13, .7), [0, 0, 0], group);
  const tcenter = stage === 0 ? V(b * scale / 3, 0, a * scale / 3) :
    V(scale * 1.3, 0, scale * (stage < 3 ? 2.25 : 1.55));
  const radius = stage === 0 ? 6.2 : stage < 3 ? 12.5 : 11.5;
  return p => {
    const cycle = (p * 2.6) % 3, edge = Math.floor(cycle), f = cycle - edge;
    cursor.position.copy(V(...points[edge]).lerp(V(...points[(edge + 1) % 3]), f));
    for (let i = 0; i < tiles.length; i++) {
      const {cube, from} = tiles[i];
      const amount = stage>3 ? 1 : ease((p - i / Math.max(1, tiles.length) * .16) / .50);
      cube.visible = stage > 0;
      if (stage > 0 && stage < 3) cube.scale.y = .05 + .95 * amount;
      if (stage >= 3 && integers) {
        cube.position.copy(from).lerp(targets[i], amount);
        cube.position.y += Math.sin(amount * Math.PI) * (1 + i % 3 * .14);
        cube.rotation.y = mix(0, -Math.atan2(a, -b), amount);
      }
    }
    frameCamera(cfg.shots[index], p, tcenter, radius, "geometry");
    if(stage>=3) for(const sign of signs.slice(0,2))sign.visible=stage===3 && p<.18;
    if(cfg.width>=cfg.height){
      const aim=stage===0?V(b*scale*.48,.2,a*scale*.48):V(1.75*scale,0,1.65*scale);
      const r=stage===0?8.1:(stage>2?21.5:20.0);
      const lift=cfg.shots[index]==="overhead"?1.28:stage===0?.95:1.02;
      const turn=(p-.5)*.10+(cfg.shots[index]==="detail"?-.14:.06);
      camera.position.copy(aim).add(V(r*Math.sin(turn)*.67,r*lift,r*.67*Math.cos(turn)));
      camera.lookAt(aim);camera.updateMatrixWorld();
      camera.setViewOffset(cfg.width,cfg.height,presenters.length?-cfg.width*.105:0,cfg.height*.035,cfg.width,cfg.height);
    }
    return {model: "geometry", a, b, c, area_a: a * a, area_b: b * b, area_c: c * c,
      transfer_fraction: stage >= 3 ? ease(p / .50) : 0, tile_count: tiles.length,
      camera: camera.position.toArray()};
  };
}
function gravitation(index) {
  base(true);
  const surface = texture("planet");
  const sphere1 = mesh(new THREE.SphereGeometry(1.38, 80, 56),
    material("#f4f1e6", .81, .03, surface));
  const sphere2 = mesh(new THREE.SphereGeometry(.79, 64, 48),
    material("#e09557", .78, .03, texture("stone")));
  const halo = mesh(new THREE.SphereGeometry(1.405, 60, 40),
    new THREE.ShaderMaterial({transparent: true, depthWrite: false, uniforms: {},
      vertexShader: "varying vec3 n; varying vec3 v; void main(){vec4 q=modelViewMatrix*vec4(position,1.); n=normalize(normalMatrix*normal); v=normalize(-q.xyz); gl_Position=projectionMatrix*q;}",
      fragmentShader: "varying vec3 n; varying vec3 v; void main(){float a=pow(1.-max(0.,dot(normalize(n),normalize(v))),3.)*.47;gl_FragColor=vec4(.28,.62,.95,a);}"}));
  const names = [label("m₁", 1.0), label("m₂", 1.0)];
  const doubledName = label("2m₂", 1.0);
  const force1 = arrow([0, 0, 0], [2, 0, 0], "#ffca6c");
  const force2 = arrow([0, 0, 0], [-2, 0, 0], "#ffca6c");
  const distance = new THREE.Line(new THREE.BufferGeometry().setFromPoints([V(), V(1, 0, 0)]),
    new THREE.LineDashedMaterial({color: "#b1d0de", dashSize: .17, gapSize: .12, transparent: true, opacity: .65}));
  scene.add(distance);
  const rule = label(index === 0 ? "F₁ = F₂" : index === 1 ? "r → 2r" : "m₂ → 2m₂", 1.15, "#ffdda1");
  const mats = [sphere1.material, sphere2.material];
  return p => {
    const action = ease((p - .12) / .60);
    const d = index === 0 ? mix(8, 6.7, action) : index === 1 ? mix(6, 12, action) : 8;
    const mass2 = index === 2 ? mix(1, 2, action) : 1;
    const f = 3 * mass2 / (d * d);
    sphere1.position.set(-d * .33, 0, 0);
    sphere2.position.set(d * .67, 0, 0);
    sphere1.rotation.y = p * .12; sphere2.rotation.y = p * .15;
    halo.position.copy(sphere1.position);
    names[0].position.set(sphere1.position.x, -1.85, 0);
    names[1].position.set(sphere2.position.x, -1.27, 0);
    doubledName.position.copy(names[1].position);
    doubledName.visible = index === 2 && mass2 > 1.99;
    names[1].visible = !doubledName.visible;
    const length = Math.max(.25, f * 22);
    force1.position.set(sphere1.position.x + 1.55, .2, 0); force1.setLength(length, .23, .14);
    force2.position.set(sphere2.position.x - .96, .2, 0); force2.setLength(length, .23, .14);
    const pos = distance.geometry.attributes.position;
    pos.setXYZ(0, sphere1.position.x, -2.45, 0);
    pos.setXYZ(1, sphere2.position.x, -2.45, 0); pos.needsUpdate = true; distance.computeLineDistances();
    rule.position.set(d * .17, 2.25, 0);
    if (index === 2) mats[1].color.setRGB(mix(.72, .52, action), mix(.34, .22, action), mix(.13, .09, action));
    // The second view looks down the orbital plane while retaining distance legibility.
    const shot = ["overhead", "detail"].includes(cfg.shots[index]) ? "section" : cfg.shots[index];
    frameCamera(shot, p, V(d * .15, 0, 0), index === 1 ? 13.0 : 9.3, "gravitation");
    if (index === 2) {
      camera.position.x -= 2.2;
      camera.lookAt(V(d * .15, .3, 0)); camera.updateMatrixWorld();
    }
    return {model: "gravitation", distance: d, reference_distance: index === 1 ? 6 : 8,
      mass1: 3, mass2, force1: f, force2: f, opposite_directions: true,
      force_ratio: index === 1 ? 36 / (d * d) : index === 2 ? mass2 : 64 / (d * d),
      camera: camera.position.toArray()};
  };
}
function tectonics(index) {
  base();
  scene.background.set("#9eb2b8"); scene.fog.color.set("#9eb2b8");
  const group = new THREE.Group(); scene.add(group);
  const W = 84, D = 44, positions = [], colors = [], indices = [], sideIndices = [];
  for (let z = 0; z <= D; z++) for (let x = 0; x <= W; x++) {
    positions.push(-7 + x / W * 14, 1, -3.7 + z / D * 7.4); colors.push(1, 1, 1);
  }
  for (let z = 0; z < D; z++) for (let x = 0; x < W; x++) {
    const a = z * (W + 1) + x, b = a + 1, c = a + W + 1;
    indices.push(a, c, b, b, c, c + 1);
  }
  const g = new THREE.BufferGeometry();
  g.setAttribute("position", new THREE.Float32BufferAttribute(positions, 3));
  g.setAttribute("color", new THREE.Float32BufferAttribute(colors, 3)); g.setIndex(indices);
  const land = mesh(g, new THREE.MeshStandardMaterial({vertexColors: true, roughness: .96,
    metalness: 0, side: THREE.DoubleSide}), [0, 1.75, 0], group);
  const sideG = new THREE.BufferGeometry(), sidePos = [];
  const edges = [];
  for (let x = 0; x < W; x++) edges.push([x, x + 1]);
  for (let z = 0; z < D; z++) edges.push([z * (W + 1) + W, (z + 1) * (W + 1) + W]);
  for (let x = W; x > 0; x--) edges.push([D * (W + 1) + x, D * (W + 1) + x - 1]);
  for (let z = D; z > 0; z--) edges.push([z * (W + 1), (z - 1) * (W + 1)]);
  const uv = [];
  for (let e = 0; e < edges.length; e++) {
    sidePos.push(0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0);
    const i = e * 4; sideIndices.push(i, i + 1, i + 2, i, i + 2, i + 3);
    uv.push(e / 17, 0, (e + 1) / 17, 0, (e + 1) / 17, 1, e / 17, 1);
  }
  sideG.setAttribute("position", new THREE.Float32BufferAttribute(sidePos, 3));
  sideG.setAttribute("uv", new THREE.Float32BufferAttribute(uv, 2)); sideG.setIndex(sideIndices);
  mesh(sideG, material("#c7a377", .95, 0, texture("strata")), [0, 1.75, 0], group);
  const water = mesh(new THREE.BoxGeometry(1, .06, 7.46),
    new THREE.MeshPhysicalMaterial({color: "#3b829e", metalness: .12, roughness: .25,
      transparent: true, opacity: .90}), [-.6, 2.34, 0], group);
  const local=name=>cfg.labels?.[name]||name;
  const india = label(local("India"), .85);
  const eurasia = label(local("Eurasia"), .85);
  const highland = label(local("Tibetan Plateau"), .92);
  const ridge = label(local("Himalaya"), .85);
  const thrust = arrow([-6, 2.65, 4.2], [-3.4, 2.65, 4.2], "#d28a48", 1.3);
  const underG = new THREE.BufferGeometry();
  underG.setAttribute("position", new THREE.Float32BufferAttribute(new Array(12).fill(0), 3));
  underG.setIndex([0, 1, 2, 0, 2, 3]);
  const under = mesh(underG, new THREE.MeshStandardMaterial({color: "#a99069",
    roughness: .92, side: THREE.DoubleSide}));
  const underLabel = label(local("Underthrusting"), .82);
  const color = new THREE.Color(), top = g.attributes.position, cs = g.attributes.color, sides = sideG.attributes.position;
  return p => {
    const action = ease((p - .10) / .70), uplift = index === 0 ? 0 :
      index === 1 ? .85 * action : .85 + .15 * action;
    const gap = index === 0 ? mix(3.7, .65, action) : 0;
    for (let i = 0; i < top.count; i++) {
      const x = positions[i * 3], z = positions[i * 3 + 2];
      const n = noise(x * 1.7, z * 1.8);
      const mountain = Math.exp(-((x - .9 - noise(z * .65, 9) * .32) ** 2) / .57) *
        (1.2 + .8 * Math.abs(noise(z * 1.3, x * 2.1)) + n * .5);
      const plateau = (1 / (1 + Math.exp(-(x - 1.2) * 3))) *
        (1 / (1 + Math.exp((x - 6.3) * 4))) * 1.72;
      let y = .67 + .15 * n + uplift * (mountain + plateau + Math.abs(n) * .48);
      if (index === 0 && x > -.4 - gap && x < -.4) y = .18 + n * .07;
      top.setY(i, y);
      color.set(y > 2.96 ? "#e0e2dd" : y > 2.0 ? "#8f8978" : x < 0 ? "#aa925d" : "#819071");
      color.multiplyScalar(.83 + .26 * (n + .5));
      cs.setXYZ(i, color.r, color.g, color.b);
    }
    top.needsUpdate = cs.needsUpdate = true; g.computeVertexNormals();
    for (let e = 0; e < edges.length; e++) {
      const [a, b] = edges[e], k = e * 4;
      sides.setXYZ(k, top.getX(a), top.getY(a), top.getZ(a));
      sides.setXYZ(k + 1, top.getX(b), top.getY(b), top.getZ(b));
      const baseA = -1.2 - .35 * uplift * Math.exp(-((top.getX(a) - 2.8) ** 2) / 11);
      const baseB = -1.2 - .35 * uplift * Math.exp(-((top.getX(b) - 2.8) ** 2) / 11);
      sides.setXYZ(k + 2, top.getX(b), baseB, top.getZ(b));
      sides.setXYZ(k + 3, top.getX(a), baseA, top.getZ(a));
    }
    sides.needsUpdate = true; sideG.computeVertexNormals();
    water.visible = index === 0; water.scale.x = gap; water.position.x = -.4 - gap / 2;
    const edge = index === 0 ? -.4 : .35;
    const tip = index === 0 ? 2.0 + action * .4 : 1.4 + uplift * 3.8;
    const ug = underG.attributes.position;
    ug.setXYZ(0, edge, 2.14, 3.72); ug.setXYZ(1, tip, .62, 3.72);
    ug.setXYZ(2, tip - .18, .49, 3.72); ug.setXYZ(3, edge - .18, 1.99, 3.72);
    ug.needsUpdate = true; underG.computeVertexNormals();
    underLabel.visible = index === 1; underLabel.position.set(2.5, .93, 4.1);
    india.position.set(-4.8, 3.1, -.5); eurasia.position.set(5.1, 4.0, -1.7);
    highland.visible = ridge.visible = index === 2;
    highland.position.set(3.6, 5.0, -.5); ridge.position.set(.7, 4.7, 2.6);
    india.visible = index !== 2; eurasia.visible = index !== 2;
    thrust.position.x = -6 + action * 1.4;
    frameCamera(cfg.shots[index], p, V(0, 1.95, 0), index === 2 ? 15 : 16, "tectonics");
    return {model: "tectonics", ocean_gap: gap, crustal_thickening: uplift,
      schematic: true, exaggerated_relief: true, camera: camera.position.toArray()};
  };
}
function objects(index) {
  base();
  const demo = cfg.lesson.scenes[index].demonstration, things = [];
  mesh(new THREE.BoxGeometry(12.8, .38, 8), material("#826043", .47, .03, texture("stone")), [0, .18, 0]);
  for (const prop of demo.props) {
    const g = prop.kind === "sphere" ? new THREE.SphereGeometry(1, 48, 32) :
      prop.kind === "cone" ? new THREE.ConeGeometry(.7, 1.4, 48) :
      prop.kind === "pencil" ? new THREE.CylinderGeometry(.05, .05, 2, 6) :
      new THREE.BoxGeometry(1.3, .6, .9);
    const m = mesh(g, material(prop.color, .36, .10), [0, .8, 0]);
    const tag = prop.label ? label(prop.label, .52) : null;
    things.push({prop, m, tag});
  }
  return p => {
    const states = [];
    for (const {prop, m, tag} of things) {
      const q = ease((p - demo.cue - prop.delay * .3) / .5), end = prop.end || prop.start;
      const size = prop.size * 9;
      const x = (mix(prop.start[0], end[0], q) - .5) * 12;
      const z = (mix(prop.start[1], end[1], q) - .5) * 7;
      const restHeight = {sphere: 1, cone: .7, pencil: .05, block: .3}[prop.kind];
      m.position.set(x, .38 + size * restHeight +
        Math.sin(q * Math.PI) * prop.lift * 18, z);
      m.scale.setScalar(size * (prop.reveal ? Math.max(.001, ease(q * 3)) : 1));
      m.rotation.y = (prop.yaw + prop.turn * q) * Math.PI / 180;
      if (prop.kind === "pencil") m.rotation.z = Math.PI / 2;
      if (tag) tag.position.set(x, m.position.y + 1.2, z);
      states.push({x, z, size, q});
    }
    frameCamera(cfg.shots[index], p, V(0, 1, 0), 12, "objects");
    return {model: "objects", objects: states, camera: camera.position.toArray()};
  };
}
function concept(index) {
  base();
  const content = cfg.lesson.scenes[index];
  if (content.visual==="solution_steps" && content.steps.length && presenters.length && cfg.width>=cfg.height) {
    // A single physical teaching surface leaves the narrator and equations in one shot.
    const paper=document.createElement("canvas");paper.width=1350;paper.height=680;
    const c=paper.getContext("2d"), tex=new THREE.CanvasTexture(paper);tex.colorSpace=THREE.SRGBColorSpace;
    const board=mesh(new THREE.BoxGeometry(8.8,4.5,.15),material("#976c48",.58,.04),[.1,2.66,-.18]);
    const ink=mesh(new THREE.PlaneGeometry(8.55,4.30),new THREE.MeshBasicMaterial({map:tex,toneMapped:false}),[.1,2.66,-.09]);
    board.castShadow=true;ink.castShadow=false;
    for(const x of [-3.3,3.55])mesh(new THREE.BoxGeometry(.12,.56,.25),material("#715540",.8),[x,.30,-.18]);
    let last=-1;
    return p=>{
      const idx=Math.min(content.steps.length-1,Math.floor(p*content.steps.length*1.08));
      const phase=Math.min(1,Math.max(0,p*content.steps.length*1.08-idx)*4);
      const tick=idx*100+Math.round(phase*20);
      if(tick!==last){last=tick;
        c.fillStyle="#f5eedf";c.fillRect(0,0,1350,680);c.fillStyle="#115b56";c.fillRect(0,0,18,680);
        c.fillStyle="#486461";c.font="bold 28px Arial";c.fillText(`STEP     /     ${String(index+1).padStart(2,"0")}`,70,62);
        const gap=Math.min(124,458/content.steps.length);
        content.steps.forEach((line,i)=>{const y=155+i*gap;c.fillStyle=i<=idx?"#23413f":"#c2bcb0";
          c.font=`${i===idx?"bold ":""}${i===idx?67:54}px Arial, "PingFang SC", sans-serif`;
          c.fillText(line,80,y,1190);
          if(i===idx){c.fillStyle="#ce8c49";c.fillRect(80,y+20,Math.min(1160,c.measureText(line).width)*phase,6);}
        });tex.needsUpdate=true;
      }
      camera.position.set(.15+.18*Math.sin(p*3),2.6+.04*p,10.9);camera.lookAt(.12,2.55,0);
      camera.setViewOffset(cfg.width,cfg.height,-cfg.width*.116,cfg.height*.025,cfg.width,cfg.height);
      camera.updateMatrixWorld();return {model:"worked-solution",active_step:idx,step_count:content.steps.length};
    };
  }
  let nodes = content.nodes;
  if (!nodes.length) {
    const statements = content.steps.length ? content.steps : [content.title, content.equation || content.narration];
    nodes = statements.map((text, i) => ({id: String(i), label: text, x: .18 + .64 * (i % 2),
      y: .22 + .51 * Math.floor(i / 2), shape: "box"}));
  }
  const mapping = {}, bodies = nodes.map((node, i) => {
    const m = mesh(node.shape === "circle" ? new THREE.SphereGeometry(.56, 32, 24) :
      new THREE.BoxGeometry(3.7, .20, 1.9), material(i % 2 ? "#b07846" : "#577d85", .38, .15));
    const tag = label(node.label, .74); mapping[node.id] = m;
    return {node, m, tag};
  });
  const lines = (content.links.length ? content.links :
    nodes.slice(1).map((n, i) => ({source: nodes[i].id, target: n.id}))).map(link => ({
      link, line: new THREE.Line(new THREE.BufferGeometry().setFromPoints([V(), V(1, 1, 1)]),
        new THREE.LineBasicMaterial({color: "#d3a25b"}))
    }));
  lines.forEach(item => scene.add(item.line));
  return p => {
    const q = ease(p / .7);
    for (const {node, m, tag} of bodies) {
      const x = mix(node.x, node.to_x ?? node.x, q), y = mix(node.y, node.to_y ?? node.y, q);
      m.position.set((x - .5) * 14, .35, (y - .5) * 8);
      tag.position.copy(m.position).add(V(0, .95, 0));
    }
    for (const {link, line} of lines) {
      const a = mapping[link.source].position.clone().add(V(0, .15, 0));
      const b = mapping[link.target].position.clone().add(V(0, .15, 0));
      line.geometry.setFromPoints([a, a.clone().lerp(b, q)]);
    }
    frameCamera(cfg.shots[index], p, V(0, .4, 0), 12.6, "concept");
    return {model: "concept", reveal_fraction: q, camera: camera.position.toArray()};
  };
}
function mathematics(index) {
  return buildMath({THREE, cfg, base, mesh, material, rod, label, V, ease, mix,
    frameCamera, getCamera: () => camera, getScene: () => scene}, index);
}
function processWorld(index) {
  base();
  const s = cfg.lesson.scenes[index];
  if (s.visual === "oxidation") {
    const start = [V(-3, .9, -1.35), V(-3, .9, 1.35), V(2.6, .9, -.48), V(2.6, .9, .48)];
    const end = [V(-.6, .9, -1.35), V(-.6, .9, 1.35), V(.57, .9, -1.35), V(.57, .9, 1.35)];
    const atoms = start.map((at, i) => ({
      body: mesh(new THREE.SphereGeometry(i < 2 ? .60 : .49, 48, 32),
        material(i < 2 ? "#7698ba" : "#b76f55", .29, .19), at.toArray()),
      label: label(i < 2 ? "Mg" : "O", .7),
    }));
    return p => {
      const q = s.stage ? ease(p / .8) : 0;
      atoms.forEach(({body, label: tag}, i) => {
        body.position.copy(start[i]).lerp(end[i], q);
        tag.position.copy(body.position).add(V(0, .86, 0));
      });
      frameCamera(cfg.shots[index], p, V(0, .7, 0), 10, "process");
      return {model: "process", reaction: "2Mg+O2=2MgO", magnesium_atoms: 2, oxygen_atoms: 2,
        reaction_fraction: q, camera: camera.position.toArray()};
    };
  }
  const rock = texture("stone"), parts = [];
  for (const side of [-1, 1]) {
    const outline = new THREE.Shape();
    const polygon = [[-1.3, -2], [.35, -1.6], [1.1, -.3], [.4, .7], [.7, 2], [-1.0, 1.4]];
    polygon.forEach(([x, y], i) => i ? outline.lineTo(x * side, y) : outline.moveTo(x * side, y));
    outline.closePath();
    const continent = mesh(new THREE.ExtrudeGeometry(outline, {depth: .45, bevelEnabled: true,
      bevelSize: .06, bevelThickness: .03, bevelSegments: 2}),
      material(side < 0 ? "#718e71" : "#b59a60", .83, .01, rock));
    continent.rotation.x = -Math.PI / 2; parts.push(continent);
  }
  if (s.stage >= 2) {
    for (const [i, part] of parts.entries()) {
      for (const z of [-.9, .2, 1.0]) {
        const mark = mesh(new THREE.SphereGeometry(.11, 16, 12),
          material("#f0c064", .30, .1), [(i ? -.7 : .7), z, .57], part);
      }
    }
  }
  if (s.stage >= 3) rod([0, .28, -3.2], [0, .28, 3.2], .12, "#d59254");
  const ocean = mesh(new THREE.BoxGeometry(12, .10, 8), material("#537f94", .3, .10), [0, .05, 0]);
  return p => {
    const q = s.stage ? ease(p / .85) : 0;
    parts.forEach((part, i) => part.position.set((i ? 1 : -1) * (1.0 + 2.0 * q), .35, 0));
    frameCamera(cfg.shots[index], p, V(0, .4, 0), 11, "process");
    return {model: "process", schematic_pangaea: true, separation: q,
      camera: camera.position.toArray()};
  };
}
function chunks(text) {
  if(/[\u3000-\u9fff]/u.test(text)){
    const pieces=text.match(/[^\u3002\uff01\uff1f\uff1b\u3001\uff0c]+[\u3002\uff01\uff1f\uff1b\u3001\uff0c]?/gu)||[text];
    const lines=[];let line="";
    for(const phrase of pieces){if(line && (line.length+phrase.length>34||/[\u3002\uff01\uff1f]$/u.test(line))){
      lines.push(line);line="";}line+=phrase;}
    if(line)lines.push(line);return lines;
  }
  const limit = /[\u3000-\u9fff]/u.test(text) ? 40 : 92;
  const tokens = /[\u3000-\u9fff]/u.test(text) ? [...text] : text.split(/(?<=\s)/u);
  const parts = []; let current = "";
  for (const word of tokens) {
    if ((current + word).length > limit && current) { parts.push(current.trim()); current = ""; }
    current += word;
  }
  if (current) parts.push(current.trim());
  return parts;
}
function wrapText(text, maxWidth) {
  const words = /[\u3000-\u9fff]/u.test(text) ? [...text] : text.split(" ");
  const joiner = /[\u3000-\u9fff]/u.test(text) ? "" : " ";
  const lines = []; let line = "";
  for (const word of words) {
    const candidate = line ? line + joiner + word : word;
    if (ctx.measureText(candidate).width > maxWidth && line) { lines.push(line); line = word; }
    else line = candidate;
  }
  if (line) lines.push(line); return lines;
}
function overlay(index, elapsed, duration) {
  const {width: w, height: h} = cfg, content = cfg.lesson.scenes[index], factor = h / 720;
  const shade = ctx.createLinearGradient(0, 0, 0, h);
  shade.addColorStop(0, "rgba(5,13,20,.65)"); shade.addColorStop(.24, "rgba(5,13,20,0)");
  shade.addColorStop(.71, "rgba(5,13,20,0)"); shade.addColorStop(1, "rgba(5,13,20,.89)");
  ctx.fillStyle = shade; ctx.fillRect(0, 0, w, h);
  ctx.textAlign = "left"; ctx.fillStyle = "#f4eee2";
  ctx.font = `500 ${29 * factor}px Arial, "Hiragino Sans GB", sans-serif`;
  ctx.fillText(content.title, 42 * factor, 57 * factor, w - 84 * factor);
  const note = cfg.labels?.model_note || "3D model · schematic scale";
  ctx.font = `400 ${15 * factor}px Arial, "Hiragino Sans GB", sans-serif`;
  ctx.fillStyle = "#d2d6d7"; ctx.fillText(note, 44 * factor, 85 * factor);
  if (content.equation) {
    ctx.font = `500 ${31 * factor}px Arial, "Hiragino Sans GB", sans-serif`;
    ctx.textAlign = "center"; ctx.fillStyle = "#ffe5af";
    ctx.fillText(content.equation, w / 2, h - 128 * factor, w - 80 * factor);
  }
  const parts = chunks(content.narration);
  const q = clamp((elapsed - .35) / Math.max(.1, duration - .8)) * parts.reduce((s, v) => s + v.length, 0);
  let consumed = 0, selected = parts.at(-1);
  for (const part of parts) { consumed += part.length; if (q < consumed) { selected = part; break; } }
  ctx.font = `400 ${24 * factor}px Arial, "Hiragino Sans GB", sans-serif`;
  ctx.textAlign = "center"; ctx.fillStyle = "#fff9ef";
  const lines = wrapText(selected, w - 100 * factor);
  for (let i = 0; i < lines.length; i++)
    ctx.fillText(lines[i], w / 2, h - (lines.length - i) * 31 * factor - 17 * factor);
}
window.setupWorld = async spec => {
  cfg = spec;
  async function load(data) {
    const image = new Image(); image.src = data; await image.decode(); return image;
  }
  cast = await Promise.all((spec.media?.characters || []).map(load));
  presenters = (spec.media?.mouths || []).map((marks,i)=>{
    const map=spec.media?.performance?.[i],aspect=cast[i].width/cast[i].height;
    const lip=presenterRig(cast[i],marks,Math.min(spec.width*(map ? .34 : .265),spec.height*(map ? .72 : .42)*aspect));
    return map?performanceRig(lip,map,aspect,marks):lip;
  });
  places = await Promise.all((spec.media?.backgrounds || []).map(load));
  renderer = new THREE.WebGLRenderer({antialias: true, preserveDrawingBuffer: true, alpha: !!places.length,
    powerPreference: "high-performance"});
  renderer.setSize(cfg.width, cfg.height); renderer.setPixelRatio(1);
  renderer.outputColorSpace = THREE.SRGBColorSpace;
  renderer.toneMapping = THREE.ACESFilmicToneMapping; renderer.toneMappingExposure = 1.05;
  renderer.shadowMap.enabled = true; renderer.shadowMap.type = THREE.PCFSoftShadowMap;
  output = document.createElement("canvas"); output.width = cfg.width; output.height = cfg.height;
  ctx = output.getContext("2d", {alpha: false}); document.body.append(output);
};
window.frameAt = t => {
  let index = cfg.timeline.findIndex(part => t < part.end); if (index < 0) index = cfg.timeline.length - 1;
  const part = cfg.timeline[index], elapsed = t - part.start, duration = part.end - part.start;
  if (index !== active) {
    seed = 31; active = index;
    const content = cfg.lesson.scenes[index];
    const route = cfg.world !== "mixed" ? cfg.world :
      content.demonstration ? "objects" : content.visual === "triangle" ? "geometry" :
      ["text", "solution_steps", "diagram"].includes(content.visual) ? "concept" :
      ["continental_drift", "oxidation"].includes(content.visual) ? "process" : "mathematics";
    const digestion=i=>{base();return digestiveModel(THREE,scene,camera,cfg,i)};
    const farm_count=i=>{base();return farm(THREE,scene,camera,cfg,i)};
    updateWorld = ({geometry, gravitation, tectonics, objects, concept, mathematics,digestion,farm_count,
      process: processWorld})[route](index);
  }
  const p = clamp((elapsed - .35) / Math.max(.1, duration - .8));
  const beats = cfg.media?.beats || [];
  const phase = t / cfg.options.duration;
  const bi = beats.findLastIndex(b => b.start <= phase);
  beat = bi >= 0 ? beats[bi] : null;
  const plannedShot = cfg.shots[index];
  if (beat && cfg.lesson.scenes[index].shot === "auto") cfg.shots[index] = beat.shot;
  modelState = updateWorld(p);
  const renderedShot = cfg.shots[index]; cfg.shots[index] = plannedShot;
  const w = cfg.width, h = cfg.height;
  if (places.length) {
    scene.background = null; renderer.setClearColor(0, 0);
    const image = places[index % places.length], scale = Math.max(w / image.width, h / image.height);
    ctx.fillStyle = "#333"; ctx.fillRect(0, 0, w, h);
    ctx.drawImage(image,(w-image.width*scale)/2,(h-image.height*scale)/2,image.width*scale,image.height*scale);
  }
  renderer.render(scene, camera); ctx.drawImage(renderer.domElement, 0, 0);
  const pose=articulation(cfg.media?.voice,index,t), opening=pose.open;
  if (cast.length) {
    const direction=cfg.lesson.scenes[index].acting;
    const slot=direction?.pose ?? index % cast.length, image=cast[slot], rig=presenters[slot];
    const full=!!cfg.media?.performance?.[slot];
    const scale = Math.min(w*(full?.34:rig ? .265 : .21)/image.width,h*(full?.72:rig ? .42 : .39)/image.height);
    const cw=image.width*scale,ch=image.height*scale,x=w*.035,y=h*(full?.83:.72)-ch;
    ctx.save(); ctx.shadowColor="rgba(0,0,0,.32)"; ctx.shadowBlur=h*.009;
    const track=cfg.media?.voice?.tracks[index];
    const speechProgress=track?clamp((t-track.start)/(track.end-track.start)):p;
    ctx.shadowOffsetY=h*.006;ctx.drawImage(rig?rig(opening,pose.width,t,p,index,!!track&&t>=track.start&&t<track.end,direction,speechProgress):image,x,y+(rig?0:Math.sin(t*2)*h*.003),cw,ch);ctx.restore();
  }
  if (beat) {
    ctx.save(); ctx.globalCompositeOperation="soft-light"; ctx.fillStyle=beat.color;
    ctx.globalAlpha=.65; ctx.fillRect(0,0,w,h); ctx.restore();
    const d = Math.max(0,1-(phase-beat.start)*cfg.options.duration/.22);
    ctx.fillStyle=`rgba(12,15,18,${.24*d})`;ctx.fillRect(0,0,w,h);
  }
  overlay(index, elapsed, duration);
  if(cfg.world==="farm_count"){
    const zh=cfg.lesson.language==="zh", s=h/720;
    const value=modelState.feet===null?(zh?"\u811a\u6570\u7ebf\u7d22  22":"Feet clue: 22"):
      (zh?"\u6a21\u578b\u811a\u6570  ":"Model feet: ")+modelState.feet;
    ctx.save();ctx.font=`600 ${24*s}px Arial, sans-serif`;ctx.textAlign="right";const tw=ctx.measureText(value).width;
    ctx.fillStyle="#24594f";ctx.beginPath();ctx.roundRect(w-38*s-tw-30*s,30*s,tw+30*s,46*s,15*s);ctx.fill();
    ctx.fillStyle="#fff3d8";ctx.fillText(value,w-53*s,61*s);ctx.restore();
  }
  if(cfg.world==="digestion")for(const l of modelState.labels){
    const s=h/720;ctx.save();ctx.font=`600 ${21*s}px Arial,sans-serif`;ctx.textAlign=l.side>0?"left":"right";
    const tx=l.x*w+l.side*6*s,tw=ctx.measureText(l.name).width;
    ctx.fillStyle="#143641";ctx.fillRect(l.side>0?tx-3*s:tx-tw-3*s,l.y*h-15*s,tw+6*s,27*s);
    ctx.fillStyle="#fff3d4";ctx.fillText(l.name,tx,l.y*h+5*s);ctx.restore();
  }
  return {jpeg: output.toDataURL("image/jpeg", .94).split(",")[1],
    state: {scene: index, shot: renderedShot, reference_beat: bi,
      character: cast.length ? (cfg.lesson.scenes[index].acting?.pose ?? index % cast.length) : null, mouth_open: Math.round(opening*1000)/1000,
      viseme:pose.shape,
      background: places.length ? index % places.length : null, ...modelState}};
};
