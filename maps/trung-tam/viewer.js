import * as THREE from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { PointerLockControls } from 'three/addons/controls/PointerLockControls.js';
import { CampusTour } from '../../src/tour/campusTour.js';
import { createEnvironment } from '../../src/world/environment.js';
import { createLocalLighting, campusLampAnchors } from '../../src/world/localLights.js';
import { Flashlight } from '../../src/player/flashlight.js';
import { CONFIG } from '../../src/config.js';

const canvas = document.querySelector('#scene');
const menu = document.querySelector('#menu');
const notice = document.querySelector('#notice');
const enter = document.querySelector('#enter');
const viewpointButtons = [...document.querySelectorAll('[data-view]')];

try {
  await start();
} catch (error) {
  console.error(error);
  enter.textContent = 'Không tải được';
  notice.textContent = 'Hãy mở bản đồ qua máy chủ của game (npm run dev).';
}

async function start() {
  const isZoneA = document.body.classList.contains('zone-a');
  const night = isZoneA && canvas.dataset.lighting === 'night' ? await import('../khu-a/night.js') : null;
  const renderer = new THREE.WebGLRenderer({ canvas, antialias: true });
  renderer.toneMapping = THREE.ACESFilmicToneMapping;
  renderer.toneMappingExposure = isZoneA ? 1.09 : 1.05;
  renderer.shadowMap.enabled = true;
  renderer.shadowMap.type = THREE.PCFSoftShadowMap;
  renderer.shadowMap.autoUpdate = Boolean(night) || !isZoneA;

  const scene = new THREE.Scene();
  const camera = new THREE.PerspectiveCamera(62, innerWidth / innerHeight, 0.08, 290);
  scene.add(camera);
  const mapId = document.body.classList.contains('zone-e') ? 'khu-e' : 'trung-tam';
  const environment = isZoneA ? null : createEnvironment(scene, mapId);
  const flashlight = !isZoneA || night ? new Flashlight(camera) : null;
  const torchHUD = document.createElement('p');
  if (flashlight) {
    torchHUD.className = 'campus-torch';
    torchHUD.textContent = 'ĐÈN PIN TẮT [F]';
    document.body.append(torchHUD);
  }
  const controls = new PointerLockControls(camera, canvas);
  controls.minPolarAngle = 0.12;
  controls.maxPolarAngle = Math.PI - 0.10;
  const model = await new GLTFLoader().loadAsync(canvas.dataset.model, (event) => {
    if (event.total > 0) enter.textContent = `Đang tải… ${Math.min(99, Math.round(100 * event.loaded / event.total))}%`;
  });

  const { colliders, floors, views, limits, lamps, landmarkLights } = prepareCampus(scene, model.scene, renderer, isZoneA);

  // Reserve two of the six night lights for the illuminated rooftop sign.
  const updateLighting = isZoneA
    ? (night ? night.detailNight(scene, model.scene)
      : trackShadowArea(createDayLighting(scene, renderer), renderer, camera))
    : createLocalLighting(scene, [...lamps, ...campusLampAnchors(mapId)],
      CONFIG.render.localLightCount - landmarkLights.length);
  if (night) night.lightNight(scene);
  const sound = canvas.dataset.sound === 'khu-a'
    ? (await import('../khu-a/sound.js')).courtyardSound(camera, model.scene) : null;
  const keys = new Set();
  const clock = new THREE.Clock();
  const eyeHeight = 1.69;
  const radius = 0.32;
  const forward = new THREE.Vector3(), right = new THREE.Vector3(), move = new THREE.Vector3();
  const up = new THREE.Vector3(0, 1, 0);
  let needsRender = true;
  let tour = null;

  const layered = canvas.dataset.layeredFloors === 'true';
  let footHeight = 0;

  function floorHeight(x, z) {
    let highestReachable = 0;
    for (const floor of floors) {
      if (x < floor.minX || x > floor.maxX || z < floor.minZ || z > floor.maxZ) continue;
      const across = floor.axis === 'x';
      const distance = across ? x - floor.minX : floor.maxZ - z;
      const span = across ? floor.maxX - floor.minX : floor.maxZ - floor.minZ;
      const height = THREE.MathUtils.lerp(floor.start, floor.end, distance / span);
      if (!layered) return height;
      if (height <= footHeight + .28) highestReachable = Math.max(highestReachable, height);
    }
    return highestReachable;
  }

  function gapTo(area, x, z) {
    const dx = x - THREE.MathUtils.clamp(x, area.minX, area.maxX);
    const dz = z - THREE.MathUtils.clamp(z, area.minZ, area.maxZ);
    return dx * dx + dz * dz;
  }

  function blocked(x, z) {
    if (layered && footHeight - floorHeight(x, z) > .30) return true;
    return colliders.some((area) => {
      if (layered && (footHeight >= area.top || footHeight + eyeHeight < area.bottom)) return false;
      const gap = gapTo(area, x, z);
      // Đang lỡ chạm sẵn (điểm đứng sát tường) thì vẫn cho bước ra xa hoặc men theo tường.
      return gap < radius * radius && gap < gapTo(area, camera.position.x, camera.position.z) - 1e-9;
    });
  }

  function goTo(viewKey) {
    const view = views.get(viewKey);
    if (!view) return;
    camera.position.copy(view.position);
    footHeight = camera.position.y - eyeHeight;
    camera.rotation.set(view.pitch, view.yaw, 0, 'YXZ');
    for (const button of viewpointButtons) button.setAttribute('aria-pressed', String(button.dataset.view === viewKey));
    updateLighting(camera.position);
    needsRender = true;
  }

  function resize() {
    camera.aspect = innerWidth / innerHeight;
    camera.updateProjectionMatrix();
    renderer.setPixelRatio(Math.min(devicePixelRatio || 1, CONFIG.render.maxPixelRatio, Math.sqrt(CONFIG.render.maxPixels / (innerWidth * innerHeight))));
    renderer.setSize(innerWidth, innerHeight, false);
    needsRender = true;
  }

  const movementKeys = new Set(['KeyW', 'KeyA', 'KeyS', 'KeyD', 'ArrowUp', 'ArrowDown',
    'ArrowLeft', 'ArrowRight', 'ShiftLeft', 'ShiftRight']);
  window.addEventListener('resize', resize);
  window.addEventListener('blur', () => keys.clear());
  window.addEventListener('keydown', (event) => {
    if (!controls.isLocked) return;
    if (event.code === 'Escape') controls.unlock();
    if (flashlight && event.code === 'KeyF' && !event.repeat) {
      event.preventDefault();
      const on = flashlight.toggle();
      torchHUD.textContent = `ĐÈN PIN ${on ? 'BẬT' : 'TẮT'} [F]`;
      if (isZoneA) renderer.shadowMap.needsUpdate = true;
      needsRender = true;
    }
    if (!movementKeys.has(event.code)) return;
    event.preventDefault();
    keys.add(event.code);
  });
  window.addEventListener('keyup', (event) => keys.delete(event.code));
  controls.addEventListener('change', () => { needsRender = true; });
  controls.addEventListener('lock', () => {
    sound?.enter();
    needsRender = true;
    notice.textContent = '';
    menu.hidden = true;
    if (tour) tour.setWalking(true);
    else document.body.classList.add('tour-walking');
  });
  controls.addEventListener('unlock', () => {
    sound?.pause();
    keys.clear();
    menu.hidden = Boolean(tour?.active);
    if (tour) tour.setWalking(false);
    else document.body.classList.remove('tour-walking');
    enter.textContent = 'Tiếp tục';
    if (!menu.hidden) enter.focus();
  });
  document.addEventListener('pointerlockerror', () => {
    notice.textContent = 'Trình duyệt chưa khóa được chuột. Bấm nút vào bản đồ để thử lại.';
  });
  enter.addEventListener('click', () => {
    if (tour?.active) return;
    sound?.start();
    controls.lock();
  });
  for (const button of viewpointButtons) {
    button.disabled = !views.has(button.dataset.view);
    button.addEventListener('click', () => {
      if (tour) tour.visit(button.dataset.view);
      else goTo(button.dataset.view);
    });
  }

  resize();
  goTo(canvas.dataset.startView);
  if (isZoneA) goTo(new URL(location.href).searchParams.get('view'));
  enter.textContent = 'Đi bộ';
  enter.disabled = false;
  if (!isZoneA) {
    tour = new CampusTour({
      mapId,
      scene, camera, canvas, views,
      onVisit: point => {
        keys.clear();
        camera.position.copy(point.position);
        camera.rotation.set(point.pitch, point.yaw, 0, 'YXZ');
        for (const button of viewpointButtons) button.setAttribute('aria-pressed', String(button.dataset.view === point.key));
        document.querySelector('.menu-panel h1').textContent = point.title;
        document.querySelector('.map-description').textContent = point.detail;
        enter.textContent = 'Đi bộ từ đây';
        updateLighting(camera.position);
      },
      onMode: active => {
        environment.setOverview(active);
        flashlight.spot.visible = !active;
        flashlight.fill.visible = !active;
        keys.clear();
        menu.hidden = active;
        updateLighting(camera.position, !active);
      },
      onInvalidate: () => { needsRender = true; },
    });
    updateLighting(camera.position, !tour.active);
  }
  // Inspection hooks for route/collision checks in the local browser.
  window.__campus = { scene, camera, renderer, controls, tour, views, colliders, floors, limits, blocked, flashlight, environment, landmarkLights };

  renderer.setAnimationLoop(() => {
    const dt = Math.min(clock.getDelta(), .045);
    if (controls.isLocked && keys.size > 0) {
      camera.getWorldDirection(forward);
      forward.y = 0;
      forward.normalize();
      right.crossVectors(forward, up);
      move.set(0, 0, 0);
      if (keys.has('KeyW') || keys.has('ArrowUp')) move.add(forward);
      if (keys.has('KeyS') || keys.has('ArrowDown')) move.sub(forward);
      if (keys.has('KeyD') || keys.has('ArrowRight')) move.add(right);
      if (keys.has('KeyA') || keys.has('ArrowLeft')) move.sub(right);
      const running = keys.has('ShiftLeft') || keys.has('ShiftRight');
      move.normalize().multiplyScalar(dt * (running ? 7.7 : 4.5));
      // A sprint frame can cover two risers. Resolve one tread at a time.
      const substeps = layered ? Math.max(1, Math.ceil(move.length() / .15)) : 1;
      for (let step = 0; step < substeps; step++) {
        const nextX = THREE.MathUtils.clamp(camera.position.x + move.x / substeps, limits.minX, limits.maxX);
        const nextZ = THREE.MathUtils.clamp(camera.position.z + move.z / substeps, limits.minZ, limits.maxZ);
        if (!blocked(nextX, camera.position.z)) camera.position.x = nextX;
        if (!blocked(camera.position.x, nextZ)) camera.position.z = nextZ;
        if (layered) footHeight = floorHeight(camera.position.x, camera.position.z);
      }
      sound?.move(camera.position);
      updateLighting(camera.position);
      needsRender = true;
    }
    if (controls.isLocked) {
      footHeight = floorHeight(camera.position.x, camera.position.z);
      const target = eyeHeight + footHeight;
      if (Math.abs(camera.position.y - target) > .001) {
        camera.position.y = THREE.MathUtils.damp(camera.position.y, target, 15, dt);
        needsRender = true;
      }
    }
    if (!tour?.active && flashlight?.on && (!isZoneA || controls.isLocked)) {
      const previous = flashlight.spot.intensity;
      camera.updateMatrixWorld();
      flashlight.update(dt);
      if (isZoneA && flashlight.spot.shadow.needsUpdate) {
        renderer.shadowMap.needsUpdate = true;
        needsRender = true;
      }
      if (!isZoneA || flashlight.spot.intensity !== previous) needsRender = true;
    }
    if (needsRender) {
      tour?.update();
      renderer.render(scene, tour?.active ? tour.camera : camera);
      needsRender = false;
    }
  });
}

