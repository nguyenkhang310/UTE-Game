import * as THREE from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { DRACOLoader } from 'three/addons/loaders/DRACOLoader.js';

const root = new URL('../../maps/khuon-vien/', import.meta.url);
const NEAR_LEAF = 58;
// Đồ đạc trong nhà: gần thì vẽ đủ chi tiết, xa vừa phải dùng bản đơn giản, xa hơn thì thôi.
const INDOOR = { near: 12, far: 40, room: 46, shade: 26 };
// Nhà nhiều tầng: tầng trên khuất sau sàn, tầng dưới chỉ thấy loáng thoáng qua cửa sổ. Cao hơn HIGH thì chỉ còn mặt kính.
const STOREY = 2.4, BELOW = 24, ROOM_OFF = 30, HIGH = 12;
// Tầng hầm chỉ lộ ra quanh các buồng thang; từ dưới hầm cũng chỉ thấy được phần nhà ngay trên đầu thang.
const CELLAR = 11, OUTSIDE = 26;
/** Cạnh ô gom vật đặt lặp (mét) và góc quay (radian) đủ để xét lại vật trong khung nhìn. */
const CHUNK = 9, TURN = 0.16;

/** Chỉ đẩy phần đầu của vùng đệm lên GPU, vì mỗi lần chỉ dùng vài trăm trong hàng nghìn chỗ. */
function upload(attribute, count) {
  attribute.clearUpdateRanges();
  attribute.addUpdateRange(0, count * attribute.itemSize);
  attribute.needsUpdate = true;
}

/** Lá và cành nhỏ đung đưa nhẹ theo gió, tính ngay trong vertex shader. */
function sway(material, clock) {
  material.onBeforeCompile = shader => {
    shader.uniforms.wind = clock;
    shader.vertexShader = 'uniform float wind;\n' + shader.vertexShader.replace('#include <begin_vertex>', `#include <begin_vertex>
      #ifdef USE_INSTANCING
        vec3 root = (instanceMatrix * vec4(position, 1.0)).xyz;
      #else
        vec3 root = position;
      #endif
      float lift = clamp(root.y * 0.12, 0.0, 1.0);
      transformed.x += sin(wind * 1.1 + root.x * 0.35 + root.z * 0.21) * 0.055 * lift + sin(wind * 3.7 + root.y * 2.0 + root.x) * 0.018 * lift;
      transformed.z += cos(wind * 0.9 + root.z * 0.31) * 0.045 * lift;`);
  };
  material.customProgramCacheKey = () => 'campus-sway';
}

/** Vật liệu bóng tiếp xúc: chỉ làm tối nền bên dưới, không tính đèn. */
function shadeMaterial(vertexShader, fragmentShader) {
  return new THREE.ShaderMaterial({ transparent: true, depthWrite: false, polygonOffset: true, polygonOffsetFactor: -2, polygonOffsetUnits: -4, vertexShader, fragmentShader });
}

