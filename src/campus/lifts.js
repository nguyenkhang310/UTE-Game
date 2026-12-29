import * as THREE from 'three';
import { EYE } from './ground.js';

// Thang máy. `lifts` trong JSON của mỗi phần: [{ name, stops: [{ label, title, doors: [[x, sàn, z, hướng bước ra]] }] }].
// Bấm E trước cửa, chọn tầng, cửa khép, số tầng chạy, rồi bước ra ở cửa tương ứng của tầng đó.

const $ = selector => document.querySelector(selector);
const NEAR = 2.1, AWAY = 1.15;
/** Buồng thang đặt sâu dưới đất, xa mọi thứ khác; chỉ hiện trong lúc đi. */
const DEPTH = -60;
const HALF = 0.86, BACK = 0.95, DOOR = -0.85, HIGH = 2.32;
const smooth = t => t * t * (3 - 2 * t);

function texture(width, height, draw) {
  const canvas = document.createElement('canvas');
  canvas.width = width; canvas.height = height;
  draw(canvas.getContext('2d'), width, height);
  const map = new THREE.CanvasTexture(canvas);
  map.colorSpace = THREE.SRGBColorSpace;
  return map;
}

/** Inox xước dọc, tối dần về chân và hai mép. */
const steel = (top, bottom, seed) => texture(128, 256, (g, w, h) => {
  const shade = g.createLinearGradient(0, 0, 0, h);
  shade.addColorStop(0, top); shade.addColorStop(1, bottom);
  g.fillStyle = shade; g.fillRect(0, 0, w, h);
  for (let k = 0; k < 220; k++) {
    const x = (Math.sin(k * 91.7 + seed) * 43758.5 % 1 + 1) % 1 * w;
    g.fillStyle = k % 2 ? 'rgba(255,255,255,.035)' : 'rgba(0,0,0,.05)';
    g.fillRect(x, 0, 1, h);
  }
  const edge = g.createLinearGradient(0, 0, w, 0);
  edge.addColorStop(0, 'rgba(0,0,0,.45)'); edge.addColorStop(.12, 'rgba(0,0,0,0)'); edge.addColorStop(.88, 'rgba(0,0,0,0)'); edge.addColorStop(1, 'rgba(0,0,0,.45)');
  g.fillStyle = edge; g.fillRect(0, 0, w, h);
});

export class Lifts {
  constructor({ scene, camera, walker, hud, audio, datas, onArrive }) {
    Object.assign(this, { scene, camera, walker, hud, audio, onArrive });
    this.list = datas.flatMap(data => data.lifts ?? []);
    this.near = null;
    this.trip = null;
    this.panel = $('#lift');
    this.forward = new THREE.Vector3();
    $('#lift-close').addEventListener('click', () => this.close());
    addEventListener('keydown', event => {
      if (this.panel.hidden || event.ctrlKey || event.metaKey) return;
      if (event.code === 'Escape' || event.code === 'KeyE') { event.preventDefault(); event.stopImmediatePropagation(); this.close(); return; }
      const label = event.code.startsWith('Digit') || event.code.startsWith('Numpad') ? event.key : event.code === 'KeyB' ? 'B' : null;
      const button = label && [...$('#lift-floors').children].find(node => node.dataset.label === label && !node.disabled);
      if (button) { event.preventDefault(); button.click(); }
    }, true);
  }

  get busy() { return Boolean(this.trip); }
  get open() { return !this.panel.hidden; }

  /** Cửa thang đang đứng trước và quay mặt vào. */
  prompt() {
    const { position } = this.camera, feet = this.walker.feet, look = this.camera.getWorldDirection(this.forward);
    this.near = null;
    let gap = NEAR;
    for (const lift of this.list) lift.stops.forEach((stop, at) => stop.doors.forEach((door, slot) => {
      const [x, floor, z, yaw] = door;
      if (Math.abs(floor - feet) > 0.6) return;
      const distance = Math.hypot(x - position.x, z - position.z);
      // Hướng bước ra là (−sin, −cos); người gọi thang phải nhìn ngược lại.
      if (distance < gap && look.x * -Math.sin(yaw) + look.z * -Math.cos(yaw) < -0.25) { gap = distance; this.near = { lift, at, slot }; }
    }));
    return this.near ? `E  Thang máy ${this.near.lift.name}` : null;
  }

