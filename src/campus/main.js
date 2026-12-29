import * as THREE from 'three';
import { EffectComposer } from 'three/addons/postprocessing/EffectComposer.js';
import { RenderPass } from 'three/addons/postprocessing/RenderPass.js';
import { UnrealBloomPass } from 'three/addons/postprocessing/UnrealBloomPass.js';
import { OutputPass } from 'three/addons/postprocessing/OutputPass.js';
import { CONFIG } from '../config.js';
import { AudioSystem } from '../audio/audio.js';
import { Flashlight } from '../player/flashlight.js';
import { campusLampAnchors } from '../world/localLights.js';
import { ShrineSystem } from '../world/shrine.js';
import { courtyardSound } from '../../maps/khu-a/sound.js';
import { Director } from './horror.js';
import { Grass } from './grass.js';
import { Ground } from './ground.js';
import { Lifts } from './lifts.js';
import { Night } from './night.js';
import { Paths } from './paths.js';
import { PARTS, resolvePlaces } from './places.js';
import { resolveRooms } from './rooms.js';
import { Tour } from './tour.js';
import { Touch } from './touch.js';
import { Walker } from './walker.js';
import { World } from './world.js';

const $ = selector => document.querySelector(selector);
const canvas = $('#scene');

class Hud {
  setPrompt(text) { const node = $('#prompt'); if (node.textContent !== (text ?? '')) node.textContent = text ?? ''; }
  showSubtitle(text, duration = 2800) {
    clearTimeout(this.timer);
    const node = $('#subtitle');
    node.textContent = text;
    node.classList.add('show');
    this.timer = setTimeout(() => node.classList.remove('show'), duration);
  }
  announce(place) {
    const node = $('#place-name');
    node.textContent = place.title;
    node.classList.remove('show');
    void node.offsetWidth;
    node.classList.add('show');
  }
}

start().catch(error => {
  console.error(error);
  $('#loading-text').textContent = 'Không tải được khuôn viên. Hãy mở qua máy chủ của game (npm run dev) rồi tải lại trang.';
  $('#loading').classList.add('failed');
});

