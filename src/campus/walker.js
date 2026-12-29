import * as THREE from 'three';
import { DROP, EYE, RADIUS, STEP } from './ground.js';

const WALK = 3.4, RUN = 6.4, ACCELERATION = 10, JUMP = 5.6, GRAVITY = 19;
/** Khi nhảy, chân cách mép sàn chừng này thì đặt được lên. */
const LEDGE = 0.1;
/** Mắt cao hơn mặt ghế chừng này khi ngồi. */
const SEATED = 0.74;
const LIMITS = { minX: -282, maxX: 228, minZ: -378, maxZ: 98 };
const MOVES = { KeyW: [0, 1], ArrowUp: [0, 1], KeyS: [0, -1], ArrowDown: [0, -1], KeyA: [-1, 0], ArrowLeft: [-1, 0], KeyD: [1, 0], ArrowRight: [1, 0] };

/** Đi bộ góc nhìn thứ nhất: bậc thềm, nhảy, nhiều tầng sàn và trượt dọc tường. */
export class Walker {
  constructor(camera, ground, { onStep, onLand, onStand } = {}) {
    this.camera = camera;
    this.ground = ground;
    this.onStep = onStep;
    this.onLand = onLand;
    this.onStand = onStand;
    /** Chỗ đang ngồi và chỗ đứng trước đó, hoặc null. */
    this.seated = null;
    this.keys = new Set();
    this.enabled = false;
    this.velocity = new THREE.Vector3();
    this.feet = 0;
    this.fall = 0;
    this.grounded = true;
    this.bob = 0;
    this.stride = 0;
    this.eye = 0;
    camera.rotation.order = 'YXZ';
    addEventListener('keydown', event => {
      if (!this.enabled || event.ctrlKey || event.metaKey || /INPUT|TEXTAREA|SELECT/.test(event.target.tagName)) return;
      if (event.code === 'Space') {
        if (event.target.closest?.('button,a,summary')) return;
        event.preventDefault();
        if (this.seated) { this.onStand?.(); return; }
        if (!event.repeat && this.grounded) { this.grounded = false; this.fall = JUMP; }
      } else if (MOVES[event.code] || event.code.startsWith('Shift')) {
        this.keys.add(event.code);
        if (this.seated && MOVES[event.code] && !event.repeat) this.onStand?.();
        if (MOVES[event.code]) event.preventDefault();
      }
    });
    addEventListener('keyup', event => this.keys.delete(event.code));
    addEventListener('blur', () => this.keys.clear());
  }

  get moving() { return this.velocity.x ** 2 + this.velocity.z ** 2 > 0.12; }

  stop() { this.keys.clear(); this.velocity.set(0, 0, 0); }

  /** Ngồi vào `seat` { x, z, floor, h, yaw }: máy quay hạ xuống tầm mắt người ngồi, vẫn nhìn quanh được. */
  sit(seat) {
    const { x, z } = this.camera.position;
    this.seated = { x: seat.x, y: seat.floor + seat.h + SEATED, z: seat.z, back: this.seated?.back ?? [x, this.feet, z], turn: seat.yaw, time: 0 };
    this.stop();
  }

  /** Đứng lên đúng chỗ đã đứng trước khi ngồi, chỗ đó chắc chắn trống. */
  stand() {
    if (!this.seated) return;
    const [x, feet, z] = this.seated.back;
    this.rising = { time: 0, x: this.camera.position.x, y: this.camera.position.y, z: this.camera.position.z, back: [x, feet, z] };
    this.seated = null;
    this.feet = this.eye = feet;
    this.fall = 0;
    this.grounded = true;
  }

  place([x, y, z], yaw = 0, pitch = 0) {
    if (this.seated) { this.seated = null; this.onStand?.(); }
    this.rising = null;
    this.feet = this.ground.height(x, z, y - EYE);
    this.eye = this.feet;
    this.fall = 0;
    this.grounded = true;
    this.velocity.set(0, 0, 0);
    this.camera.position.set(x, this.feet + EYE, z);
    this.camera.rotation.set(pitch, yaw, 0, 'YXZ');
  }

  look(dx, dy) {
    this.camera.rotation.y -= dx;
    this.camera.rotation.x = THREE.MathUtils.clamp(this.camera.rotation.x - dy, -1.45, 1.45);
  }