  call() {
    if (!this.near || this.trip) return false;
    const { lift, at } = this.near;
    this.locked = Boolean(document.pointerLockElement);
    this.walker.stop();
    $('#lift-name').textContent = `Thang máy ${lift.name}`;
    $('#lift-floors').replaceChildren(...lift.stops.map((stop, index) => {
      const button = document.createElement('button'), strong = document.createElement('strong');
      button.type = 'button';
      button.dataset.label = stop.label;
      strong.textContent = stop.label;
      button.append(strong, ` ${stop.title}`);
      button.disabled = index === at;
      button.addEventListener('click', () => this.go(index));
      return button;
    }).reverse());
    this.panel.hidden = false;
    document.body.classList.add('in-lift');
    if (this.locked) document.exitPointerLock();
    [...$('#lift-floors').children].find(node => !node.disabled)?.focus({ preventScroll: true });
    this._ding(620);
    return true;
  }

  close() {
    if (this.panel.hidden) return;
    this.panel.hidden = true;
    document.body.classList.remove('in-lift');
    if (this.locked) this._relock();
  }

  _relock() { $('#scene').requestPointerLock?.()?.catch?.(() => {}); }

  go(index, haunted = Math.random() < 0.14) {
    const { lift, at, slot } = this.near;
    this.panel.hidden = true;
    if (this.locked) this._relock();
    this._build();
    const count = Math.abs(index - at);
    this.trip = { lift, from: at, to: index, slot, time: 0, phase: 'in', run: 1.5 + Math.min(5.5, count * 0.95), haunted: haunted && count > 1, shown: '' };
    $('#fade').classList.add('dark');
  }

  /** Chạy hành trình; trả về true khi đang chiếm quyền điều khiển máy quay. */
  update(dt) {
    const trip = this.trip;
    if (!trip) return this.open;
    trip.time += dt;
    const { stops } = trip.lift, next = phase => { trip.phase = phase; trip.time = 0; };
    if (trip.phase === 'in' && trip.time > 0.28) {
      this.cabin.visible = true;
      this.cabin.position.set(this.camera.position.x, DEPTH, this.camera.position.z);
      this.camera.position.y = DEPTH + EYE;
      this.camera.position.z += 0.32;
      this.camera.rotation.set(0, 0, 0);
      this._doors(1);
      this._show(stops[trip.from].label, 0);
      $('#fade').classList.remove('dark');
      next('close');
      this._rumble(0.9, 300, 0.10);
    } else if (trip.phase === 'close') {
      this._doors(1 - smooth(Math.min(1, Math.max(0, trip.time - 0.25) / 0.9)));
      if (trip.time > 1.3) { next('run'); this._hum(trip.run); }
    } else if (trip.phase === 'run') {
      const t = Math.min(1, trip.time / trip.run), level = trip.from + (trip.to - trip.from) * smooth(t);
      this._show(stops[Math.round(level)].label, Math.sign(trip.to - trip.from));
      this.slit.position.y = 0.2 + ((trip.time * 1.7 * -Math.sign(trip.to - trip.from)) % 2.2 + 2.2) % 2.2;
      this.camera.position.y = DEPTH + EYE + Math.sin(trip.time * 31) * 0.0016;
      if (trip.haunted && t > 0.48) { next('stuck'); this._light(0.12); this.audio.ready && this.audio.staticBurst(0.10); this.audio.duck?.(3); }
      if (t === 1) { next('open'); this._ding(880); this._rumble(0.9, 300, 0.10); }
    } else if (trip.phase === 'stuck') {
      // Thang khựng giữa hai tầng: đèn chập chờn, có tiếng gõ ngoài cửa.
      this._light(Math.sin(trip.time * 41) > 0.3 ? 0.10 : 0.34);
      this._show('–', 0);
      if (!trip.knocked && trip.time > 1.1) { trip.knocked = true; for (let k = 0; k < 3; k++) this.audio.ready && this.audio._burst({ duration: 0.2, type: 'lowpass', freq: 170, gain: 0.22, when: k * 0.42 }); }
      if (trip.time > 3.1) { this._light(1); trip.haunted = false; trip.phase = 'run'; trip.time = trip.run * 0.5; }
    } else if (trip.phase === 'open') {
      this._show(stops[trip.to].label, 0);
      this._doors(smooth(Math.min(1, trip.time / 0.8)));
      if (trip.time > 0.62) $('#fade').classList.add('dark');
      if (trip.time > 0.95) {
        const { doors, title } = stops[trip.to], [x, floor, z, yaw] = doors[Math.min(trip.slot, doors.length - 1)];
        this.cabin.visible = false;
        this.trip = null;
        document.body.classList.remove('in-lift');
        this.walker.place([x - Math.sin(yaw) * AWAY, floor + EYE, z - Math.cos(yaw) * AWAY], yaw, 0);
        $('#fade').classList.remove('dark');
        this.onArrive?.(`${trip.lift.name} · ${title}`);
      }
    }
    return true;
  }

