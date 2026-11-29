import * as THREE from 'three';
import { CONFIG } from '../config.js';

/** Fixed pool: moving between lamp groups never changes shader light counts. */
export function createLocalLighting(scene, lamps, limit = CONFIG.render.localLightCount) {
  const lights = lamps.slice(0, Math.max(0, limit)).map(() => {
    const light = new THREE.PointLight(0xffffff, 0);
    scene.add(light);
    return light;
  });
  const lastPosition = new THREE.Vector3(Infinity, Infinity, Infinity);
  let lastEnabled;
  return (position, enabled = true) => {
    if (lastEnabled === enabled && lastPosition.distanceToSquared(position) < .5 ** 2) return;
    lastPosition.copy(position);
    lastEnabled = enabled;
    for (const lamp of lamps) lamp.distanceSquared = lamp.position.distanceToSquared(position);
    lamps.sort((a,b) => a.distanceSquared - b.distanceSquared);
    lights.forEach((light,index) => {
      const lamp = lamps[index];
      light.position.copy(lamp.position);
      light.color.setHex(lamp.color);
      light.intensity = enabled ? lamp.intensity : 0;
      light.distance = lamp.range;
    });
  };
}

// Lamp housings already exist in the Blender builders. Runtime light anchors
// below match those housings, converted from Blender Z-up to Three.js Y-up.
export function campusLampAnchors(mapId) {
  const lamps = [];
  const add = (x,y,z,intensity,range,color) => lamps.push({ position: new THREE.Vector3(x,y,z), intensity, range, color });
  if (mapId === 'trung-tam') {
    // tools/campus_pitch.py: six floodlight poles along the touchlines.
    for (const x of [68.98,124]) for (const y of [6.3,35.5,65.3]) {
      add(x + (x < 70 ? .743 : -.743),10.11,-y,600,38,0xd3e7f2);
    }
  } else if (mapId === 'khu-e') {
    // tools/build_zone_e.py: garden globes and four existing streetlights.
    for (const [x,y] of [[-15.8,8],[-15.4,27.7],[-10.7,37.9],[.64,8.5],[11.58,11.6],
      [10.18,28.6],[31.5,10.9],[31.7,30.8],[33.65,38.1]]) add(x,3.15,-y,30,10,0xffda9e);
    for (const [x,y] of [[-33.2,-3.45],[65.9,3.7],[56.9,-4.48],[-24.2,24.9]]) add(x+.94,6.576,-y,55,15,0xffda9e);
  }
  return lamps;
}