function createDayLighting(scene, renderer) {
  scene.fog = new THREE.FogExp2(0xb4cedc, 0.0047);
  const sky = document.createElement('canvas');
  sky.width = 256;
  sky.height = 128;
  const ctx = sky.getContext('2d');
  const gradient = ctx.createLinearGradient(0, 0, 0, sky.height);
  gradient.addColorStop(0, '#6ca7d9');
  gradient.addColorStop(.32, '#9bc6e3');
  gradient.addColorStop(.50, '#c5dce7');
  gradient.addColorStop(.535, '#a1ac94');
  gradient.addColorStop(1, '#506452');
  ctx.fillStyle = gradient;
  ctx.fillRect(0, 0, sky.width, sky.height);
  const skyTexture = new THREE.CanvasTexture(sky);
  skyTexture.colorSpace = THREE.SRGBColorSpace;
  skyTexture.mapping = THREE.EquirectangularReflectionMapping;
  scene.background = skyTexture;
  const pmrem = new THREE.PMREMGenerator(renderer);
  scene.environment = pmrem.fromEquirectangular(skyTexture).texture;
  scene.environmentIntensity = .55;
  pmrem.dispose();

  scene.add(new THREE.HemisphereLight(0xdcebff, 0x858069, 1.06));
  const sun = new THREE.DirectionalLight(0xffeed9, 2.25);
  scene.add(sun, sun.target);
  return sun;
}