  // ---------- Buồng thang ----------

  _build() {
    if (this.cabin) return;
    const group = this.cabin = new THREE.Group();
    const wall = new THREE.MeshBasicMaterial({ map: steel('#a7adb2', '#585d62', 1) }), leaf = new THREE.MeshBasicMaterial({ map: steel('#b7bcc0', '#6b7074', 7) });
    const flat = color => new THREE.MeshBasicMaterial({ color });
    this.paints = [wall, leaf];
    const plane = (w, h, x, y, z, turn, material, tilt = 0) => {
      const mesh = new THREE.Mesh(new THREE.PlaneGeometry(w, h), material);
      mesh.position.set(x, y, z);
      mesh.rotation.set(tilt, turn, 0);
      group.add(mesh);
      return mesh;
    };
    plane(BACK - DOOR, HIGH, -HALF, HIGH / 2, (BACK + DOOR) / 2, Math.PI / 2, wall);
    plane(BACK - DOOR, HIGH, HALF, HIGH / 2, (BACK + DOOR) / 2, -Math.PI / 2, wall);
    plane(HALF * 2, HIGH, 0, HIGH / 2, BACK, Math.PI, wall);
    const floor = new THREE.MeshBasicMaterial({ map: texture(128, 128, (g, w, h) => {
      g.fillStyle = '#25282b'; g.fillRect(0, 0, w, h); g.fillStyle = '#c9c7c0'; g.fillRect(16, 16, 96, 96); g.fillStyle = '#25282b'; g.fillRect(26, 26, 76, 76); g.fillStyle = '#b9b7b0'; g.fillRect(40, 40, 48, 48); }) });
    const roof = new THREE.MeshBasicMaterial({ map: texture(128, 128, (g, w, h) => {
      g.fillStyle = '#8b9094'; g.fillRect(0, 0, w, h); g.fillStyle = '#f6fbff'; for (const [x, y] of [[14, 14], [70, 14], [14, 70], [70, 70]]) g.fillRect(x, y, 44, 44); }) });
    this.paints.push(floor, roof);
    plane(HALF * 2, BACK - DOOR, 0, 0, (BACK + DOOR) / 2, 0, floor, -Math.PI / 2);
    plane(HALF * 2, BACK - DOOR, 0, HIGH, (BACK + DOOR) / 2, 0, roof, Math.PI / 2);
    // Mặt cửa: hai bên cố định, ô cửa rộng 1,1 m, hai cánh kéo sang hai bên.
    for (const s of [-1, 1]) plane(HALF - 0.55, HIGH, s * (HALF + 0.55) / 2, HIGH / 2, DOOR, 0, wall);
    plane(1.1, HIGH - 2.1, 0, (HIGH + 2.1) / 2, DOOR, 0, wall);
    this.leaves = [-1, 1].map(s => plane(0.548, 2.1, s * 0.276, 1.05, DOOR - 0.03, 0, leaf));
    plane(1.3, 2.3, 0, 1.15, DOOR - 0.12, 0, flat(0x040506));
    this.slit = plane(1.2, 0.09, 0, 1, DOOR - 0.10, 0, flat(0xcfe2ff));
    for (const s of [-1, 1]) {
      const rail = new THREE.Mesh(new THREE.CylinderGeometry(0.018, 0.018, 1.5, 8).rotateX(Math.PI / 2), flat(0xd4d8da));
      rail.position.set(s * (HALF - 0.06), 0.92, 0.05);
      group.add(rail);
    }
    this.board = document.createElement('canvas');
    this.board.width = 128; this.board.height = 64;
    this.sign = new THREE.CanvasTexture(this.board);
    this.sign.colorSpace = THREE.SRGBColorSpace;
    plane(0.40, 0.17, 0, 2.21, DOOR + 0.006, 0, new THREE.MeshBasicMaterial({ map: this.sign }));
    plane(0.13, 0.62, 0.70, 1.22, DOOR + 0.006, 0, new THREE.MeshBasicMaterial({ map: texture(64, 300, (g, w, h) => {
      g.fillStyle = '#3a3e42'; g.fillRect(0, 0, w, h);
      for (let k = 0; k < 10; k++) { g.beginPath(); g.arc(k % 2 ? 46 : 18, 40 + Math.floor(k / 2) * 50, 11, 0, 7); g.fillStyle = '#dfe4e8'; g.fill(); g.lineWidth = 3; g.strokeStyle = k === 3 ? '#ffb648' : '#6fa8ff'; g.stroke(); } }) }));
    group.visible = false;
    this.scene.add(group);
  }

