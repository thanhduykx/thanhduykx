// Copyright (c) Thanh Duy-Steve Author (@thanhduykx) - original contributions. https://github.com/thanhduykx
// Renders one seamless loop of the garden and posts every frame to render.py.
import * as THREE from 'three';

const W = 1200, H = 680, TAU = Math.PI * 2;
const PLOT = 4.2, GAP_X = 0.95, ROW_Z = 4.3, ROW_RISE = 3.4;
const FONT = '"Segoe UI", Helvetica, Arial, sans-serif';

// Foliage by month: species plus a small palette, January to December.
const SEASONS = [
  ['pine', ['#3f8f7a', '#4ba58c', '#5cbb9f']], ['blossom', ['#f59ac0', '#f8b4d0', '#fcd0e1']],
  ['blossom', ['#ee7fae', '#f59ac0', '#f9bdd6']], ['round', ['#8ccf52', '#a3dc68', '#bce985']],
  ['round', ['#5fbf5a', '#78cf6c', '#95de86']], ['round', ['#3fae62', '#55c074', '#74d08c']],
  ['pine', ['#2f9c74', '#3fb486', '#58c99b']], ['round', ['#2fa58e', '#45bba3', '#66cfb9']],
  ['round', ['#e9b93a', '#f3ca55', '#f9dc82']], ['round', ['#ef8e3c', '#f5a457', '#f9bd7d']],
  ['round', ['#df5b45', '#ea745a', '#f29277']], ['pine', ['#5b8fc9', '#74a5da', '#93bdea']],
];

