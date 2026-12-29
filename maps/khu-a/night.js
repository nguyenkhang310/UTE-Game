import * as THREE from 'three';
import { createLocalLighting } from '../../src/world/localLights.js';
import { CONFIG } from '../../src/config.js';

export function lightNight(scene) {
  scene.background = new THREE.Color(CONFIG.backgroundColor);
  scene.fog = new THREE.FogExp2(CONFIG.fogColor, CONFIG.fogDensity * .80);
  scene.add(new THREE.HemisphereLight(0x8ca5c4, 0x382c24, .64));

  const moon = new THREE.DirectionalLight(0xb7cdec, .80);
  moon.position.set(-30, 45, 35);
  scene.add(moon, moon.target);
  return moon;
}

// Reuse the same six lamps as the other maps. Fixture meshes remain emissive.
export function detailNight(scene, root) {
  const lamps = [];
  root.traverse(object => {
    const { zoneLampColor, zoneLampPower, zoneLampRange } = object.userData;
    if (zoneLampPower) {
      lamps.push({
        position: object.getWorldPosition(new THREE.Vector3()),
        color: zoneLampColor,
        intensity: zoneLampPower,
        range: zoneLampRange,
      });
    }
  });
  return createLocalLighting(scene, lamps);
}