/** Góc phòng tối dần: dải mờ quanh chân tường, mép trần và cạnh đứng của mỗi phòng. */
function roomCorners(rooms) {
  const position = [], shade = [], index = [];
  const quad = (points, values) => {
    const at = position.length / 3;
    for (const p of points) position.push(...p);
    shade.push(...values);
    index.push(at, at + 1, at + 2, at, at + 2, at + 3);
  };
  for (const [x0, x1, z0, z1, floor, top] of rooms) {
    const ring = [[x0, z0, 1, 1], [x1, z0, -1, 1], [x1, z1, -1, -1], [x0, z1, 1, -1]];
    const strips = [[floor + 0.012, 0.75, 0.5]];
    if (top) strips.push([top - 0.014, 1.1, 0.42]);
    for (const [y, wide, dark] of strips) {
      for (let k = 0; k < 4; k++) {
        const [ax, az, au, av] = ring[k], [bx, bz, bu, bv] = ring[(k + 1) % 4];
        quad([[ax, y, az], [bx, y, bz], [bx + bu * wide, y, bz + bv * wide], [ax + au * wide, y, az + av * wide]], [dark, dark, 0, 0]);
      }
    }
    if (!top) continue;
    for (const [x, z, u, v] of ring) {
      const i = 0.016, wide = 0.55;
      quad([[x + u * i, floor, z + v * i], [x + u * i, top, z + v * i], [x + u * wide, top, z + v * i], [x + u * wide, floor, z + v * i]], [0.34, 0.34, 0, 0]);
      quad([[x + u * i, floor, z + v * i], [x + u * i, top, z + v * i], [x + u * i, top, z + v * wide], [x + u * i, floor, z + v * wide]], [0.34, 0.34, 0, 0]);
    }
  }
  const geometry = new THREE.BufferGeometry();
  geometry.setAttribute('position', new THREE.Float32BufferAttribute(position, 3));
  geometry.setAttribute('shade', new THREE.Float32BufferAttribute(shade, 1));
  geometry.setIndex(index);
  const material = shadeMaterial(
    'attribute float shade; varying float dark; varying float far; void main(){ dark = shade; vec4 view = modelViewMatrix * vec4(position, 1.0); far = -view.z; gl_Position = projectionMatrix * view; }',
    'varying float dark; varying float far; void main(){ gl_FragColor = vec4(0.0, 0.0, 0.0, dark * dark * 1.7 * smoothstep(46.0, 30.0, far)); }');
  material.side = THREE.DoubleSide;
  const mesh = new THREE.Mesh(geometry, material);
  mesh.renderOrder = 3;
  return mesh;
}

export class World {
  constructor(scene, renderer) {
    this.scene = scene;
    this.renderer = renderer;
    this.anisotropy = Math.min(8, renderer.capabilities.getMaxAnisotropy());
    this.wind = { value: 0 };
    this.meshes = [];
    this.kinds = new Map();
    this.materials = new Set();
    this.shared = new Map();
    this.lastCull = new THREE.Vector3(Infinity, 0, 0);
    this.lastFacing = new THREE.Quaternion();
    this.view = new THREE.Frustum();
    this.lens = new THREE.Matrix4();
    this.ball = new THREE.Sphere();
    this.chunks = [];
    this.sealed = [];
    this.draco = new DRACOLoader().setDecoderPath(new URL('../../vendor/three/addons/libs/draco/gltf/', import.meta.url).href).setWorkerLimit(2);
    this.loader = new GLTFLoader().setDRACOLoader(this.draco);
    this.sphere = new THREE.Sphere();
  }

  async json(name) {
    const response = await fetch(new URL(`${name}.json`, root));
    if (!response.ok) throw new Error(`${name}.json: ${response.status}`);
    return response.json();
  }

  async load(name, onProgress) {
    const model = (await this.loader.loadAsync(new URL(`${name}.glb`, root).href, event => onProgress?.(event.loaded))).scene;
    model.name = name;
    model.updateMatrixWorld(true);
    model.traverse(node => {
      if (!node.isMesh) return;
      // Hai tấm ảnh biển hiệu và phù hiệu có mặt trong nhiều phần: chỉ giữ một bản trên GPU.
      if (/^(Biển hiệu|Phù hiệu trường)/.test(node.material.name)) {
        const kept = this.shared.get(node.material.name);
        if (!kept) this.shared.set(node.material.name, node.material);
        else if (kept !== node.material) { for (const map of [node.material.map, node.material.emissiveMap]) map?.dispose(); node.material = kept; }
      }
      this._material(node.material);
      if (name === 'mau') return;
      const data = { ...node.parent?.userData, ...node.userData };
      node.castShadow = !data.noShadow && !node.material.transparent;
      node.receiveShadow = true;
      node.matrixAutoUpdate = false;
      node.geometry.computeBoundingSphere();
      const sphere = node.geometry.boundingSphere.clone().applyMatrix4(node.matrixWorld);
      this.meshes.push({ node, sphere, lod: data.lod, far: data.far, indoor: data.indoor });
    });
    if (name === 'mau') this._prototypes(model);
    else this.scene.add(model);
    this.lastCull.x = Infinity;
    return model;
  }