function random(seed) {
  return () => {
    seed = (seed + 0x6d2b79f5) | 0;
    let t = Math.imul(seed ^ (seed >>> 15), 1 | seed);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

const materials = new Map();
function mat(color) {
  if (!materials.has(color)) {
    materials.set(color, new THREE.MeshStandardMaterial({ color, flatShading: true, roughness: 0.85 }));
  }
  return materials.get(color);
}

function mesh(geometry, color, x = 0, y = 0, z = 0) {
  const m = new THREE.Mesh(geometry, mat(color));
  m.position.set(x, y, z);
  m.castShadow = m.receiveShadow = true;
  return m;
}

// Push vertices around; shared corners move together so no cracks open.
function roughen(geometry, amount, rng) {
  const p = geometry.attributes.position, moved = new Map();
  for (let i = 0; i < p.count; i++) {
    const key = [p.getX(i), p.getY(i), p.getZ(i)].map(v => v.toFixed(3)).join();
    if (!moved.has(key)) moved.set(key, [0, 1, 2].map(() => (rng() - 0.5) * amount));
    const [dx, dy, dz] = moved.get(key);
    p.setXYZ(i, p.getX(i) + dx, p.getY(i) + dy, p.getZ(i) + dz);
  }
  geometry.computeVertexNormals();
  return geometry;
}

function tree(species, palette, rng) {
  const g = new THREE.Group();
  const pick = () => palette[Math.floor(rng() * palette.length)];
  if (species === 'pine') {
    g.add(mesh(new THREE.CylinderGeometry(0.1, 0.15, 0.6, 6), '#7a5540', 0, 0.3, 0));
    for (let i = 0; i < 4; i++) {
      const cone = mesh(roughen(new THREE.ConeGeometry(0.82 - i * 0.17, 0.85, 8), 0.07, rng), palette[Math.min(i, 2)], 0, 0.85 + i * 0.45, 0);
      cone.rotation.y = rng() * TAU;
      g.add(cone);
    }
    return g;
  }
  const bark = species === 'blossom' ? '#6b4a45' : '#8a6246';
  g.add(mesh(new THREE.CylinderGeometry(0.09, 0.17, 1.15, 6), bark, 0, 0.57, 0));
  const branch = mesh(new THREE.CylinderGeometry(0.04, 0.07, 0.6, 5), bark, 0.2, 1.0, 0);
  branch.rotation.z = -0.8;
  g.add(branch);
  const blobs = [[0, 1.75, 0, 0.68], [0.45, 1.45, 0.12, 0.46], [-0.42, 1.48, -0.1, 0.48], [0.05, 1.42, 0.42, 0.42], [-0.1, 2.15, 0.02, 0.42]];
  for (const [x, y, z, r] of blobs) {
    g.add(mesh(roughen(new THREE.IcosahedronGeometry(r, 1), r * 0.22, rng), pick(), x, y, z));
  }
  return g;
}

function sprout() {
  const g = new THREE.Group();
  g.add(mesh(new THREE.CylinderGeometry(0.02, 0.03, 0.25, 5), '#6fae5a', 0, 0.12, 0));
  for (const side of [-1, 1]) {
    const leaf = mesh(new THREE.SphereGeometry(0.1, 6, 4), '#9be07a', side * 0.09, 0.27, 0);
    leaf.scale.set(1.2, 0.4, 0.7);
    leaf.rotation.z = side * 0.5;
    g.add(leaf);
  }
  return g;
}

function island(month, peak, index) {
  const rng = random(1000 + month.month * 97), g = new THREE.Group(), swaying = [];
  const slab = (w, h, y, color) => g.add(mesh(new THREE.BoxGeometry(w, h, w), color, 0, y, 0));
  slab(PLOT, 0.34, -0.17, '#7cc46a');
  slab(PLOT * 0.97, 0.4, -0.54, '#a8754f');
  const rock = mesh(roughen(new THREE.CylinderGeometry(PLOT * 0.66, PLOT * 0.2, 1.15, 4, 2), 0.35, rng), '#77604f', 0, -1.28, 0);
  rock.rotation.y = Math.PI / 4;
  g.add(rock);

  const [species, palette] = SEASONS[month.month - 1];
  const spots = [[-0.75, -1.3], [1.45, -1.2], [-1.45, 0.75], [0.6, 1.05]];
  month.weeks.forEach((count, i) => {
    const plant = count ? tree(species, palette, rng) : sprout();
    const [x, z] = spots[i];
    plant.position.set(x, 0, z);
    plant.rotation.y = rng() * TAU;
    if (count) plant.scale.setScalar(0.42 + 1.0 * Math.sqrt(count / peak));
    g.add(plant);
    swaying.push([plant, rng() * TAU]);
  });
  for (let i = 0; i < 16; i++) {
    const x = (rng() - 0.5) * PLOT * 0.9, z = (rng() - 0.5) * PLOT * 0.9, kind = rng();
    if (kind < 0.55) g.add(mesh(new THREE.ConeGeometry(0.05, 0.2, 4), '#9bdc7e', x, 0.1, z));
    else if (kind < 0.85) {
      g.add(mesh(new THREE.CylinderGeometry(0.012, 0.012, 0.18, 4), '#5d9c4c', x, 0.09, z));
      g.add(mesh(new THREE.IcosahedronGeometry(0.065, 0), ['#fff3c4', '#ffd1e3', '#ffffff'][i % 3], x, 0.21, z));
    } else g.add(mesh(new THREE.IcosahedronGeometry(0.13, 0), '#b9b4ad', x, 0.05, z));
  }
  const column = index % 6, back = index < 6;
  g.userData = {
    swaying, phase: rng() * TAU, y: back ? ROW_RISE : 0,
    label: new THREE.Vector3(0, -0.42, PLOT / 2 + 0.05), month,
  };
  g.position.set((column - 2.5) * (PLOT + GAP_X), g.userData.y, back ? -ROW_Z : ROW_Z);
  return g;
}

function cloud(x, y, z, scale) {
  const g = new THREE.Group(), material = new THREE.MeshStandardMaterial({ color: '#dfeaf5', flatShading: true, roughness: 1 });
  for (const [dx, dy, r] of [[-0.8, 0, 0.5], [-0.15, 0.18, 0.7], [0.6, 0.05, 0.55], [1.1, -0.05, 0.35]]) {
    const puff = new THREE.Mesh(new THREE.IcosahedronGeometry(r, 1), material);
    puff.position.set(dx, dy, 0);
    g.add(puff);
  }
  g.position.set(x, y, z);
  g.scale.setScalar(scale);
  return g;
}

function sky() {
  const c = document.createElement('canvas');
  c.width = 16; c.height = 512;
  const ctx = c.getContext('2d'), grad = ctx.createLinearGradient(0, 0, 0, 512);
  [[0, '#0e1b33'], [0.55, '#1d3f5c'], [1, '#2f6670']].forEach(([s, v]) => grad.addColorStop(s, v));
  ctx.fillStyle = grad;
  ctx.fillRect(0, 0, 16, 512);
  const texture = new THREE.CanvasTexture(c);
  texture.colorSpace = THREE.SRGBColorSpace;
  return texture;
}

function drawLabel(ctx, x, y, { label, total }, best) {
  ctx.font = `700 21px ${FONT}`;
  const nameWidth = ctx.measureText(label).width;
  ctx.font = `600 20px ${FONT}`;
  const count = total.toLocaleString('en-US'), width = nameWidth + ctx.measureText(count).width + 34;
  ctx.fillStyle = best ? '#ffd166' : 'rgba(9,18,32,.86)';
  ctx.beginPath();
  ctx.roundRect(x - width / 2, y - 17, width, 34, 17);
  ctx.fill();
  ctx.textBaseline = 'middle';
  ctx.textAlign = 'left';
  ctx.font = `700 21px ${FONT}`;
  ctx.fillStyle = best ? '#1b2436' : '#ffffff';
  ctx.fillText(label, x - width / 2 + 13, y + 1);
  ctx.font = `600 20px ${FONT}`;
  ctx.fillStyle = best ? '#1b2436' : '#9ff0b5';
  ctx.fillText(count, x - width / 2 + 21 + nameWidth, y + 1);
}

// Local requests occasionally drop on Windows, and re-posting is harmless.
async function post(path, body) {
  for (let attempt = 1; ; attempt++) {
    try {
      const response = await fetch(path, { method: 'POST', body });
      if (response.ok) return;
      throw new Error(`${path}: HTTP ${response.status}`);
    } catch (error) {
      if (attempt === 5) throw error;
      await new Promise(resolve => setTimeout(resolve, 200 * attempt));
    }
  }
}

async function main() {
  const data = await (await fetch('./data.json')).json();
  const renderer = new THREE.WebGLRenderer({ antialias: true, preserveDrawingBuffer: true });
  renderer.setPixelRatio(2);
  renderer.setSize(W, H);
  renderer.shadowMap.enabled = true;
  renderer.shadowMap.type = THREE.PCFSoftShadowMap;
  renderer.toneMapping = THREE.ACESFilmicToneMapping;
  renderer.toneMappingExposure = 1.15;

  const scene = new THREE.Scene();
  scene.background = sky();
  scene.add(new THREE.HemisphereLight('#cfe8ff', '#4a6b58', 1.7));
  const sun = new THREE.DirectionalLight('#ffe3b3', 3.2);
  sun.position.set(-14, 20, 12);
  sun.castShadow = true;
  sun.shadow.mapSize.set(4096, 4096);
  Object.assign(sun.shadow.camera, { left: -20, right: 20, top: 16, bottom: -16, near: 1, far: 60 });
  sun.shadow.bias = -0.0006;
  sun.shadow.normalBias = 0.03;
  scene.add(sun);

  const peak = Math.max(1, ...data.months.flatMap(m => m.weeks));
  const best = data.months.reduce((a, b) => (b.total > a.total ? b : a));
  const islands = data.months.map((m, i) => island(m, peak, i));
  scene.add(...islands);

  const home = islands[data.months.indexOf(best)];
  const rainCloud = cloud(0, 4.5, 0, 0.95);
  home.add(rainCloud);
  const rng = random(7), drops = [];
  const dropMaterial = new THREE.MeshBasicMaterial({ color: '#9fdcff', transparent: true, opacity: 0.75 });
  for (let i = 0; i < 46; i++) {
    const drop = new THREE.Mesh(new THREE.CylinderGeometry(0.018, 0.018, 0.34, 4), dropMaterial);
    drop.position.set((rng() - 0.45) * 2.2, 0, (rng() - 0.5) * 1.3);
    home.add(drop);
    drops.push([drop, rng()]);
  }
  const drifting = [cloud(1.5, 9.0, -10, 0.8), cloud(8.5, 11.4, -12, 1.0), cloud(15, 8.8, -10, 0.8)];
  scene.add(...drifting);

  const camera = new THREE.PerspectiveCamera(20, W / H, 1, 200);
  const out = document.getElementById('out');
  out.width = W; out.height = H;
  const ctx = out.getContext('2d'), v = new THREE.Vector3();
  ctx.imageSmoothingQuality = 'high';

  for (let f = 0; f < data.frames; f++) {
    const t = f / data.frames, wave = phase => Math.sin(TAU * t + phase);
    const azimuth = 0.17 + 0.1 * wave(0), distance = 59, elevation = 0.47;
    camera.position.set(Math.sin(azimuth) * Math.cos(elevation) * distance, Math.sin(elevation) * distance, Math.cos(azimuth) * Math.cos(elevation) * distance);
    camera.lookAt(0, 2.6, 0);
    for (const g of islands) {
      g.position.y = g.userData.y + 0.12 * wave(g.userData.phase);
      for (const [plant, phase] of g.userData.swaying) plant.rotation.z = 0.035 * wave(phase);
    }
    drops.forEach(([drop, offset]) => { drop.position.y = 4.2 - ((t * 4 + offset) % 1) * 4.1; });
    drifting.forEach((c, i) => { c.position.x += 0.02 * Math.cos(TAU * t + i); });
    scene.updateMatrixWorld(true);
    camera.updateMatrixWorld(true);
    renderer.render(scene, camera);

    ctx.drawImage(renderer.domElement, 0, 0, W, H);
    for (const g of islands) {
      v.copy(g.userData.label).applyMatrix4(g.matrixWorld).project(camera);
      drawLabel(ctx, (v.x + 1) / 2 * W, (1 - v.y) / 2 * H, g.userData.month, g.userData.month === best);
    }
    ctx.textAlign = 'left';
    ctx.textBaseline = 'alphabetic';
    ctx.fillStyle = '#ffffff';
    ctx.font = `700 38px ${FONT}`;
    ctx.fillText(data.title, 36, 56);
    ctx.fillStyle = '#b9d6e2';
    ctx.font = `500 21px ${FONT}`;
    ctx.fillText(data.subtitle, 36, 84);
    const blob = await new Promise(resolve => out.toBlob(resolve, 'image/png'));
    await post(`./frame/${f}`, blob);
  }
}

main().then(() => post('./done', ''), error => post('./done', String(error.stack || error)));