async function start() {
  const store = { get: key => { try { return localStorage.getItem(`campus-${key}`); } catch { return null; } }, set: (key, value) => { try { localStorage.setItem(`campus-${key}`, value); } catch { /* trình duyệt chặn lưu trữ */ } } };
  let quality = store.get('quality') === 'nhe' ? 'nhe' : 'dep';
  const renderer = new THREE.WebGLRenderer({ canvas, antialias: false, powerPreference: 'high-performance' });
  renderer.toneMapping = THREE.ACESFilmicToneMapping;
  renderer.shadowMap.enabled = true;
  renderer.shadowMap.type = THREE.PCFSoftShadowMap;
  renderer.info.autoReset = false;
  const scene = new THREE.Scene();
  const camera = new THREE.PerspectiveCamera(64, innerWidth / innerHeight, 0.1, 900);
  scene.add(camera);

  const world = new World(scene, renderer);
  const night = new Night(scene, renderer);
  const ground = new Ground();
  const hud = new Hud();

  // Va chạm, đèn và tuyến đường của mọi khu nhẹ nên tải trước; mô hình tải sau.
  const [datas, routes] = await Promise.all([Promise.all(PARTS.map(name => world.json(name))), world.json('routes')]);
  for (const data of datas) ground.add(data);
  const part = name => datas[PARTS.indexOf(name)];
  const places = resolvePlaces(datas), rooms = resolveRooms(datas);
  const anchors = ['trung-tam', 'khu-e'].flatMap(name => campusLampAnchors(name).map(({ position: p, intensity, range, color }) =>
    [p.x + part(name).offset[0], p.y, p.z + part(name).offset[1], Math.min(intensity, 260), range, color.toString(16).padStart(6, '0')]));
  night.buildLamps([...datas.flatMap(data => data.lamps), ...anchors], ground);
  night.addLandmarks(datas.flatMap(data => data.landmarks));

  const [sx, , sz] = part('khu-b').shrine;
  Object.assign(CONFIG.shrine, { x: sx, z: sz });
  CONFIG.voiceUrl = new URL('../../mieu-tho-audio.wav', import.meta.url).href;
  const audio = new AudioSystem(scene, camera);
  const shrine = new ShrineSystem(scene, { shrineFront: new THREE.Vector3(0, 0, -1), shadowPath: { xFrom: sx - 3.8, xTo: sx + 4.8, z: sz + 2.3 } }, audio, hud);
  const flashlight = new Flashlight(camera);
  // Trong nhà tường trắng ở rất gần: giảm nhanh vừa phải để không cháy sáng, cách 10 m vẫn sáng như ba bản đồ riêng.
  flashlight.base *= 10 ** (0.7 - flashlight.spot.decay);
  flashlight.spot.decay = 0.7;
  // Giữ cờ đổ bóng cố định để bấm F lần đầu không phải biên dịch lại shader.
  flashlight.spot.castShadow = true;
  const echoes = new THREE.Group();
  for (const { type, position, half } of part('khu-a').sounds) {
    const node = new THREE.Object3D();
    node.position.fromArray(position);
    node.scale.fromArray(half);
    node.userData.zoneSound = type;
    echoes.add(node);
  }
  scene.add(echoes);
  echoes.updateMatrixWorld(true);
  const corridor = courtyardSound(camera, echoes);

  const walker = new Walker(camera, ground, { onStep: running => audio.footstep(running), onLand: () => audio.footstep(true), onStand: () => touch.stand() });
  const touch = new Touch({ scene, camera, walker, hud, audio, places: datas });
  const lifts = new Lifts({ scene, camera, walker, hud, audio, datas, onArrive: title => { hud.announce({ title }); world.cull(camera.position, false, true, camera); } });
  const director = new Director({ scene, camera, night, audio, hud, walker, ground });
  const paths = new Paths(ground, datas.flatMap(data => data.paved ?? []), datas.flatMap(data => data.passes ?? []));

  // ---------- Hậu kỳ và chất lượng ----------

  const target = new THREE.WebGLRenderTarget(4, 4, { type: THREE.HalfFloatType, samples: 2 });
  const composer = new EffectComposer(renderer, target);
  const pass = new RenderPass(scene, camera);
  const bloom = new UnrealBloomPass(new THREE.Vector2(4, 4), 0.34, 0.55, 0.9);
  composer.addPass(pass);
  composer.addPass(bloom);
  composer.addPass(new OutputPass());
  let scale = 1, slow = 0;

  function resize() {
    camera.aspect = innerWidth / innerHeight;
    camera.updateProjectionMatrix();
    const cap = quality === 'dep' ? CONFIG.render.maxPixels : 1280 * 720;
    const ratio = Math.min(devicePixelRatio || 1, quality === 'dep' ? CONFIG.render.maxPixelRatio : 1, Math.sqrt(cap / (innerWidth * innerHeight))) * scale;
    renderer.setPixelRatio(ratio);
    renderer.setSize(innerWidth, innerHeight, false);
    composer.setPixelRatio(ratio);
    composer.setSize(innerWidth, innerHeight);
    night.glowUniforms.scale.value = innerHeight * ratio / (2 * Math.tan(THREE.MathUtils.degToRad(camera.fov / 2)));
    tour.resize();
  }

  function setQuality(value) {
    quality = value;
    store.set('quality', value);
    scale = 1;
    bloom.enabled = value === 'dep';
    night.setShadowSize(value === 'dep' ? 2048 : 1024);
    $('#quality').textContent = value === 'dep' ? 'Đồ họa: Đẹp' : 'Đồ họa: Nhẹ';
    resize();
  }

  // ---------- Âm thanh ----------

  let muted = store.get('muted') === '1';
  const volume = () => audio.listener.setMasterVolume(muted ? 0 : tour.mode === 'aerial' ? 0.35 : 1);
  function wake() {
    audio.init().then(volume).catch(error => console.warn('[âm thanh]', error));
    corridor.start();
  }
  addEventListener('pointerdown', wake, { once: true });
  addEventListener('keydown', wake, { once: true });

  // ---------- Chuyển chế độ ----------

  const tour = new Tour({
    scene, camera, canvas, places, rooms, routes, ground, paths, walker, night,
    onMode(mode) {
      const aerial = mode === 'aerial';
      if (aerial) { touch.stand(); lifts.close(); }
      for (const light of [flashlight.spot, flashlight.fill]) light.visible = true;
      shrine.smoke.visible = shrine.smoke.visible && !aerial;
      if (aerial) { corridor.pause(); director.reset(); hud.setPrompt(''); audio.stopVoice(); shrine.voiceNear = false; } else corridor.enter();
      world.cull(aerial ? tour.air.position : camera.position, aerial, true, aerial ? tour.air : camera);
      volume();
    },
    onTap(x, y) {
      const ray = new THREE.Vector3(x / innerWidth * 2 - 1, 1 - y / innerHeight * 2, 0.5).unproject(camera).sub(camera.position).normalize();
      act(touch.seat ? null : touch.aim(ray));
    },
    onArrive(place, onFoot = false) { if (onFoot) hud.announce(place); history.replaceState(null, '', `?view=${place.key}`); },
    onLock() {
      wake();
      const request = canvas.requestPointerLock();
      request?.catch?.(() => hud.showSubtitle('Trình duyệt chưa khóa được chuột. Vẫn đi được bằng WASD, giữ chuột để nhìn quanh.', 4200));
    },
  });

  document.addEventListener('pointerlockchange', () => {
    const locked = document.pointerLockElement === canvas;
    document.body.classList.toggle('locked', locked);
    walker.keys.clear();
    if (!locked && tour.mode === 'ground') $('#walk').focus({ preventScroll: true });
  });
  document.addEventListener('mousemove', event => {
    if (document.pointerLockElement === canvas && !tour.motion) walker.look(event.movementX * 0.0021, event.movementY * 0.0021);
  });

  /** Phím E, hoặc bấm chuột: thang máy trước, rồi miếu, rồi ghế và đồ vật. */
  function act(item) {
    if (tour.mode !== 'ground' || tour.motion || lifts.busy || lifts.open) return;
    if (touch.seat) { touch.interact(); return; }
    if (lifts.near && lifts.call()) return;
    if (shrine.tryInteract()) return;
    touch.interact(item);
  }
  document.addEventListener('mousedown', event => { if (event.button === 0 && document.pointerLockElement === canvas) act(); });

  function toggleTorch() {
    const on = flashlight.toggle();
    flashlight.spot.castShadow = true;
    $('#torch').setAttribute('aria-pressed', String(on));
    $('#torch-state').textContent = on ? 'Bật' : 'Tắt';
  }
  function toggleMap() { const map = $('#minimap'); map.hidden = !map.hidden; $('#toggle-map').setAttribute('aria-pressed', String(!map.hidden)); }
  addEventListener('keydown', event => {
    if (event.repeat || event.ctrlKey || event.metaKey || event.altKey || /INPUT|TEXTAREA|SELECT/.test(event.target.tagName) || tour.mode !== 'ground' || tour.motion) return;
    if (event.code === 'KeyF') toggleTorch();
    if (event.code === 'KeyE') act();
    if (event.code === 'KeyN') toggleMap();
  });
  $('#torch').addEventListener('click', () => { if (tour.mode === 'ground') toggleTorch(); });
  $('#toggle-map').addEventListener('click', toggleMap);
  $('#quality').addEventListener('click', () => { setQuality(quality === 'dep' ? 'nhe' : 'dep'); tour.dirty = true; });
  const showSound = () => { $('#sound').textContent = muted ? 'Âm thanh: Tắt' : 'Âm thanh: Bật'; $('#sound').setAttribute('aria-pressed', String(!muted)); };
  $('#sound').addEventListener('click', () => { muted = !muted; store.set('muted', muted ? '1' : '0'); volume(); showSound(); });
  const showScare = () => { $('#scare').textContent = director.enabled ? 'Sự kiện ma: Bật' : 'Sự kiện ma: Tắt'; $('#scare').setAttribute('aria-pressed', String(director.enabled)); };
  director.enabled = store.get('scare') !== '0';
  $('#scare').addEventListener('click', () => { director.enabled = !director.enabled; store.set('scare', director.enabled ? '1' : '0'); if (!director.enabled) director.reset(); showScare(); });
  showSound(); showScare();
  addEventListener('resize', resize);
  setQuality(quality);
  canvas.addEventListener('webglcontextlost', event => { event.preventDefault(); hud.showSubtitle('Trình duyệt vừa thu hồi bộ nhớ đồ họa. Hãy tải lại trang.', 60000); });

  // ---------- Tải mô hình ----------

  const names = ['mau', ...PARTS];
  const sizes = await world.json('kich-thuoc').catch(() => ({}));
  const total = names.reduce((sum, name) => sum + (sizes[name] ?? 1), 0), done = {};
  const progress = () => {
    const share = Math.min(1, names.reduce((sum, name) => sum + Math.min(sizes[name] ?? 1, done[name] ?? 0), 0) / total);
    $('#bar').style.transform = `scaleX(${share})`;
    $('#loading-text').textContent = `Đang mở khuôn viên… ${Math.round(share * 100)}%`;
  };
  const queue = [...names];
  const compile = () => renderer.compileAsync(scene, camera, scene).catch(() => {});
  await Promise.all([0, 1, 2].map(async () => {
    while (queue.length) {
      const name = queue.shift();
      await world.load(name, loaded => { done[name] = loaded; progress(); });
      done[name] = sizes[name] ?? 1;
      progress();
    }
  }));
  world.place(datas);
  const grass = new Grass(scene, renderer, world);
  await compile();
  // Đưa sẵn ảnh bề mặt lên bộ nhớ đồ họa để lúc rẽ vào khu mới không khựng.
  for (const material of world.materials) for (const key of ['map', 'normalMap', 'roughnessMap', 'emissiveMap', 'alphaMap']) if (material[key]?.image) renderer.initTexture(material[key]);
  $('#loading').hidden = true;
  resize();
  tour.start(new URL(location.href).searchParams.get('view'));

  // ---------- Vòng lặp ----------

  const clock = new THREE.Clock();
  let elapsed = 0;
  function frame(dt) {
    elapsed += dt;
    world.wind.value += dt;
    tour.update(dt);
    const view = tour.view, aerial = view === tour.air;
    if (aerial && !tour.motion && !tour.dirty) return false;
    if (tour.mode === 'ground' && !tour.motion) {
      const riding = lifts.update(dt);
      if (!riding) walker.update(dt);
      if (!lifts.busy) corridor.move(camera.position);
      shrine.update(dt, camera.position, elapsed);
      if (!riding) director.update(dt);
      if (riding) hud.setPrompt('');
      else if (!shrine.near) hud.setPrompt(lifts.prompt() ?? touch.prompt());
      if (flashlight.on) { camera.updateMatrixWorld(); flashlight.update(dt); }
    }
    night.update(dt, view.position);
    if (night.aerial) night.moveShadow(new THREE.Vector3(-32, 0, -140));
    world.cull(view.position, aerial, false, view);
    grass.update(view.position, !aerial && quality === 'dep' && view.position.y > 0.5);
    pass.camera = view;
    renderer.info.reset();
    composer.render(dt);
    tour.dirty = false;
    return true;
  }
  renderer.setAnimationLoop(() => {
    const raw = clock.getDelta();
    const drawn = frame(Math.min(raw, 0.05));
    // Máy yếu: hạ dần độ phân giải thay vì để khung hình giật. Bỏ qua các khựng lẻ dài hơn 0,25 giây.
    if (drawn && raw < 0.25 && tour.mode === 'ground' && !tour.motion && document.visibilityState === 'visible') {
      slow = raw > 0.0215 ? slow + raw : Math.max(0, slow - raw * 1.5);
      if (slow > 2.5 && scale > 0.6) { scale = Math.max(0.6, scale * 0.9); slow = 0; resize(); }
    }
  });
  window.__campus = { THREE, grass, scene, camera, renderer, composer, tour, walker, touch, lifts, world, night, ground, paths, places, flashlight, shrine, director, audio, corridor, frame, setQuality, get scale() { return scale; } };
}