function trackShadowArea(sun, renderer, camera) {
  sun.castShadow = true;
  sun.shadow.mapSize.set(2048, 2048);
  sun.shadow.camera.left = -55;
  sun.shadow.camera.right = 55;
  sun.shadow.camera.top = 63;
  sun.shadow.camera.bottom = -49;
  sun.shadow.camera.near = .5;
  sun.shadow.camera.far = 255;
  sun.shadow.normalBias = .056;
  sun.shadow.bias = -.00012;
  sun.shadow.camera.updateProjectionMatrix();
  let lastShadowArea = '';
  return () => {
    const x = Math.round(camera.position.x / 12) * 12;
    const z = Math.round(camera.position.z / 12) * 12;
    const area = `${x},${z}`;
    if (lastShadowArea === area) return;
    lastShadowArea = area;
    sun.target.position.set(x, 0, z);
    sun.position.set(x - 57, 78, z + 40);
    sun.target.updateMatrixWorld();
    renderer.shadowMap.needsUpdate = true;
  };
}

function prepareCampus(scene, root, renderer, isZoneA) {
  const colliders = [];
  const floors = [];
  const views = new Map();
  const lamps = [];
  const landmarkLights = [];
  let limits = { minX: -103.5, maxX: 67.5, minZ: -86.5, maxZ: 24 };
  const anisotropy = Math.min(8, renderer.capabilities.getMaxAnisotropy());
  const scale = new THREE.Vector3();
  const position = new THREE.Vector3();
  scene.add(root);
  scene.updateMatrixWorld(true);

  root.traverse((object) => {
    const data = object.userData;
    if (object.isMesh) {
      const materials = Array.isArray(object.material) ? object.material : [object.material];
      for (const material of materials) {
        if (material.map) material.map.anisotropy = anisotropy;
        if (!isZoneA && material.emissiveIntensity > 0 && material.emissive?.getHex()) material.emissiveIntensity = Math.max(1.1, material.emissiveIntensity);
        // Lit rooftop lettering must remain legible through the campus fog.
        if (material.userData.nightLandmark) material.fog = false;
        if (material.userData.leafCutout) {
          material.alphaTest = 0.46;
          material.transparent = false;
          material.depthWrite = true;
        }
      }
      object.castShadow = !data.noShadow && !object.parent?.userData.noShadow
        && materials.every((material) => !material.transparent);
      object.receiveShadow = true;
    }
    if (data.walkLimits || data.walkCollider || Number.isFinite(data.floorStart)) {
      object.getWorldPosition(position);
      object.getWorldScale(scale);
      const area = {
        minX: position.x - scale.x,
        maxX: position.x + scale.x,
        minZ: position.z - scale.z,
        maxZ: position.z + scale.z,
      };
      if (data.walkLimits) limits = area;
      else if (data.walkCollider) colliders.push({ ...area, bottom: data.wallBottom, top: data.wallTop });
      else floors.push({ ...area, start: data.floorStart, end: data.floorEnd, axis: data.floorAxis });
    }
    if (isZoneA && data.centralLight) {
      const light = new THREE.PointLight(0xffeed7, data.centralLight, 10);
      object.getWorldPosition(light.position);
      scene.add(light);
    } else if (data.centralLight) {
      lamps.push({ position: object.getWorldPosition(new THREE.Vector3()),
        color: 0xffda9e, intensity: data.centralLight, range: data.centralRange ?? 12 });
    }
    if (data.landmarkLight && landmarkLights.length < 2 && Array.isArray(data.landmarkTarget)) {
      const light = new THREE.SpotLight(0xffdfb4, data.landmarkLight,
        data.landmarkRange || 9, Math.PI / 2.5, .8, 2);
      object.getWorldPosition(light.position);
      const [x,y,z] = data.landmarkTarget;
      light.target.position.set(x,z,-y);
      light.name = 'Đèn hắt bảng tên trên mái';
      light.castShadow = false;
      scene.add(light,light.target);
      landmarkLights.push(light);
    }
    if (data.viewKey) {
      views.set(data.viewKey, { position: object.getWorldPosition(new THREE.Vector3()),
        yaw: data.viewYaw, pitch: data.viewPitch });
    }
  });
  floors.sort((a, b) => (a.maxX - a.minX) * (a.maxZ - a.minZ)
    - (b.maxX - b.minX) * (b.maxZ - b.minZ));
  return { colliders, floors, views, limits, lamps, landmarkLights };
}
