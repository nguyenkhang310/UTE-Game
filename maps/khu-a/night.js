import * as THREE from 'three';
import { CONFIG } from '../../src/config.js';

export function lightNight(scene) {
  scene.background = new THREE.Color(CONFIG.backgroundColor);
  scene.fog = new THREE.FogExp2(CONFIG.fogColor, CONFIG.fogDensity * .80);
  scene.add(new THREE.HemisphereLight(0x8ca5c4, 0x382c24, .64));

  const moon = new THREE.DirectionalLight(0xb7cdec, .80);
  scene.add(moon, moon.target);
  return moon;
}

export function detailNight(scene, root) {
  const weathered = new Set();
  root.traverse((object) => {
    const { zoneLampColor, zoneLampPower, zoneLampRange, zoneLampShadow } = object.userData;
    if (zoneLampPower) {
      const lamp = new THREE.SpotLight(zoneLampColor, zoneLampPower, zoneLampRange, zoneLampShadow, 1.12, .87, 2);
      object.getWorldPosition(lamp.position);
      lamp.target.position.copy(lamp.position).y -= 1;
      if (zoneLampShadow) {
        lamp.castShadow = true;
        lamp.shadow.mapSize.set(1024, 1024);
        lamp.shadow.camera.near = .12;
        lamp.shadow.normalBias = .026;
        lamp.shadow.bias = -.0004;
        lamp.shadow.autoUpdate = false;
        lamp.shadow.needsUpdate = true;
      }
      scene.add(lamp, lamp.target);
    }

    if (!object.isMesh) return;
    for (const material of Array.isArray(object.material) ? object.material : [object.material]) {
      if (material.isMeshStandardMaterial && material.userData.zoneWeather) weathered.add(material);
    }
  });

  for (const material of weathered) {
    material.onBeforeCompile = (shader) => {
      shader.vertexShader = 'varying vec3 vWeatherPosition;\n' + shader.vertexShader.replace(
        '#include <project_vertex>',
        '#include <project_vertex>\nvWeatherPosition = (modelMatrix * vec4(transformed, 1.0)).xyz;'
      );
      shader.fragmentShader = `
        varying vec3 vWeatherPosition;

        float weatherHash(vec3 p) {
          p = fract(p * .1031);
          p += dot(p, p.yzx + 33.33);
          return fract((p.x + p.y) * p.z);
        }

        float weatherNoise(vec3 p) {
          vec3 cell = floor(p);
          vec3 f = smoothstep(0.0, 1.0, fract(p));
          return mix(
            mix(mix(weatherHash(cell), weatherHash(cell + vec3(1,0,0)), f.x),
                mix(weatherHash(cell + vec3(0,1,0)), weatherHash(cell + vec3(1,1,0)), f.x), f.y),
            mix(mix(weatherHash(cell + vec3(0,0,1)), weatherHash(cell + vec3(1,0,1)), f.x),
                mix(weatherHash(cell + vec3(0,1,1)), weatherHash(cell + vec3(1,1,1)), f.x), f.y), f.z);
        }
      ` + shader.fragmentShader
        .replace('#include <color_fragment>', `
          #include <color_fragment>
          float damp = smoothstep(.38, .79, weatherNoise(vWeatherPosition * vec3(1.1, .67, 1.1)));
          float grit = weatherNoise(vWeatherPosition * 11.0);
          diffuseColor.rgb *= mix(.88 + grit * .20, .50 + grit * .24, damp);
        `)
        .replace('#include <roughnessmap_fragment>', `
          #include <roughnessmap_fragment>
          roughnessFactor = mix(roughnessFactor, .34, damp * .58);
        `);
    };
  }
}