  _doors(open) { this.leaves.forEach((leaf, k) => { leaf.position.x = (k ? 1 : -1) * (0.276 + open * 0.53); leaf.scale.x = Math.max(0.03, 1 - open * 0.97); }); }

  _light(level) { for (const paint of this.paints) paint.color.setScalar(level); }

  _show(label, way) {
    const text = `${way > 0 ? '▲' : way < 0 ? '▼' : ''} ${label}`;
    if (this.shown === text) return;
    this.shown = text;
    const g = this.board.getContext('2d');
    g.fillStyle = '#080a0c'; g.fillRect(0, 0, 128, 64);
    g.fillStyle = '#ff8a2b'; g.font = '700 42px Arial'; g.textAlign = 'center'; g.textBaseline = 'middle'; g.fillText(text.trim(), 64, 34);
    this.sign.needsUpdate = true;
  }

  // ---------- Tiếng ----------

  _ding(frequency) {
    const { ctx, ready, master } = this.audio;
    if (!ready) return;
    for (const [ratio, gain] of [[1, 0.07], [2.01, 0.03]]) {
      const osc = ctx.createOscillator(), env = ctx.createGain(), now = ctx.currentTime;
      osc.frequency.value = frequency * ratio;
      env.gain.setValueAtTime(gain, now);
      env.gain.exponentialRampToValueAtTime(0.0001, now + 1.1);
      osc.connect(env).connect(master);
      osc.start(now); osc.stop(now + 1.15);
    }
  }

  _rumble(duration, freq, gain) { if (this.audio.ready) this.audio._burst({ duration, type: 'lowpass', freq, gain, attack: 0.2 }); }

  _hum(duration) {
    const { ctx, ready, master } = this.audio;
    if (!ready) return;
    const osc = ctx.createOscillator(), env = ctx.createGain(), now = ctx.currentTime;
    osc.type = 'triangle';
    osc.frequency.setValueAtTime(46, now);
    osc.frequency.linearRampToValueAtTime(74, now + 0.6);
    osc.frequency.linearRampToValueAtTime(48, now + duration);
    env.gain.setValueAtTime(0.0001, now);
    env.gain.linearRampToValueAtTime(0.09, now + 0.4);
    env.gain.linearRampToValueAtTime(0.0001, now + duration + 0.2);
    osc.connect(env).connect(master);
    osc.start(now); osc.stop(now + duration + 0.3);
  }
}