  _material(material) {
    if (this.materials.has(material)) return;
    this.materials.add(material);
    const { userData } = material;
    for (const map of [material.map, material.emissiveMap]) if (map) map.anisotropy = this.anisotropy;
    if (userData.leafCutout || userData.windLeaf) {
      material.alphaTest = 0.46;
      material.transparent = false;
      material.depthWrite = true;
      material.side = THREE.DoubleSide;
      material.envMapIntensity = 0.25;
      if (userData.windLeaf) sway(material, this.wind);
    }
    if (userData.nightLandmark) material.fog = false;
    // Mặt đường ẩm sau mưa: bắt vệt sáng của đèn đường.
    if (/^Nhựa đường|asphalt/i.test(material.name)) material.roughness = 0.52;
    if (/^Đá xám|^Gạch vỉa hè/i.test(material.name)) material.roughness = Math.min(material.roughness, 0.6);
  }

  _prototypes(model) {
    model.traverse(node => {
      if (!node.isMesh) return;
      const data = { ...node.parent?.userData, ...node.userData };
      const geometry = node.geometry.clone().applyMatrix4(node.matrixWorld);
      if (!this.kinds.has(data.proto)) this.kinds.set(data.proto, { near: [], far: [], spots: [], indoor: Boolean(data.indoor), close: data.near, limit: data.reach });
      const kind = this.kinds.get(data.proto);
      const lods = data.lod ? [data.lod] : ['near', 'far'];
      for (const lod of lods) kind[lod].push({ geometry, material: node.material });
    });
  }

  /** Đặt cây, đèn, xe, đồ đạc theo danh sách [x, z, góc, tỉ lệ, cao độ] trong JSON. */
  place(datas) {
    for (const { props = {} } of datas) for (const [name, spots] of Object.entries(props)) {
      const kind = this.kinds.get(name);
      if (!kind) { console.warn(`Thiếu vật mẫu ${name}`); continue; }
      kind.spots.push(...spots);
    }
    const spin = new THREE.Quaternion(), up = new THREE.Vector3(0, 1, 0), scale = new THREE.Vector3(), position = new THREE.Vector3();
    for (const kind of this.kinds.values()) {
      kind.matrices = kind.spots.map(([x, z, yaw, size, lift = 0]) => new THREE.Matrix4().compose(position.set(x, lift, z), spin.setFromAxisAngle(up, yaw), scale.setScalar(size)));
      for (const lod of ['near', 'far']) {
        kind[lod] = kind[lod].map(({ geometry, material }) => {
          const mesh = new THREE.InstancedMesh(geometry, material, Math.max(1, kind.spots.length));
          mesh.count = 0;
          mesh.frustumCulled = false;
          mesh.castShadow = lod === 'near' && !kind.indoor;
          mesh.receiveShadow = true;
          this.scene.add(mesh);
          return mesh;
        });
      }
    }
    this.sealed = datas.flatMap(data => data.sealed ?? []);
    this._group();
    this._shades(datas.flatMap(data => data.rooms ?? []));
    this.lastCull.x = Infinity;
  }

