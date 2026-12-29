import * as THREE from 'three';

// Trời đêm, ánh trăng và toàn bộ đèn của khuôn viên. Số đèn thật luôn cố định
// nên đi qua khu khác không phải biên dịch lại shader; đèn ở xa được thay bằng
// quầng sáng và vệt sáng in trên mặt đất.

// Nguồn sáng thật có kích thước, không phải một điểm: làm mềm khoảng gần để trần,
// tường sát đèn không cháy trắng. Từ khoảng 3 m trở ra độ sáng gần như cũ.
THREE.ShaderChunk.lights_pars_begin = THREE.ShaderChunk.lights_pars_begin.replace(
  'float distanceFalloff = 1.0 / max( pow( lightDistance, decayExponent ), 0.01 );',
  'float distanceFalloff = 1.0 / pow( lightDistance * lightDistance + 1.3, decayExponent * 0.5 );');

// Bỏ qua đèn không chiếu tới điểm ảnh (ngoài tầm, trong bóng, sau lưng bề mặt).
// Kết quả không đổi vì phần đóng góp vốn bằng 0, nhưng nhẹ hơn hẳn khi có nhiều đèn.
THREE.ShaderChunk.lights_fragment_begin = THREE.ShaderChunk.lights_fragment_begin.replaceAll(
  /(?<!RectArea)\bRE_Direct\( directLight,/g,
  'if ( directLight.color != vec3( 0.0 ) && dot( geometryNormal, directLight.direction ) > 0.0 ) RE_Direct( directLight,')
  .replaceAll('directLight.visible && receiveShadow', 'directLight.visible && receiveShadow && dot( geometryNormal, directLight.direction ) > 0.0');

const HORIZON = new THREE.Color(0x141a24);
const MOON = new THREE.Vector3(-0.42, 0.62, 0.52).normalize();
const VIEW = {
  ground: { fog: 0.0062, hemi: 0.62, moon: 1.05, exposure: 1.12 },
  aerial: { fog: 0.00036, hemi: 1.0, moon: 1.75, exposure: 1.3 },
};

// Màu ánh sáng nền ngoài trời, và khi đứng trong phòng sáng đèn (dội từ tường trắng, sàn gạch).
const OPEN = { sky: new THREE.Color(0x8fa8cc), ground: new THREE.Color(0x2f2a24) };
const ROOM = { sky: new THREE.Color(0xe2e0d8), ground: new THREE.Color(0xa39c90) };

function skyMaterial() {
  return new THREE.ShaderMaterial({
    side: THREE.BackSide, depthWrite: false, depthTest: false, fog: false,
    uniforms: { moon: { value: MOON }, time: { value: 0 }, horizon: { value: HORIZON } },
    vertexShader: `varying vec3 dir; void main(){ dir = position; gl_Position = projectionMatrix * vec4(mat3(modelViewMatrix) * position, 1.0); }`,
    fragmentShader: `
      varying vec3 dir; uniform vec3 moon, horizon; uniform float time;
      float hash(vec2 p){ p = fract(p * vec2(123.34, 456.21)); p += dot(p, p + 45.32); return fract(p.x * p.y); }
      float noise(vec2 p){ vec2 i = floor(p), f = fract(p); f = f*f*(3.0-2.0*f);
        return mix(mix(hash(i), hash(i+vec2(1,0)), f.x), mix(hash(i+vec2(0,1)), hash(i+vec2(1,1)), f.x), f.y); }
      float fbm(vec2 p){ float s = 0.0, a = 0.5; for(int k=0;k<5;k++){ s += a*noise(p); p = p*2.03 + 17.1; a *= 0.5; } return s; }
      void main(){
        vec3 d = normalize(dir); float up = max(d.y, 0.0);
        vec3 zenith = vec3(0.0045, 0.0085, 0.019);
        vec3 color = mix(horizon * 1.05, zenith, pow(smoothstep(0.0, 0.62, up), 0.62));
        // Quầng sáng thành phố phía nam và đông.
        float town = pow(max(dot(normalize(vec3(d.x, 0.0, d.z)), normalize(vec3(0.55, 0.0, 0.83))), 0.0), 2.0);
        color += vec3(0.052, 0.030, 0.014) * town * exp(-up * 7.5);
        vec2 cell = vec2(atan(d.z, d.x) * 95.0, asin(clamp(d.y, -1.0, 1.0)) * 95.0);
        float star = hash(floor(cell)); vec2 q = fract(cell) - 0.5;
        float twinkle = 0.75 + 0.25 * sin(time * (1.0 + star * 3.0) + star * 90.0);
        float spark = step(0.9865, star) * smoothstep(0.20, 0.0, length(q)) * twinkle;
        vec2 wind = d.xz / (up + 0.16) * 1.05 + vec2(time * 0.0035, time * 0.0014);
        float cloud = smoothstep(0.44, 0.80, fbm(wind)) * smoothstep(0.02, 0.24, up);
        float md = dot(d, moon);
        color += vec3(0.75, 0.82, 1.0) * spark * (1.0 - cloud) * smoothstep(0.04, 0.3, up) * 0.75;
        color = mix(color, vec3(0.019, 0.024, 0.036) + vec3(0.13, 0.15, 0.19) * pow(max(md, 0.0), 14.0), cloud * 0.86);
        float disc = smoothstep(0.99962, 0.99974, md);
        vec3 side = normalize(cross(moon, vec3(0.0, 1.0, 0.0))); vec2 face = vec2(dot(d, side), dot(d, cross(side, moon))) * 60.0;
        float crater = 0.78 + 0.32 * fbm(face * 1.8 + 4.0);
        color += vec3(1.0, 0.94, 0.82) * disc * crater * 1.75 * (1.0 - cloud * 0.72);
        color += vec3(0.26, 0.31, 0.42) * (pow(max(md, 0.0), 900.0) * 0.55 + pow(max(md, 0.0), 60.0) * 0.10);
        gl_FragColor = vec4(d.y < 0.0 ? horizon : color, 1.0);
        #include <tonemapping_fragment>
        #include <colorspace_fragment>
      }` });
}

/** Cảnh nhỏ chỉ có bầu trời để kính và kim loại có thứ phản chiếu. */
function reflections(renderer, sky) {
  const scene = new THREE.Scene();
  scene.add(new THREE.Mesh(new THREE.SphereGeometry(40, 32, 16), sky));
  const ground = new THREE.Mesh(new THREE.CircleGeometry(40, 24).rotateX(-Math.PI / 2), new THREE.MeshBasicMaterial({ color: 0x0a0c0d }));
  ground.position.y = -1;
  scene.add(ground);
  for (const [x, z] of [[14, 6], [-12, 10], [4, -15], [-9, -12]]) {
    const lamp = new THREE.Mesh(new THREE.SphereGeometry(0.5, 8, 6), new THREE.MeshBasicMaterial({ color: new THREE.Color(9, 6.2, 3.2) }));
    lamp.position.set(x, 5, z);
    scene.add(lamp);
  }
  const generator = new THREE.PMREMGenerator(renderer);
  const texture = generator.fromScene(scene, 0.02, 0.1, 100).texture;
  generator.dispose();
  return texture;
}

export class Night {
  constructor(scene, renderer, { pool = 7 } = {}) {
    this.scene = scene;
    this.renderer = renderer;
    this.aerial = null;
    const material = skyMaterial();
    this.sky = new THREE.Mesh(new THREE.SphereGeometry(1, 48, 24), material);
    this.sky.frustumCulled = false;
    this.sky.renderOrder = -100;
    scene.environment = reflections(renderer, material);
    scene.environmentIntensity = 0.55;
    scene.fog = new THREE.FogExp2(HORIZON, VIEW.ground.fog);
    this.hemi = new THREE.HemisphereLight(OPEN.sky, OPEN.ground, 0.6);
    this.moon = new THREE.DirectionalLight(0xb4caee, 1);
    this.moon.castShadow = true;
    this.moon.shadow.autoUpdate = false;
    this.moon.shadow.bias = -0.00035;
    scene.add(this.sky, this.hemi, this.moon, this.moon.target);
    this.lamps = [];
    this.slots = Array.from({ length: pool }, () => {
      const light = new THREE.PointLight(0xffffff, 0, 10, 1.7);
      scene.add(light);
      return { light, lamp: null, level: 0 };
    });
    this.shadowSpot = new THREE.Vector3(Infinity, 0, 0);
    this.sortSpot = new THREE.Vector3(Infinity, 0, 0);
    this.time = 0;
    this.glare = 1;
    this.inside = 0;
    this.setShadowSize(2048);
  }

  setShadowSize(size) {
    const { shadow } = this.moon;
    if (shadow.mapSize.x === size) return;
    shadow.map?.dispose();
    shadow.map = null;
    shadow.mapSize.set(size, size);
    this.shadowSpot.x = Infinity;
  }

  /** `entries` là [x, y, z, cường độ, tầm, 'rrggbb', trong nhà] của mọi khu. */
  buildLamps(entries, ground) {
    this.lamps = entries.map(([x, y, z, power, range, tint, indoor = 0], index) => {
      const floor = ground.height(x, z, y < 1.3 && ground.base(x, z) < 0 ? y - 1.9 : Math.max(0, y - 1.9), 0.4);
      const seed = Math.abs(Math.sin(index * 91.7 + x * 3.1) * 43758.5) % 1;
      return { index, position: new THREE.Vector3(x, y, z), power, range, color: new THREE.Color(`#${tint}`), floor, indoor,
        faulty: seed < 0.09 ? 0.6 + seed * 6 : 0, seed, level: 1, dark: 0, share: 1 };
    });
    const n = this.lamps.length;
    const points = new Float32Array(n * 3), colors = new Float32Array(n * 3);
    this.glowPower = new THREE.BufferAttribute(new Float32Array(n), 1);
    this.poolPower = new THREE.InstancedBufferAttribute(new Float32Array(n), 1);
    this.glowPower.usage = this.poolPower.usage = THREE.DynamicDrawUsage;
    const disc = new THREE.PlaneGeometry(2, 2).rotateX(-Math.PI / 2);
    const tint = new THREE.InstancedBufferAttribute(new Float32Array(n * 3), 3);
    disc.setAttribute('power', this.poolPower);
    disc.setAttribute('tint', tint);
    this.fogUniform = { value: VIEW.ground.fog };
    const poolMaterial = new THREE.ShaderMaterial({
      transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, polygonOffset: true, polygonOffsetFactor: -4, polygonOffsetUnits: -8, fog: false,
      uniforms: { density: this.fogUniform },
      vertexShader: `attribute float power; attribute vec3 tint; varying vec2 at; varying vec3 glow; uniform float density;
        void main(){ at = position.xz; vec4 view = modelViewMatrix * instanceMatrix * vec4(position, 1.0); float d = length(view.xyz) * density;
          glow = tint * power * exp(-d * d); gl_Position = projectionMatrix * view; }`,
      fragmentShader: `varying vec2 at; varying vec3 glow; void main(){ float r = length(at); if (r > 1.0) discard; float f = 1.0 - r;
        gl_FragColor = vec4(glow * (f * f * 0.62 + pow(f, 5.0) * 0.55), 1.0);
        #include <tonemapping_fragment>
        #include <colorspace_fragment>
      }` });
    this.pools = new THREE.InstancedMesh(disc, poolMaterial, n);
    this.pools.frustumCulled = false;
    const matrix = new THREE.Matrix4();
    this.lamps.forEach(({ position: p, color, range, floor }, i) => {
      points.set([p.x, p.y, p.z], i * 3);
      colors.set([color.r, color.g, color.b], i * 3);
      tint.setXYZ(i, color.r, color.g, color.b);
      const size = range * 0.62;
      this.pools.setMatrixAt(i, matrix.makeScale(size, 1, size).setPosition(p.x, floor + 0.075, p.z));
    });
    const geometry = new THREE.BufferGeometry();
    geometry.setAttribute('position', new THREE.BufferAttribute(points, 3));
    geometry.setAttribute('tint', new THREE.BufferAttribute(colors, 3));
    geometry.setAttribute('power', this.glowPower);
    this.glowUniforms = { scale: { value: 1 }, density: this.fogUniform, size: { value: 1.7 } };
    const glowMaterial = new THREE.ShaderMaterial({
      transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, fog: false, uniforms: this.glowUniforms,
      vertexShader: `attribute vec3 tint; attribute float power; varying vec3 glow; uniform float scale, density, size;
        void main(){ vec4 view = modelViewMatrix * vec4(position, 1.0); float d = length(view.xyz); float haze = exp(-pow(d * density * 0.62, 2.0));
          glow = tint * power * haze; gl_Position = projectionMatrix * view; gl_PointSize = clamp(size * scale / max(0.1, -view.z), 3.0, 220.0); }`,
      fragmentShader: `varying vec3 glow; void main(){ float r = length(gl_PointCoord - 0.5) * 2.0; if (r > 1.0) discard; float f = 1.0 - r;
        gl_FragColor = vec4(glow * (pow(f, 2.6) * 0.42 + pow(f, 12.0) * 1.5), 1.0);
        #include <tonemapping_fragment>
        #include <colorspace_fragment>
      }` });
    this.glows = new THREE.Points(geometry, glowMaterial);
    this.glows.frustumCulled = false;
    this.pools.renderOrder = 5;
    this.glows.renderOrder = 6;
    this.scene.add(this.pools, this.glows);
    this._writeLamps();
  }

  addLandmarks(landmarks) {
    for (const { position, target, intensity, range } of landmarks) {
      const light = new THREE.SpotLight(0xffdfb4, intensity, range, Math.PI / 2.5, 0.8, 2);
      light.position.fromArray(position);
      light.target.position.fromArray(target);
      this.scene.add(light, light.target);
    }
  }

  setAerial(active) {
    if (this.aerial === active) return;
    this.aerial = active;
    this.inside = 0;
    this.hemi.color.copy(OPEN.sky);
    this.hemi.groundColor.copy(OPEN.ground);
    this.shadowSpot.x = this.sortSpot.x = Infinity;
    if (active) for (const slot of this.slots) { slot.lamp = null; slot.level = 0; slot.light.intensity = 0; }
    for (const lamp of this.lamps) lamp.share = 1;
    if (this.lamps.length) this._writeLamps();
  }

  /** Pha giữa ánh sáng mặt đất (0) và toàn cảnh (1), dùng trong lúc bay. */
  mix(k) {
    const at = name => THREE.MathUtils.lerp(VIEW.ground[name], VIEW.aerial[name], k);
    const fog = VIEW.ground.fog * (VIEW.aerial.fog / VIEW.ground.fog) ** k;
    this.scene.fog.density = fog;
    if (this.fogUniform) this.fogUniform.value = fog;
    this.hemi.intensity = at('hemi');
    this.moon.intensity = at('moon');
    this.renderer.toneMappingExposure = at('exposure');
    if (this.glowUniforms) this.glowUniforms.size.value = 1.7 + 5.3 * k;
  }

  /** Bóng trăng bám theo người chơi; toàn cảnh dùng một khung phủ hết khuôn viên. */
  moveShadow(focus, force = false) {
    const half = this.aerial ? 270 : 52;
    if (!force && this.shadowSpot.distanceToSquared(focus) < (this.aerial ? 1 : 49)) return;
    this.shadowSpot.copy(focus);
    const { camera } = this.moon.shadow;
    camera.left = camera.bottom = -half;
    camera.right = camera.top = half;
    camera.near = 10;
    camera.far = this.aerial ? 900 : 330;
    camera.updateProjectionMatrix();
    this.moon.shadow.normalBias = this.aerial ? 0.35 : 0.055;
    const step = half * 2 / this.moon.shadow.mapSize.x * 8;
    this.moon.target.position.set(Math.round(focus.x / step) * step, 0, Math.round(focus.z / step) * step);
    this.moon.position.copy(this.moon.target.position).addScaledVector(MOON, this.aerial ? 520 : 190);
    this.moon.target.updateMatrixWorld();
    this.moon.updateMatrixWorld();
    this.moon.shadow.needsUpdate = true;
  }

  _writeLamps() {
    for (const lamp of this.lamps) {
      const on = lamp.level * (1 - lamp.dark);
      this.glowPower.array[lamp.index] = on * (lamp.indoor === 1 ? 0.16 : lamp.indoor === 2 ? 0.42 : Math.min(1.5, 0.55 + lamp.power / 120));
      this.poolPower.array[lamp.index] = lamp.indoor ? 0 : on * lamp.share * Math.min(0.62, lamp.power / lamp.range ** 2 * 1.9);
    }
    this.glowPower.needsUpdate = this.poolPower.needsUpdate = true;
  }

  /** Các đèn gần nhất, dùng cho sự kiện tắt đèn. */
  nearest(position, count) {
    return [...this.lamps].sort((a, b) => a.position.distanceToSquared(position) - b.position.distanceToSquared(position)).slice(0, count);
  }

  update(dt, position) {
    this.time += dt;
    this.sky.material.uniforms.time.value = this.time;
    if (this.aerial || !this.lamps.length) return;
    this.moveShadow(position);
    for (const lamp of this.lamps) {
      if (!lamp.faulty) continue;
      const wave = Math.sin(this.time * lamp.faulty * 2.1 + lamp.seed * 60) + Math.sin(this.time * lamp.faulty * 0.73 + lamp.seed * 17);
      lamp.level = wave > 1.15 ? (Math.sin(this.time * 47 + lamp.seed * 9) > 0 ? 0.12 : 0.85) : 1;
    }
    if (this.sortSpot.distanceToSquared(position) > 1) {
      this.sortSpot.copy(position);
      // Đèn cùng tầng được ưu tiên hơn đèn ở sàn trên hoặc sàn dưới.
      const rank = lamp => Math.hypot(lamp.position.x - position.x, lamp.position.z - position.z) + Math.abs(lamp.floor - (position.y - 1.69)) * 5 - lamp.range * 0.35;
      this.wanted = new Set([...this.lamps].sort((a, b) => rank(a) - rank(b)).slice(0, this.slots.length));
    }
    // Mắt thích nghi: đứng giữa nhiều đèn sát nhau (sảnh, hành lang) thì giảm chung.
    let light = 0;
    for (const { lamp, level } of this.slots) if (lamp) light += lamp.power * level * lamp.level * (1 - lamp.dark) / Math.max(2, lamp.position.distanceTo(position)) ** 1.7;
    this.glare = THREE.MathUtils.damp(this.glare, THREE.MathUtils.clamp(6.5 / Math.max(light, 0.01), 0.16, 1), 2.6, dt);
    // Trong phòng có đèn, ánh sáng dội từ tường và trần làm mọi mặt sáng lên.
    let bounce = 0;
    for (const { lamp, level } of this.slots) if (lamp?.indoor === 1 && Math.abs(lamp.floor - (position.y - 1.69)) < 1.2) {
      const reach = lamp.range * 0.95;
      bounce = Math.max(bounce, Math.min(1, lamp.power / 15) * level * lamp.level * (1 - lamp.dark) * THREE.MathUtils.smoothstep(reach - Math.hypot(lamp.position.x - position.x, lamp.position.z - position.z), 0, 3));
    }
    this.inside = THREE.MathUtils.damp(this.inside, bounce, 3.2, dt);
    this.hemi.intensity = VIEW.ground.hemi + this.inside * 0.55;
    this.hemi.color.lerpColors(OPEN.sky, ROOM.sky, this.inside);
    this.hemi.groundColor.lerpColors(OPEN.ground, ROOM.ground, this.inside);
    const held = new Set(this.slots.map(slot => slot.lamp));
    const waiting = [...this.wanted].filter(lamp => !held.has(lamp));
    for (const slot of this.slots) {
      const keep = slot.lamp && this.wanted.has(slot.lamp);
      slot.level = THREE.MathUtils.clamp(slot.level + (keep ? dt : -dt) * 2.4, 0, 1);
      if (!keep && slot.level === 0) {
        if (slot.lamp) slot.lamp.share = 1;
        slot.lamp = waiting.shift() ?? null;
        if (slot.lamp) {
          slot.light.position.copy(slot.lamp.position);
          slot.light.color.copy(slot.lamp.color);
          slot.light.distance = slot.lamp.range * 1.25;
        }
      }
      if (!slot.lamp) { slot.light.intensity = 0; continue; }
      slot.lamp.share = 1 - slot.level;
      slot.light.intensity = slot.lamp.power * slot.level * slot.lamp.level * (1 - slot.lamp.dark) * this.glare;
    }
    this._writeLamps();
  }
}