  _free(x, z) {
    if (x < LIMITS.minX || x > LIMITS.maxX || z < LIMITS.minZ || z > LIMITS.maxZ) return false;
    const { ground, feet } = this;
    const next = this.grounded ? ground.height(x, z, feet) : feet, reach = this.grounded ? STEP : LEDGE;
    if (this.grounded && feet - next > DROP) return false;
    if (!ground.blocked(x, z, Math.max(next, this.grounded ? next : feet), RADIUS, reach)) return true;
    // Lỡ chồng lên vật cản (vừa rơi sát mép, điểm đứng quá sát tường) thì cho bước ra.
    const { x: px, z: pz } = this.camera.position;
    return ground.blocked(px, pz, feet, RADIUS, reach) && !ground.blocked(x, z, feet, RADIUS * 0.55, reach);
  }

  update(dt) {
    const { position: spot, rotation } = this.camera;
    if (this.seated) {
      const seat = this.seated;
      seat.time += dt;
      const k = 1 - Math.exp(-dt * 7);
      spot.x += (seat.x - spot.x) * k; spot.y += (seat.y - spot.y) * k; spot.z += (seat.z - spot.z) * k;
      // Nửa giây đầu xoay theo hướng ghế, sau đó để người chơi tự nhìn.
      if (seat.time < 0.6) rotation.y += Math.atan2(Math.sin(seat.turn - rotation.y), Math.cos(seat.turn - rotation.y)) * k;
      return;
    }
    if (this.rising) {
      const { back } = this.rising, t = Math.min(1, this.rising.time += dt * 2.6), e = t * t * (3 - 2 * t);
      spot.set(this.rising.x + (back[0] - this.rising.x) * e, this.rising.y + (back[1] + EYE - this.rising.y) * e, this.rising.z + (back[2] - this.rising.z) * e);
      if (t === 1) this.rising = null;
      return;
    }
    let side = 0, ahead = 0;
    for (const code of this.keys) if (MOVES[code]) { side += MOVES[code][0]; ahead += MOVES[code][1]; }
    side = Math.sign(side); ahead = Math.sign(ahead);
    const yaw = this.camera.rotation.y, length = Math.hypot(side, ahead) || 1;
    const speed = (this.keys.has('ShiftLeft') || this.keys.has('ShiftRight') ? RUN : WALK) / length;
    const wantX = (Math.cos(yaw) * side - Math.sin(yaw) * ahead) * speed, wantZ = (-Math.sin(yaw) * side - Math.cos(yaw) * ahead) * speed;
    const blend = 1 - Math.exp(-ACCELERATION * dt);
    this.velocity.x += (wantX - this.velocity.x) * blend;
    this.velocity.z += (wantZ - this.velocity.z) * blend;
    const { position } = this.camera;
    const travel = Math.hypot(this.velocity.x, this.velocity.z) * dt;
    // Chia nhỏ quãng đường để không vượt hai bậc thang hoặc xuyên vách mỏng trong một khung hình.
    const steps = Math.max(1, Math.ceil(travel / 0.14));
    for (let i = 0; i < steps && travel > 1e-5; i++) {
      const x = position.x + this.velocity.x * dt / steps, z = position.z + this.velocity.z * dt / steps;
      if (this._free(x, position.z)) position.x = x; else this.velocity.x = 0;
      if (this._free(position.x, z)) position.z = z; else this.velocity.z = 0;
      if (this.grounded) this.feet = this.ground.height(position.x, position.z, this.feet);
    }
    if (!this.grounded) {
      this.fall -= GRAVITY * dt;
      const support = this.ground.height(position.x, position.z, this.feet, LEDGE);
      this.feet += this.fall * dt;
      if (this.fall <= 0 && this.feet <= support) {
        if (this.fall < -4) this.onLand?.(-this.fall);
        this.feet = support; this.fall = 0; this.grounded = true;
      }
      this.eye = this.feet;
    } else this.eye = THREE.MathUtils.damp(this.eye, this.feet, 14, dt);
    const pace = Math.hypot(this.velocity.x, this.velocity.z);
    if (pace > 0.5 && this.grounded) {
      this.stride += pace * dt;
      this.bob += (Math.min(1, pace / WALK) - this.bob) * Math.min(1, dt * 6);
      if (this.stride > (pace > WALK + 0.6 ? 1.25 : 0.86)) { this.stride = 0; this.onStep?.(pace > WALK + 0.6); }
      this.phase = (this.phase ?? 0) + pace * dt * 3.6;
    } else this.bob += (0 - this.bob) * Math.min(1, dt * 6);
    position.y = this.eye + EYE + Math.sin(this.phase ?? 0) * 0.028 * this.bob;
  }
}