  /** Bóng tiếp xúc dưới chân đồ đạc trong nhà, để bàn ghế không như đang lơ lửng. */
  _shades(rooms) {
    let count = 0;
    for (const kind of this.kinds.values()) {
      if (!kind.indoor || !kind.matrices?.length) continue;
      const box = new THREE.Box3();
      for (const { geometry } of kind.near) { geometry.computeBoundingBox(); box.union(geometry.boundingBox); }
      if (box.min.y > 0.05) continue;
      const u = (box.max.x + box.min.x) / 2, v = (box.max.z + box.min.z) / 2;
      kind.shade = { half: [(box.max.x - box.min.x) / 2, (box.max.z - box.min.z) / 2], shift: new THREE.Matrix4().makeTranslation(u, 0.006, v) };
      count += kind.matrices.length;
    }
    const plane = new THREE.PlaneGeometry(2, 2).rotateX(-Math.PI / 2);
    this.shadeHalf = new THREE.InstancedBufferAttribute(new Float32Array(Math.max(1, count) * 2), 2);
    plane.setAttribute('extent', this.shadeHalf);
    const material = shadeMaterial(
      `attribute vec2 extent; varying vec2 at; varying vec2 half_; const float soft = 0.16;
        void main(){ half_ = extent; at = position.xz * (extent + soft); gl_Position = projectionMatrix * modelViewMatrix * instanceMatrix * vec4(at.x, position.y, at.y, 1.0); }`,
      `varying vec2 at; varying vec2 half_; const float soft = 0.16;
        void main(){ vec2 q = abs(at) - half_ + soft; float d = length(max(q, 0.0)) + min(max(q.x, q.y), 0.0); float k = 1.0 - smoothstep(-soft * 0.6, soft * 2.0, d);
          gl_FragColor = vec4(0.0, 0.0, 0.0, k * 0.6); }`);
    this.shades = new THREE.InstancedMesh(plane, material, Math.max(1, count));
    this.shades.count = 0;
    this.shades.frustumCulled = false;
    this.shades.renderOrder = 4;
    this.corners = roomCorners(rooms);
    this.scene.add(this.shades, this.corners);
  }

  /** Gom vật đặt lặp thành cụm theo ô 9 m và theo tầng, để xét ẩn/hiện cả cụm thay vì từng cái ghế. */
  _group() {
    const cells = new Map();
    for (const kind of this.kinds.values()) kind.spots.forEach(([x, z, , , lift = 0], i) => {
      // Chậu cây hành lang cũng là đồ trong nhà nhưng có tầm nhìn riêng (`reach`) vì thấy được từ sân.
      const type = !kind.indoor ? 'out' : kind.limit ? 'gallery' : 'room';
      const id = `${type}${Math.floor(x / CHUNK)}|${Math.floor(z / CHUNK)}|${Math.round(lift * 2)}`;
      if (!cells.has(id)) cells.set(id, { type, lift, items: [], box: new THREE.Box3() });
      const cell = cells.get(id);
      cell.items.push([kind, i, x, z]);
      cell.box.expandByPoint(new THREE.Vector3(x, lift, z));
    });
    this.chunks = [...cells.values()].map(({ type, lift, items, box }) => {
      const sphere = box.getBoundingSphere(new THREE.Sphere());
      sphere.center.y += 0.8;
      sphere.radius += 1.8;
      return { type, lift, items, sphere };
    });
  }

  /** Tòa nhà kín (F1, khối trắng Khu E) mà mắt đang ở bên trong: các tầng khác khuất hẳn sau sàn. */
  _shell(eye) {
    return this.sealed.find(([x0, x1, z0, z1, h0, h1]) => eye.x > x0 && eye.x < x1 && eye.z > z0 && eye.z < z1 && eye.y > h0 && eye.y < h1) ?? null;
  }

  /** Vật trong nhà ở cao độ sàn `floor` có thể lọt vào mắt không, chỉ xét theo tầng. */
  _storey(shell, x, z, rise, distance, above, below) {
    if (Math.abs(rise) <= STOREY) return true;
    if (shell && x > shell[0] && x < shell[1] && z > shell[2] && z < shell[3]) return false;
    if (rise < 0 && this.feet + rise < -0.5) return distance < CELLAR;
    return rise > 0 ? rise < HIGH && distance < above : distance < below;
  }

