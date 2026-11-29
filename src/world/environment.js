import * as THREE from 'three';
import { CONFIG } from '../config.js';

export function createEnvironment(scene, mapId = 'khu-b') {
  const profile = CONFIG.environmentProfiles[mapId] ?? {};
  const ambientIntensity = profile.ambientIntensity ?? 0.64;
  const moonIntensity = profile.moonIntensity ?? 0.80;
  scene.background = new THREE.Color(CONFIG.backgroundColor);
  scene.fog = new THREE.FogExp2(CONFIG.fogColor, profile.fogDensity ?? CONFIG.fogDensity);

  const ambient = new THREE.HemisphereLight(0x8ca5c4, 0x382c24, ambientIntensity);
  scene.add(ambient);
  const moon = new THREE.DirectionalLight(0xb7cdec, moonIntensity);
  moon.position.fromArray(profile.moonPosition ?? [-14, 24, -10]);
  scene.add(moon);

  // Shared by all maps. Aerial inspection stays nocturnal with a readable fill.
  return {
    ambient, moon,
    setOverview(active) {
      scene.background.setHex(active ? 0x101925 : CONFIG.backgroundColor);
      ambient.intensity = active ? Math.max(1.0, ambientIntensity) : ambientIntensity;
      moon.intensity = active ? Math.max(1.05, moonIntensity) : moonIntensity;
    },
  };
}
