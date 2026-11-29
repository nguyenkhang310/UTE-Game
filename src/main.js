import * as THREE from 'three';
import { CONFIG } from './config.js';
import { createEnvironment } from './world/environment.js';
import { loadWorld } from './world/worldLoader.js';
import { Player } from './player/player.js';
import { Flashlight } from './player/flashlight.js';
import { AudioSystem } from './audio/audio.js';
import { ShrineSystem } from './world/shrine.js';
import { HUD } from './ui/hud.js';
import { CampusTour } from './tour/campusTour.js';

const canvas = document.getElementById('game');
const renderer = new THREE.WebGLRenderer({
  canvas,
  antialias: true,
  powerPreference: 'high-performance',
});
renderer.shadowMap.enabled = true;
renderer.shadowMap.type = THREE.PCFSoftShadowMap;
renderer.toneMapping = THREE.ACESFilmicToneMapping;
renderer.toneMappingExposure = 1.05;

const scene = new THREE.Scene();
const camera = new THREE.PerspectiveCamera(72, window.innerWidth / window.innerHeight, 0.05, 160);
scene.add(camera);

const hud = new HUD();
const environment = createEnvironment(scene);
const flashlight = new Flashlight(camera);
const audio = new AudioSystem(scene, camera);

let player = null;
let shrine = null;
let world = null;
let ready = false;
let hasShownIntro = false;
let hasShownLoopHint = false;
let tour = null;
let overviewNeedsRender = true;

function resize() {
  const { innerWidth: width, innerHeight: height } = window;
  const { maxPixelRatio, maxPixels } = CONFIG.render;
  camera.aspect = width / height;
  camera.updateProjectionMatrix();
  renderer.setPixelRatio(Math.min(window.devicePixelRatio, maxPixelRatio, Math.sqrt(maxPixels / (width * height))));
  renderer.setSize(width, height);
  overviewNeedsRender = true;
}
window.addEventListener('resize', resize);
resize();

try {
  world = await loadWorld(scene, renderer, (progress) => hud.setLoading(progress));

  shrine = new ShrineSystem(scene, world, audio, hud);

  player = new Player(camera, {
    colliders: world.colliders,
    floors: world.floors,
    measureTop: world.measureTop,
    onLock: () => {
      tour?.setWalking(true);
      hud.hideOverlay();
      if (!hasShownIntro) {
        hasShownIntro = true;
        hud.showSubtitle('WASD di chuyển · Space nhảy · F bật đèn pin · E tương tác', 5200);
      }
    },
    onUnlock: () => {
      tour?.setWalking(false);
      if (!tour?.active) hud.showPause();
    },
    onLoop: () => {
      hud.glitch();
      audio.staticBurst(0.24);
      if (!hasShownLoopHint) {
        hasShownLoopHint = true;
        hud.showSubtitle('Bạn đã đi quá xa. Khu B đưa bạn trở lại.', 3000);
      }
    },
    onFootstep: (running) => audio.footstep(running),
  });

  ready = true;
  hud.setReady();
  hud.setEnterHandler(() => {
    if (!ready || tour?.active) return;
    audio.init();
    player.lock();
  });

  tour = new CampusTour({ mapId: 'khu-b', scene, camera, canvas,
    onVisit: point => {
      player.teleport(point.position.x, point.position.z, point.yaw);
      camera.rotation.x = point.pitch;
      player.keys.clear();
      hud.title.textContent = point.title;
      hud.copy.textContent = `${point.detail} Kéo chuột để nhìn quanh, bấm Đi bộ để khám phá.`;
    },
    onMode: active => {
      player.enabled = !active;
      player.keys.clear();
      player.velocity.set(0,0,0);
      environment.setOverview(active);
      world.updateLighting(camera.position, !active);
      flashlight.spot.visible = !active;
      flashlight.fill.visible = !active;
      // Keep the night soundscape and interaction paused while inspecting the plan.
      audio.listener.setMasterVolume(active ? 0 : 1);
      if (active) { hud.hideOverlay(); hud.setPrompt(null); }
      else {
        hud.mode = 'paused';
        hud.overlay.classList.remove('hidden');
        hud.enterButton.textContent = 'ĐI BỘ TỪ ĐÂY';
      }
      overviewNeedsRender = true;
    },
    onInvalidate: () => { overviewNeedsRender = true; },
  });

  // Tiện cho việc chỉnh sửa/kiểm tra cục bộ trong DevTools.
  window.__demo = { scene, camera, player, shrine, flashlight, hud, audio, renderer, world, tour };
} catch (error) {
  console.error(error);
  hud.showError(error?.message || 'Lỗi không xác định');
}

// Dragging the unlocked canvas previews the view; the entry button starts walking.

window.addEventListener('keydown', (event) => {
  if (event.repeat) return;
  if (!player || !player.isLocked) return;

  if (event.code === 'KeyF') {
    hud.setTorch(flashlight.toggle());
  } else if (event.code === 'KeyE') {
    shrine?.tryInteract();
  }
});

const clock = new THREE.Clock();

renderer.setAnimationLoop(() => {
  const dt = Math.min(clock.getDelta(), 0.05);

  if (tour?.active) {
    if (overviewNeedsRender) {
      tour.update();
      renderer.render(scene, tour.camera);
      overviewNeedsRender = false;
    }
    return;
  }

  if (ready) {
    tour?.update();
    player?.update(dt);
    world.updateLighting(camera.position);
    flashlight.update(dt);
    shrine?.update(dt, camera.position, clock.elapsedTime);
  }

  renderer.render(scene, camera);
});
