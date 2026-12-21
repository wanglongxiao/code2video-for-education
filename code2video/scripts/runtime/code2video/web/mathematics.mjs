/* Exact typed mathematics as dimensional models, never rewritten as prose cards. */
export function buildMath(api, index) {
  const {THREE, cfg, base, mesh, material, rod, label, V, ease, mix, frameCamera, getCamera} = api;
  base();
  const s = cfg.lesson.scenes[index], things = [], lines = [];
  const line = (color, points) => {
    const make = points => new THREE.TubeGeometry(
      new THREE.CatmullRomCurve3(points), points.length > 2 ? 144 : 2, .026, 6, false);
    const item = mesh(make(points), material(color, .48, .10));
    item.setPoints = points => { item.geometry.dispose(); item.geometry = make(points); };
    lines.push(item); return item;
  };
  let animate = () => ({});
  if (s.visual === "fractions") {
    const [a, b] = s.values.length ? s.values : s.stage === 5 ? [.25, .25] : [.5, .25];
    const values = s.stage >= 3 ? [a + b] : [a, b];
    const pieces = [];
    values.forEach((value, i) => {
      const x = values.length === 1 ? 0 : i * 5.4 - 2.7;
      const full = mesh(new THREE.CylinderGeometry(1.85, 1.85, .30, 80),
        material("#d5b487", .80, 0), [x, .2, 0]);
      const wedge = mesh(new THREE.CylinderGeometry(1.86, 1.86, .13, 80, 1, false, 0,
        Math.PI * 2 * value), material(i ? "#b97c43" : "#497a89", .48, .08), [x, .425, 0]);
      const denominator = s.stage < 2 && value === .5 ? 2 : 4;
      const tag = label(`${Number((value * denominator).toFixed(4))}/${denominator}`, .94);
      tag.position.set(x, 1.35, .2); pieces.push(wedge);
      for (let q = 0; q < denominator; q++) rod([x, .51, 0],
        [x + Math.sin(q * Math.PI * 2 / denominator) * 1.86, .51,
          Math.cos(q * Math.PI * 2 / denominator) * 1.86],
        .016, "#f1e5c7");
    });
    animate = p => {
      for (let i = 0; i < pieces.length; i++)
        pieces[i].position.y = .425 + (1 - ease(p / .62)) * .5;
      return {fractions: values, sum: a + b};
    };
  } else if (s.visual === "derivative" || s.visual === "integral") {
    const x0 = s.values[0] ?? (s.stage === 5 ? 3 : 2);
    const upper = s.visual === "integral" ? (s.values[0] || 2) : Math.max(3, x0 + 1.25);
    const horizontal = 7.5 / Math.max(upper, 3), vertical = 3.6 / Math.max(upper * upper, 9);
    const point = (x, y) => V(-3.8 + x * horizontal, .32 + y * vertical, 0);
    rod(point(0, 0).toArray(), point(Math.max(upper, 3) + .1, 0).toArray(), .025, "#4c646c");
    rod(point(0, 0).toArray(), point(0, Math.max(upper * upper, 9) + .2).toArray(), .025, "#4c646c");
    const step = Math.max(1, Math.ceil(upper / 6));
    for (let i = 0; i <= Math.max(upper, 3); i += step) {
      const t = label(String(i), .46); t.position.copy(point(i, 0)).add(V(0, -.03, .15));
    }
    const ystep = Math.max(1, Math.ceil(upper ** 2 / 5));
    for (let y = ystep; y <= upper ** 2; y += ystep) {
      const tag = label(String(y), .40); tag.position.copy(point(0, y)).add(V(-.34, 0, 0));
    }
    const curve = line("#85532f", Array.from({length: 181}, (_, i) => {
      const x = i / 180 * Math.max(upper, 3); return point(x, x * x);
    }));
    const curveLabel = label("y = x²", .85); curveLabel.position.set(4.2, 3.3, 0);
    if (s.visual === "derivative") {
      const x = x0, dot = mesh(new THREE.SphereGeometry(.11, 24, 16),
        material("#e7b058", .25, .50));
      const secant = line("#376f82", [point(x, x * x), point(x + 1, (x + 1) ** 2)]);
      const moving = mesh(new THREE.SphereGeometry(.10, 24, 16), material("#589aaa", .35, .10));
      animate = p => {
        const delta = s.stage >= 4 ? 0 : s.stage < 2 ? 1 : mix(1, .005, ease(p / .86));
        const slope = 2 * x + delta;
        secant.visible = moving.visible = s.stage > 0;
        dot.position.copy(point(x, x * x)); moving.position.copy(point(x + delta, (x + delta) ** 2));
        const lo = Math.max(0, x - x * x / slope), hi = Math.min(upper, x + 1.05);
        secant.setPoints([point(lo, x * x + slope * (lo - x)),
          point(hi, x * x + slope * (hi - x))]);
        return {function: "x^2", x, h: delta, secant_slope: slope, tangent_slope: 2 * x};
      };
    } else {
      for (let i = 0; i < 24; i++) things.push(mesh(new THREE.BoxGeometry(1, 1, .44),
        material(i % 2 ? "#577c83" : "#668e8f", .53, .10)));
      animate = p => {
        const n = s.stage === 1 ? 4 + Math.floor(ease(p / .88) * 20) : 12;
        const dx = upper / n;
        things.forEach((bar, i) => {
          bar.visible = i < n; if (!bar.visible) return;
          const x = (i + .5) * dx, value = (i * dx) ** 2;
          bar.scale.set(dx * horizontal * .94, Math.max(.02, value * vertical), 1);
          bar.position.copy(point(x, value / 2));
        });
        return {function: "x^2", upper, rectangles: n, exact_integral: upper ** 3 / 3,
          left_sum: Array.from({length: n}, (_, i) => (i * dx) ** 2 * dx).reduce((a, b) => a + b, 0)};
      };
    }
  } else if (s.visual === "trigonometry") {
    const r = 3;
    line("#a38b67", Array.from({length: 129}, (_, i) => V(Math.cos(i / 128 * Math.PI * 2) * r,
      .24, Math.sin(i / 128 * Math.PI * 2) * r)));
    rod([-3.4, .2, 0], [3.4, .2, 0], .018, "#687f82");
    rod([0, .2, -3.4], [0, .2, 3.4], .018, "#687f82");
    const radius = line("#b16b3d", [V(0, .25, 0), V(r, .25, 0)]);
    const projection = line("#387589", [V(0, .25, 0), V(.01, .25, 0)]);
    const cosine = line("#8e683e", [V(0, .25, 0), V(.01, .25, 0)]);
    const dot = mesh(new THREE.SphereGeometry(.14, 24, 16), material("#d6a058", .25, .5));
    const sinTag = label("sin θ", .60), cosTag = label("cos θ", .60);
    animate = p => {
      const degrees = (s.values[0] || 30) * ease(p / .7), t = degrees * Math.PI / 180;
      const x = Math.cos(t), y = Math.sin(t); dot.position.set(x * r, .3, y * r);
      radius.setPoints([V(0, .25, 0), V(x * r, .25, y * r)]);
      projection.setPoints([V(x * r, .25, 0), V(x * r, .25, Math.max(.001, y * r))]);
      cosine.setPoints([V(0, .26, 0), V(Math.max(.001, x * r), .26, 0)]);
      sinTag.position.set(x * r + .7, .65, y * r / 2);
      cosTag.position.set(x * r / 2, .65, -.6);
      sinTag.visible = cosTag.visible = projection.visible = cosine.visible = s.stage > 0;
      return {degrees, cosine: x, sine: y, identity: x * x + y * y};
    };
  } else if (s.visual === "multiplication_table") {
    const row = s.values[0];
    const tags = [];
    if (s.stage === 1) {
      for (let r = 1; r <= 9; r++) for (let f = 1; f <= r; f++) {
        const at = [(f - 5) * 1.04, .24, (r - 5) * .79];
        const tile = mesh(new THREE.BoxGeometry(.96, .25, .69),
          material(r % 2 ? "#568893" : "#b57c51"), at);
        const tag = label(String(f * r), .48);
        tag.position.set(at[0], .6, at[2]); tags.push({tag, tile, r});
      }
      for (let n = 1; n <= 9; n++) {
        const col = label(String(n), .45), rowTag = label(String(n), .45);
        col.position.set((n - 5) * 1.04, .6, -4.12);
        rowTag.position.set(-5.3, .6, (n - 5) * .79);
      }
      animate = p => {
        const rows = Math.min(9, Math.floor(p / .55 * 9) + 1);
        tags.forEach(({tag, tile, r}) => { tag.visible = tile.visible = r <= rows; });
        return {overview: true, fact_count: 45, visible_facts: rows * (rows + 1) / 2};
      };
    } else {
    for (let i = 0; i < row; i++) for (let j = 0; j < row; j++)
      things.push(mesh(new THREE.BoxGeometry(.56, .30, .56), material(i % 2 ? "#568893" : "#b57c51"),
        [(j - (row - 1) / 2) * .7, .22, (i - (row - 1) / 2) * .7]));
    for (let i = 1; i <= row; i++) {
      const tag = label(`${i} × ${row} = ${i * row}`, .80);
      tag.position.set(0, 1.4, -row * .40); tags.push(tag);
    }
    animate = p => {
      const active = Math.min(row, Math.floor(p * row) + 1);
      things.forEach((cube, i) => { cube.visible = i < active * row; });
      tags.forEach((tag, i) => { tag.visible = i === active - 1; });
      return {row, multiplier: active, visible_units: active * row};
    };
    }
  } else if (s.visual === "bars") {
    const largest = Math.max(...s.values, 1);
    const spacing = Math.min(1.35, 9 / s.values.length);
    s.values.forEach((value, i) => {
      const bar = mesh(new THREE.BoxGeometry(spacing * .68, 1, .85), material(i % 2 ? "#518390" : "#b87d45"));
      bar.position.x = (i - (s.values.length - 1) / 2) * spacing;
      const tag = label(String(value), .65); tag.position.set(bar.position.x, value / largest * 4 + .8, 0);
      things.push(bar);
    });
    animate = p => {
      things.forEach((bar, i) => { const h = Math.max(.01, s.values[i] / largest * 4 * ease(p / .7));
        bar.scale.y = h; bar.position.y = h / 2; });
      return {values: s.values, reveal: ease(p / .7)};
    };
  } else {
    const low = Math.min(...s.values), high = Math.max(...s.values), span = Math.max(1, high - low);
    rod([-4, .25, 0], [4, .25, 0], .035, "#467685");
    [...new Set(s.values)].forEach(value => {
      const x = -4 + 8 * (value - low) / span;
      rod([x, .25, -.14], [x, .25, .14], .016, "#467685");
      const tag = label(String(value), .50); tag.position.set(x, .65, .45);
    });
    const dot = mesh(new THREE.SphereGeometry(.23, 32, 24), material("#bc783c", .32, .4));
    animate = p => { const value = mix(low, high, ease(p / .8)); dot.position.set(-4 + 8 * (value - low) / span, .45, 0);
      return {from: low, to: high, value}; };
  }
  return p => {
    const state = animate(p);
    // An upright function needs a front-oblique view, not an edge-on overhead.
    const graph = ["derivative", "integral", "bars"].includes(s.visual);
    const overview = s.visual === "multiplication_table" && s.stage === 1;
    frameCamera(overview ? "overhead" : graph && cfg.shots[index] === "overhead" ? "section" : cfg.shots[index],
      p, V(0, graph ? 1.5 : .4, 0), overview ? 11.8 : 10.4, "mathematics");
    if (overview) {
      const camera = getCamera();
      camera.position.set(0, 18 * Math.max(1, (16 / 9) / (cfg.width / cfg.height)), 6);
      camera.lookAt(V(0, 0, 0)); camera.updateMatrixWorld();
    }
    return {model: "mathematics", visual: s.visual, ...state, camera: getCamera().position.toArray()};
  };
}
