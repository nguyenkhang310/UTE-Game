import * as THREE from 'three';
import { makeSilhouetteTexture } from '../utils/textures.js';

const rand = (min, max) => min + Math.random() * (max - min);

/** Sự kiện rời rạc khi người chơi đi trong đêm: đèn tắt dần, tiếng chân phía sau, bóng người dưới đèn. */
export class Director {
  constructor({ scene, camera, night, audio, hud, walker, ground }) {
    Object.assign(this, { scene, camera, night, audio, hud, walker, ground });
    this.enabled = true;
    this.wait = rand(28, 45);
    this.timers = [];
    this.running = null;
    this.last = '';
    this.figure = new THREE.Mesh(new THREE.PlaneGeometry(0.95, 1.95), new THREE.MeshBasicMaterial({
      map: makeSilhouetteTexture(), transparent: true, opacity: 0, depthWrite: false, color: 0x050506 }));
    this.figure.visible = false;
    scene.add(this.figure);
    this.forward = new THREE.Vector3();
  }

  _after(seconds, action) { this.timers.push({ time: seconds, action }); }

  reset() {
    for (const lamp of this.night.lamps) lamp.dark = 0;
    this.timers = [];
    this.running = null;
    this.figure.visible = false;
    this.wait = rand(30, 55);
  }

  /** `name` để thử một sự kiện cụ thể; bỏ trống thì chọn ngẫu nhiên. */
  play(name) {
    const events = { blackout: () => this._blackout(), steps: () => this._steps(), figure: () => this._figure() };
    const options = Object.keys(events).filter(id => id !== this.last);
    const id = name ?? options[Math.floor(Math.random() * options.length)];
    if (events[id]() === false) { this.wait = 6; return false; }
    this.last = id;
    this.wait = rand(45, 85);
    return true;
  }

  _blackout() {
    const lamps = this.night.nearest(this.camera.position, 6).filter(lamp => lamp.position.distanceTo(this.camera.position) < 60);
    if (lamps.length < 2) return false;
    // Tắt từ xa về gần, im lặng một nhịp rồi sáng lại cùng lúc.
    lamps.reverse().forEach((lamp, i) => {
      this._after(i * 0.55, () => { lamp.dark = 0.8; this.audio.staticBurst(0.05); });
      this._after(i * 0.55 + 0.12, () => { lamp.dark = 1; });
    });
    const end = lamps.length * 0.55 + rand(2.6, 4.2);
    this._after(0.2, () => this.audio.duck(end));
    for (let k = 0; k < 5; k++) this._after(end + k * 0.09, () => { for (const lamp of lamps) lamp.dark = k % 2 ? 0.7 : 0.15; });
    this._after(end + 0.5, () => { for (const lamp of lamps) lamp.dark = 0; });
    return true;
  }

  _steps() {
    if (!this.audio.ready || !this.walker.moving) return false;
    const side = Math.random() < 0.5 ? -0.65 : 0.65;
    for (let i = 0; i < 6; i++) this._after(0.5 + i * 0.52, () => this.audio._burst({ duration: 0.15, type: 'lowpass', freq: 260, gain: 0.05 + i * 0.022, pan: side * (1 - i * 0.12) }));
    this._after(4.1, () => this.audio.duck(1.1));
    this._after(4.4, () => this.hud.showSubtitle('Tiếng bước chân sau lưng vừa dừng lại.', 2600));
    return true;
  }

  _figure() {
    this.camera.getWorldDirection(this.forward);
    const eye = this.camera.position;
    const lamp = this.night.lamps.filter(({ position, floor, dark }) => {
      const dx = position.x - eye.x, dz = position.z - eye.z, distance = Math.hypot(dx, dz);
      return !dark && Math.abs(floor - this.walker.feet) < 0.6 && distance > 20 && distance < 46 && (dx * this.forward.x + dz * this.forward.z) / distance > 0.8;
    }).sort(() => Math.random() - 0.5).find(({ position, floor }) => this._seen(eye, position, floor));
    if (!lamp) return false;
    this.figure.position.set(lamp.position.x, lamp.floor + 0.97, lamp.position.z);
    this.figure.material.opacity = 0;
    this.figure.visible = true;
    this.running = { lamp, time: 0 };
    return true;
  }

  /** Đoạn nhìn từ mắt tới chỗ đứng không bị tường chắn. */
  _seen(eye, position, floor) {
    const n = Math.ceil(Math.hypot(position.x - eye.x, position.z - eye.z) / 0.5);
    for (let i = 1; i <= n; i++) {
      const t = i / n;
      if (this.ground.blocked(eye.x + (position.x - eye.x) * t, eye.z + (position.z - eye.z) * t, floor + 1.1, i === n ? 0.35 : 0.05)) return false;
    }
    return true;
  }

  update(dt) {
    for (const timer of [...this.timers]) {
      timer.time -= dt;
      if (timer.time <= 0) { this.timers.splice(this.timers.indexOf(timer), 1); timer.action(); }
    }
    if (this.running) {
      const { lamp } = this.running;
      this.running.time += dt;
      this.figure.rotation.y = Math.atan2(this.camera.position.x - this.figure.position.x, this.camera.position.z - this.figure.position.z);
      this.figure.material.opacity = Math.min(0.96, this.running.time * 1.4);
      if (this.running.time > 9 || this.figure.position.distanceTo(this.camera.position) < 13) {
        this.running = null;
        lamp.dark = 1;
        this.figure.visible = false;
        this.audio.staticBurst(0.12);
        this._after(1.6, () => { lamp.dark = 0; });
      }
    }
    if (!this.enabled || this.running || this.timers.length) return;
    if (this.walker.moving) this.wait -= dt;
    if (this.wait <= 0) this.play();
  }
}
