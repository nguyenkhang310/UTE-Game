import * as THREE from 'three';

const AREA = { x0: -282, x1: 210, z0: -384, z1: 90 };
const REACH = 17, STEP = 0.27;

/** Mặt nạ cỏ: chụp thẳng từ trên xuống sát mặt đất, chỉ vật liệu cỏ có màu trắng. */
function lawnMask(renderer, scene, world) {
  const target = new THREE.WebGLRenderTarget(1476, 1422, { depthBuffer: true, minFilter: THREE.LinearFilter, generateMipmaps: false });
  const camera = new THREE.OrthographicCamera(AREA.x0, AREA.x1, -AREA.z0, -AREA.z1, 0.02, 1.2);
  camera.position.y = 0.42;
  camera.rotation.x = -Math.PI / 2;
  camera.updateMatrixWorld();
  const white = new THREE.MeshBasicMaterial({ color: 0xffffff, fog: false, toneMapped: false }), black = new THREE.MeshBasicMaterial({ color: 0, fog: false, toneMapped: false, side: THREE.DoubleSide });
  const stage = new THREE.Scene();
  stage.background = new THREE.Color(0);
  for (const { node, far } of world.meshes) {
    if (far) continue;
    const name = node.material.name;
    if (node.material.userData.leafCutout || node.material.userData.windLeaf) continue;
    const lawn = /cỏ/i.test(name) && !/nhân tạo|sân bóng|turf/i.test(name);
    const copy = new THREE.Mesh(node.geometry, lawn ? white : black);
    copy.matrixAutoUpdate = false;
    copy.matrix.copy(node.matrixWorld);
    copy.frustumCulled = false;
    stage.add(copy);
  }
  const previous = renderer.getRenderTarget();
  renderer.setRenderTarget(target);
  renderer.render(stage, camera);
  renderer.setRenderTarget(previous);
  return target.texture;
}

/** Cỏ lá thật quanh người chơi. Vị trí cuộn theo camera ngay trong shader nên không tốn CPU. */
export class Grass {
  constructor(scene, renderer, world) {
    const side = Math.floor(REACH * 2 / STEP), count = side * side;
    const blade = new THREE.BufferGeometry();
    const points = [], tips = [], index = [];
    for (let k = 0; k < 3; k++) {
      const a = k * 2.1, c = Math.cos(a), s = Math.sin(a), lean = 0.05 + k * 0.03, x = Math.cos(a * 1.7) * 0.055, z = Math.sin(a * 1.7) * 0.055, base = points.length / 3;
      points.push(x - c * 0.012, 0, z - s * 0.012, x + c * 0.012, 0, z + s * 0.012, x + s * lean, 0.13 + k * 0.02, z - c * lean);
      tips.push(0, 0, 1);
      index.push(base, base + 1, base + 2);
    }
    blade.setAttribute('position', new THREE.Float32BufferAttribute(points, 3));
    blade.setAttribute('normal', new THREE.Float32BufferAttribute(points.map((_, i) => (i % 3 === 1 ? 1 : 0)), 3));
    blade.setAttribute('tip', new THREE.Float32BufferAttribute(tips, 1));
    blade.setIndex(index);
    const seeds = new Float32Array(count * 4);
    for (let i = 0; i < count; i++) {
      seeds[i * 4] = (i % side + Math.random()) * STEP;
      seeds[i * 4 + 1] = (Math.floor(i / side) + Math.random()) * STEP;
      seeds[i * 4 + 2] = Math.random() * 6.28;
      seeds[i * 4 + 3] = 0.6 + Math.random() * 0.8;
    }
    const geometry = new THREE.InstancedBufferGeometry();
    geometry.index = blade.index;
    for (const name of ['position', 'normal', 'tip']) geometry.setAttribute(name, blade.getAttribute(name));
    geometry.setAttribute('seed', new THREE.InstancedBufferAttribute(seeds, 4));
    geometry.instanceCount = count;
    this.uniforms = { eye: { value: new THREE.Vector3() }, wind: world.wind, mask: { value: lawnMask(renderer, scene, world) }, wrap: { value: side * STEP } };
    const material = new THREE.MeshLambertMaterial({ color: 0xffffff, side: THREE.DoubleSide });
    material.onBeforeCompile = shader => {
      Object.assign(shader.uniforms, this.uniforms);
      shader.vertexShader = `attribute vec4 seed; attribute float tip; uniform vec3 eye; uniform float wind, wrap; uniform sampler2D mask; varying float vTip; varying float vShade;
        ${shader.vertexShader.replace('#include <begin_vertex>', `
        vec2 spot = eye.xz + mod(seed.xy - eye.xz, wrap) - wrap * 0.5;
        vec2 at = vec2((spot.x - ${AREA.x0.toFixed(1)}) / ${(AREA.x1 - AREA.x0).toFixed(1)}, 1.0 - (spot.y - ${AREA.z0.toFixed(1)}) / ${(AREA.z1 - AREA.z0).toFixed(1)});
        float lawn = step(0.75, texture2D(mask, at).r) * step(eye.y, 4.0);
        float edge = 1.0 - smoothstep(wrap * 0.34, wrap * 0.49, distance(spot, eye.xz));
        float patchy = 0.55 + 0.45 * sin(spot.x * 0.7 + sin(spot.y * 0.9)) * sin(spot.y * 0.6);
        float size = seed.w * lawn * edge * (0.55 + 0.6 * patchy);
        float c = cos(seed.z), s = sin(seed.z);
        vec3 transformed = vec3(position.x * c - position.z * s, position.y, position.x * s + position.z * c) * size;
        transformed.x += tip * size * 0.035 * sin(wind * 1.7 + spot.x * 0.8 + spot.y * 0.5);
        transformed += vec3(spot.x, -0.02, spot.y);
        vTip = tip; vShade = 0.75 + 0.5 * fract(seed.z * 7.3);`)}`;
      shader.fragmentShader = `varying float vTip; varying float vShade;\n${shader.fragmentShader.replace('#include <color_fragment>', `
        diffuseColor.rgb = mix(vec3(0.030, 0.052, 0.014), vec3(0.150, 0.225, 0.062), vTip) * vShade;`)}`;
    };
    this.mesh = new THREE.Mesh(geometry, material);
    this.mesh.frustumCulled = false;
    this.mesh.receiveShadow = true;
    scene.add(this.mesh);
  }

  update(eye, visible) {
    this.mesh.visible = visible && eye.y < 4;
    this.uniforms.eye.value.copy(eye);
  }
}