  /** Chọn mức chi tiết và bỏ vật quá xa. Chỉ chạy lại khi camera đã đi hoặc quay một đoạn. */
  cull(eye, aerial, force = false, camera = null) {
    const turned = camera && !aerial && this.lastFacing.angleTo(camera.quaternion) > TURN;
    if (!force && !turned && this.lastCull.distanceToSquared(eye) < (aerial ? 100 : 6)) return false;
    this.lastCull.copy(eye);
    if (camera) {
      this.lastFacing.copy(camera.quaternion);
      camera.updateMatrixWorld();
      this.view.setFromProjectionMatrix(this.lens.multiplyMatrices(camera.projectionMatrix, this.lens.copy(camera.matrixWorld).invert()));
    }
    const reach = aerial ? 220 : NEAR_LEAF, shell = aerial ? null : this._shell(eye), feet = eye.y - 1.69, buried = !aerial && feet < -1;
    this.feet = feet;
    for (const { node, sphere, lod, far, indoor } of this.meshes) {
      const distance = Math.max(0, sphere.center.distanceTo(eye) - sphere.radius);
      if (indoor) {  // tâm lưới phòng nằm khoảng 1,5 m trên sàn
        node.visible = !aerial && distance < INDOOR.room && this._storey(shell, sphere.center.x, sphere.center.z, sphere.center.y - 1.5 - feet, distance, ROOM_OFF, ROOM_OFF);
        continue;
      }
      const visible = buried ? distance < OUTSIDE : aerial || far || distance < (sphere.radius < 4 ? 95 : sphere.radius < 12 ? 190 : 430);
      node.visible = visible && (!lod || (lod === 'near') === distance < reach);
    }
    let shades = 0;
    const spot = this.lens, ball = this.ball;
    for (const kind of this.kinds.values()) kind.count = { near: 0, far: 0 };
    for (const { type, lift, items, sphere } of this.chunks) {
      const indoor = type !== 'out';
      if (buried && !indoor) continue;
      if (indoor) {
        if (aerial) continue;
        const { center, radius } = sphere, flat = Math.max(0, Math.hypot(center.x - eye.x, center.z - eye.z) - radius);
        // Từ dưới nhìn lên, bậu cửa sổ che hết đồ đạc của tầng trên.
        if (type === 'room' && (flat > INDOOR.far || !this._storey(shell, center.x, center.z, lift - feet, flat, 0, BELOW))) continue;
        // Nới khung nhìn thêm một góc TURN vì chỉ xét lại khi đã quay quá góc đó.
        if (camera && flat > 1 && !this.view.intersectsSphere(ball.set(center, radius + 1 + center.distanceTo(eye) * TURN * 1.15))) continue;
      }
      for (const [kind, i, x, z] of items) {
        const distance = Math.hypot(x - eye.x, z - eye.z, aerial ? eye.y : 0);
        const close = kind.close ?? (indoor ? INDOOR.near : reach), limit = kind.limit ?? (indoor ? INDOOR.far : 330);
        if (kind.shade && distance < INDOOR.shade) {
          this.shades.setMatrixAt(shades, spot.multiplyMatrices(kind.matrices[i], kind.shade.shift));
          this.shadeHalf.setXY(shades++, ...kind.shade.half);
        }
        if (distance < close) { for (const mesh of kind.near) mesh.setMatrixAt(kind.count.near, kind.matrices[i]); kind.count.near++; }
        else if (distance < limit || aerial && !kind.limit) { for (const mesh of kind.far) mesh.setMatrixAt(kind.count.far, kind.matrices[i]); kind.count.far++; }
      }
    }
    for (const kind of this.kinds.values()) for (const lod of ['near', 'far']) for (const mesh of kind[lod]) {
      const count = kind.matrices ? kind.count[lod] : 0;
      mesh.count = count;
      mesh.visible = count > 0;
      if (count) upload(mesh.instanceMatrix, count);
    }
    if (this.shades) {
      this.shades.count = shades;
      this.shades.visible = shades > 0;
      if (shades) { upload(this.shades.instanceMatrix, shades); upload(this.shadeHalf, shades); }
      this.corners.visible = !aerial;
    }
    return true;
  }
}
