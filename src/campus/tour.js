import * as THREE from 'three';
import { EYE } from './ground.js';
import { GROUPS } from './places.js';
import { floorTitle, groupRooms, plain } from './rooms.js';

const HOME = { target: [-32, 0, -132], distance: 470, azimuth: 0.16, elevation: 0.80 };
const AREA = { minX: -270, maxX: 205, minZ: -376, maxZ: 84 };
const MAP = { x0: -290, z0: -376, width: 510, depth: 476 };
const calm = matchMedia('(prefers-reduced-motion: reduce)');
const ease = t => t * t * t * (t * (t * 6 - 15) + 10);
const turn = (from, to, t) => from + Math.atan2(Math.sin(to - from), Math.cos(to - from)) * t;
const $ = selector => document.querySelector(selector);
const el = (tag, className, text) => Object.assign(document.createElement(tag), { className, textContent: text ?? '' });

function ribbon(lines, width, material, order) {
  const position = [], along = [], index = [];
  for (const line of lines) {
    let length = 0;
    const base = position.length / 3;
    line.forEach(([x, y, z], i) => {
      const a = line[Math.max(0, i - 1)], b = line[Math.min(line.length - 1, i + 1)];
      const n = Math.hypot(b[0] - a[0], b[2] - a[2]) || 1, sx = -(b[2] - a[2]) / n * width / 2, sz = (b[0] - a[0]) / n * width / 2;
      if (i) length += Math.hypot(x - line[i - 1][0], z - line[i - 1][2]);
      position.push(x + sx, y, z + sz, x - sx, y, z - sz);
      along.push(length, 0, length, 1);
      if (i) { const k = base + i * 2; index.push(k - 2, k - 1, k, k, k - 1, k + 1); }
    });
  }
  const geometry = new THREE.BufferGeometry();
  geometry.setAttribute('position', new THREE.Float32BufferAttribute(position, 3));
  geometry.setAttribute('uv', new THREE.Float32BufferAttribute(along, 2));
  geometry.setIndex(index);
  const mesh = new THREE.Mesh(geometry, material);
  mesh.renderOrder = order;
  mesh.frustumCulled = false;
  return mesh;
}

function pathMaterial({ color, opacity, depthTest, chevron }) {
  return new THREE.ShaderMaterial({
    transparent: true, depthWrite: false, depthTest, side: THREE.DoubleSide, fog: false,
    uniforms: { color: { value: new THREE.Color(color) }, opacity: { value: opacity }, time: { value: 0 } },
    vertexShader: 'varying vec2 at; varying float far; void main(){ at = uv; vec4 v = modelViewMatrix * vec4(position, 1.0); far = -v.z; gl_Position = projectionMatrix * v; }',
    fragmentShader: `varying vec2 at; varying float far; uniform vec3 color; uniform float opacity, time;
      void main(){ float edge = smoothstep(0.0, 0.22, at.y) * smoothstep(1.0, 0.78, at.y); float a = edge * opacity;
        ${chevron ? `float w = fract((at.x + abs(at.y - 0.5) * 1.5) / 2.2 - time * 0.9); a *= 0.16 + 0.84 * smoothstep(0.55, 0.62, w) * smoothstep(1.0, 0.9, w); a *= smoothstep(1.0, 4.0, far) * smoothstep(70.0, 25.0, far);`
    : 'a *= step(0.36, fract(at.x / 5.0));'}
        if (a < 0.004) discard; gl_FragColor = vec4(color, a);
        #include <tonemapping_fragment>
        #include <colorspace_fragment>
      }` });
}

/** Toàn cảnh kiểu VR360: bay lên, bấm mốc để bay xuống, bấm mũi tên trên đường để đi tiếp. */
// Những nơi được giữ tên trước trên toàn cảnh khi các mốc nằm sát nhau.
const LEAD = ['toa-nha', 'cong', 'via-he', 'thu-vien', 'khoa', 'f1', 'san-bong', 'mieu'];
const order = place => LEAD.includes(place.key) ? LEAD.indexOf(place.key) / 100 : place.rank;

export class Tour {
  constructor({ scene, camera, canvas, places, rooms = [], routes, ground, paths, walker, night, onMode, onArrive, onLock, onTap }) {
    Object.assign(this, { scene, camera, canvas, places, rooms, routes, ground, paths, walker, night, onMode, onArrive, onLock, onTap });
    this.byKey = new Map([...places, ...rooms].map(place => [place.key, place]));
    this.blocks = groupRooms(rooms);
    this.roomPins = [];
    this.guiding = false;
    this.air = new THREE.PerspectiveCamera(44, innerWidth / innerHeight, 4, 4200);
    this.orbit = { target: new THREE.Vector3(...HOME.target), distance: HOME.distance, azimuth: HOME.azimuth, elevation: HOME.elevation };
    this.wish = { ...this.orbit, target: this.orbit.target.clone() };
    this.mode = 'loading';
    this.motion = null;
    this.dirty = true;
    this.current = null;
    this.guide = null;
    this.vector = new THREE.Vector3();
    this._routes();
    this._interface();
    this._catalogue();
    this._input();
  }

  get view() { return this.mode === 'aerial' || this.motion?.camera === this.air ? this.air : this.camera; }

  // ---------- Giao diện ----------

  _routes() {
    const lift = line => line.map(([x, y, z]) => [x, y + 0.6, z]);
    this.net = ribbon(Object.values(this.routes).map(lift), 2.1, pathMaterial({ color: 0xffc876, opacity: 0.6, depthTest: false }), 8);
    this.net.visible = false;
    this.scene.add(this.net);
    this.neighbours = new Map(this.places.map(place => [place.key, []]));
    for (const [id, line] of Object.entries(this.routes)) {
      const [a, b] = id.split('|');
      const length = line.slice(1).reduce((sum, p, i) => sum + Math.hypot(p[0] - line[i][0], p[2] - line[i][2]), 0);
      this.neighbours.get(a).push({ key: b, line, length });
      this.neighbours.get(b).push({ key: a, line: [...line].reverse(), length });
    }
  }

  _interface() {
    const pins = $('#pins'), list = $('#place-list');
    for (const [id, group] of Object.entries(GROUPS)) {
      const section = el('section', 'group');
      section.style.setProperty('--tint', group.tint);
      section.append(el('h3', '', group.title));
      for (const place of this.places.filter(place => place.group === id)) {
        const row = el('div', 'place-row');
        const go = el('button', 'place');
        go.type = 'button';
        go.dataset.go = place.key;
        go.append(el('span', 'place-title', place.title));
        const guide = el('button', 'place-guide', 'Chỉ đường');
        guide.type = 'button';
        guide.setAttribute('aria-label', `Chỉ đường tới ${place.title}`);
        go.addEventListener('click', () => this.visit(place.key));
        guide.addEventListener('click', () => this.guideTo(place.key));
        row.append(go, guide);
        section.append(row);
        place.row = row;
        const pin = el('button', `pin rank-${place.rank}`);
        pin.type = 'button';
        pin.dataset.pin = place.key;
        pin.style.setProperty('--tint', group.tint);
        pin.setAttribute('aria-label', `Bay xuống ${place.title}`);
        pin.append(el('span', 'pin-label', place.title), el('i', 'pin-dot'));
        pin.addEventListener('click', () => this.visit(place.key));
        pins.append(pin);
        place.pin = pin;
        place.world = new THREE.Vector3(...place.anchor);
      }
      list.append(section);
    }
    $('#filter').addEventListener('input', () => this._filter());
    $('#overview').addEventListener('click', () => this.rise());
    $('#walk').addEventListener('click', () => this.onLock());
    $('#back-down').addEventListener('click', () => this.descend());
    $('#zoom-in').addEventListener('click', () => this.zoom(0.75));
    $('#zoom-out').addEventListener('click', () => this.zoom(1.33));
    $('#reset-view').addEventListener('click', () => { Object.assign(this.wish, { ...HOME, target: new THREE.Vector3(...HOME.target) }); this.dirty = true; });
    $('#toggle-routes').addEventListener('click', event => {
      this.net.visible = !this.net.visible;
      event.currentTarget.setAttribute('aria-pressed', String(this.net.visible));
      this.dirty = true;
    });
    $('#stop-guide').addEventListener('click', () => this.stopGuide());
    this.hotspots = $('#hotspots');
    this.map = $('#minimap');
    this.pen = this.map.getContext('2d');
    this.picture = new Image();
    this.picture.src = new URL('../../maps/khuon-vien/ban-do.webp', import.meta.url).href;
  }

  // ---------- Danh mục phòng ----------

  _catalogue() {
    const list = $('#room-list');
    $('#tab-rooms').textContent = `Phòng học (${this.rooms.length})`;
    for (const block of this.blocks) {
      const section = el('details', 'block'), head = el('summary', '', block.name);
      section.style.setProperty('--tint', GROUPS[block.group].tint);
      head.append(el('small', '', `${block.rooms.length} phòng`));
      section.append(head);
      block.section = section;
      block.decks = new Map();
      for (const [floor, rooms] of block.floors) {
        const deck = el('div', 'deck'), title = el('button', 'deck-title', floorTitle(floor)), chips = el('div', 'rooms');
        title.type = 'button';
        title.setAttribute('aria-label', `Hiện số phòng ${floorTitle(floor).toLowerCase()} của ${block.name} trên mô hình`);
        title.addEventListener('click', () => this.focus(block, floor));
        for (const room of rooms) {
          const chip = el('button', `room${room.lit ? ' lit' : ''}`, room.code);
          chip.type = 'button';
          chip.dataset.go = room.key;
          chip.title = room.detail;
          chip.setAttribute('aria-label', `${room.title}, ${room.detail}`);
          chip.addEventListener('click', () => (this.guiding ? this.guideTo(room.key) : this.visit(room.key)));
          chips.append(chip);
          room.row = chip;
        }
        deck.append(title, chips);
        section.append(deck);
        block.decks.set(floor, deck);
      }
      section.addEventListener('toggle', () => {
        if (section.open) { if (this.block !== block && !$('#filter').value.trim()) this.focus(block); } else if (this.block === block) this.unfocus();
      });
      list.append(section);
    }
    for (const [id, show] of [['#tab-places', false], ['#tab-rooms', true]]) $(id).addEventListener('click', () => this._tab(show));
    for (const [id, on] of [['#room-visit', false], ['#room-guide', true]]) {
      $(id).addEventListener('click', () => {
        this.guiding = on;
        $('#room-visit').setAttribute('aria-pressed', String(!on));
        $('#room-guide').setAttribute('aria-pressed', String(on));
      });
    }
    this._tab(false);
  }

  _tab(rooms) {
    this.listing = rooms;
    $('#tab-places').setAttribute('aria-pressed', String(!rooms));
    $('#tab-rooms').setAttribute('aria-pressed', String(rooms));
    if (!rooms) this.unfocus();
    this._filter();
  }

  /** Ô tìm quét cả địa điểm lẫn phòng; để trống thì chỉ hiện thẻ đang chọn. */
  _filter() {
    const words = plain($('#filter').value.trim()).split(/\s+/).filter(Boolean), searching = words.length > 0;
    const fits = text => { const hay = plain(text); return words.every(word => hay.includes(word)); };
    let count = 0;
    for (const place of this.places) {
      place.row.hidden = !(searching ? fits(`${place.title} ${place.detail} ${GROUPS[place.group].title}`) : !this.listing);
      if (!place.row.hidden) count++;
    }
    for (const section of $('#place-list').children) section.hidden = !section.querySelector('.place-row:not([hidden])');
    for (const block of this.blocks) {
      let found = 0;
      for (const room of block.rooms) {
        room.row.hidden = !(searching ? fits(`${room.title} ${room.detail}`) : this.listing);
        if (!room.row.hidden) found++;
      }
      for (const [floor, deck] of block.decks) deck.hidden = !block.floors.get(floor).some(room => !room.row.hidden);
      block.section.hidden = !found;
      block.section.open = searching ? found > 0 : block === this.block;
      count += found;
    }
    $('#room-mode').hidden = !this.blocks.some(block => !block.section.hidden);
    $('#no-place').hidden = count > 0;
  }

  /** Đưa máy quay tới một tòa nhà và đặt số phòng của một tầng lên mô hình. */
  focus(block, floor = Math.min(...block.floors.keys())) {
    if (this.block && this.block !== block) { const last = this.block; this.block = null; last.section.open = false; }
    this.block = block;
    if (!this.listing) this._tab(true);
    block.section.open = true;
    this.pinsDue = true;
    if (!block.section.contains(document.activeElement)) block.section.scrollIntoView({ block: 'nearest' });
    this._clearRoomPins();
    for (const [key, deck] of block.decks) deck.classList.toggle('shown', key === floor);
    for (const room of block.floors.get(floor)) {
      const pin = el('button', 'pin rank-1 open room-pin');
      pin.type = 'button';
      pin.style.setProperty('--tint', GROUPS[block.group].tint);
      pin.setAttribute('aria-label', `Vào ${room.title}`);
      pin.append(el('span', 'pin-label', room.code.replace(/^A\d-/, '')), el('i', 'pin-dot'));
      pin.addEventListener('click', () => this.visit(room.key));
      $('#pins').append(pin);
      this.roomPins.push({ pin, world: new THREE.Vector3(...room.anchor), half: room.code.replace(/^A\d-/, '').length * 4 + 11 });
    }
    if (this.mode === 'aerial') {
      const [[x0, x1], , [z0, z1]] = block.box, size = Math.max(x1 - x0, (z1 - z0) * 1.2);
      this.wish.target.set((x0 + x1) / 2, 3, (z0 + z1) / 2);
      this.wish.distance = THREE.MathUtils.clamp(size * 1.75 + 22, 62, 260);
      this.wish.elevation = Math.max(this.wish.elevation, 0.95);
      this.dirty = true;
    }
  }

  unfocus() {
    const block = this.block;
    this.block = null;
    this._clearRoomPins();
    if (block && !$('#filter').value.trim()) block.section.open = false;
    this.dirty = true;
  }

  _clearRoomPins() {
    for (const { pin } of this.roomPins) pin.remove();
    this.roomPins = [];
    for (const block of this.blocks) for (const deck of block.decks.values()) deck.classList.remove('shown');
  }

  /** Bấm thẳng vào một tòa nhà trên mô hình thì mở danh sách phòng của tòa đó. */
  _pick(x, y) {
    const ray = new THREE.Raycaster();
    ray.setFromCamera(new THREE.Vector2(x / innerWidth * 2 - 1, 1 - y / innerHeight * 2), this.air);
    let best = null, near = Infinity;
    for (const block of this.blocks) {
      const [[x0, x1], [y0, y1], [z0, z1]] = block.box;
      const hit = ray.ray.intersectBox(new THREE.Box3(new THREE.Vector3(x0, y0, z0), new THREE.Vector3(x1, y1, z1)), this.vector);
      if (hit && hit.distanceTo(this.air.position) < near) { near = hit.distanceTo(this.air.position); best = block; }
    }
    if (!best || best === this.block) return;
    this.focus(best);
    best.section.scrollIntoView({ block: 'start', behavior: calm.matches ? 'auto' : 'smooth' });
  }

  _input() {
    const pointers = new Map();
    let pinch = 0, press = null;
    this.canvas.addEventListener('contextmenu', event => event.preventDefault());
    this.canvas.addEventListener('pointerdown', event => {
      if (document.pointerLockElement) return;
      pointers.set(event.pointerId, { x: event.clientX, y: event.clientY, pan: event.button === 2 || event.shiftKey });
      press = pointers.size === 1 && event.button === 0 ? { x: event.clientX, y: event.clientY } : null;
      this.canvas.setPointerCapture(event.pointerId);
    });
    this.canvas.addEventListener('pointermove', event => {
      const pointer = pointers.get(event.pointerId);
      if (!pointer || document.pointerLockElement || this.motion) return;
      const dx = event.clientX - pointer.x, dy = event.clientY - pointer.y;
      pointer.x = event.clientX; pointer.y = event.clientY;
      if (this.mode !== 'aerial') { this.walker.look(dx * 0.0042, dy * 0.0042); return; }
      if (pointers.size === 2) {
        const [a, b] = [...pointers.values()], gap = Math.hypot(a.x - b.x, a.y - b.y);
        if (pinch) this.zoom(pinch / gap);
        pinch = gap;
        this._pan(dx / 2, dy / 2);
      } else if (pointer.pan) this._pan(dx, dy);
      else {
        this.wish.azimuth -= dx * 0.0052;
        this.wish.elevation = THREE.MathUtils.clamp(this.wish.elevation + dy * 0.004, 0.2, 1.5);
      }
      this.dirty = true;
    });
    this.canvas.addEventListener('pointerup', event => {
      if (press && !this.motion && !document.pointerLockElement && Math.hypot(event.clientX - press.x, event.clientY - press.y) < 5) {
        if (this.mode === 'aerial') this._pick(event.clientX, event.clientY);
        else if (this.mode === 'ground') this.onTap?.(event.clientX, event.clientY);
      }
      press = null;
    });
    for (const type of ['pointerup', 'pointercancel', 'lostpointercapture']) this.canvas.addEventListener(type, event => { pointers.delete(event.pointerId); pinch = 0; });
    this.canvas.addEventListener('wheel', event => {
      if (this.mode !== 'aerial') return;
      event.preventDefault();
      this.zoom(Math.exp(THREE.MathUtils.clamp(event.deltaY, -160, 160) * 0.0018));
    }, { passive: false });
    addEventListener('keydown', event => {
      if (event.repeat || event.ctrlKey || event.metaKey || event.altKey || /INPUT|TEXTAREA|SELECT/.test(event.target.tagName) || this.mode === 'loading') return;
      if (event.code === 'KeyM') { event.preventDefault(); if (this.mode === 'aerial') this.descend(); else this.rise(); }
      if (event.code === 'Escape' && !$('#guide').hidden && !document.pointerLockElement) this.stopGuide();
      if (this.mode !== 'aerial') return;
      if (event.code === 'Equal' || event.code === 'NumpadAdd') this.zoom(0.75);
      if (event.code === 'Minus' || event.code === 'NumpadSubtract') this.zoom(1.33);
      const step = { ArrowLeft: [0.16, 0], ArrowRight: [-0.16, 0], ArrowUp: [0, 0.1], ArrowDown: [0, -0.1] }[event.code];
      if (step && !event.target.closest('button,a')) {
        event.preventDefault();
        this.wish.azimuth += step[0];
        this.wish.elevation = THREE.MathUtils.clamp(this.wish.elevation + step[1], 0.2, 1.5);
        this.dirty = true;
      }
    });
  }

  _pan(dx, dy) {
    const { azimuth, distance, target } = this.wish, size = distance * 0.0011;
    target.x = THREE.MathUtils.clamp(target.x - (Math.cos(azimuth) * dx + Math.sin(azimuth) * dy) * size, AREA.minX, AREA.maxX);
    target.z = THREE.MathUtils.clamp(target.z + (Math.sin(azimuth) * dx - Math.cos(azimuth) * dy) * size, AREA.minZ, AREA.maxZ);
  }

  zoom(factor) {
    if (this.mode !== 'aerial') return;
    this.wish.distance = THREE.MathUtils.clamp(this.wish.distance * factor, 55, 760);
    this.dirty = true;
  }

  resize() {
    this.air.aspect = innerWidth / innerHeight;
    // Màn hình hẹp cần lùi xa hơn để thấy đủ chiều ngang khuôn viên.
    this.reach = Math.max(1, 1.25 / this.air.aspect);
    this.air.clearViewOffset();
    if (innerWidth > 900) this.air.setViewOffset(innerWidth, innerHeight, -150, 0, innerWidth, innerHeight);
    this.air.updateProjectionMatrix();
    this.dirty = true;
  }

  _orbitPose(orbit, position = new THREE.Vector3()) {
    const flat = Math.cos(orbit.elevation) * orbit.distance * this.reach;
    return position.set(orbit.target.x + Math.sin(orbit.azimuth) * flat, orbit.target.y + Math.sin(orbit.elevation) * orbit.distance * this.reach, orbit.target.z + Math.cos(orbit.azimuth) * flat);
  }

  // ---------- Chế độ ----------

  setMode(mode) {
    this.mode = mode;
    document.body.dataset.mode = mode;
    this.net.visible = mode === 'aerial' && $('#toggle-routes').getAttribute('aria-pressed') === 'true';
    this.walker.enabled = mode === 'ground';
    if (mode !== 'ground') this.walker.stop();
    this.night.setAerial(mode === 'aerial');
    this.night.mix(mode === 'aerial' ? 1 : 0);
    this.dirty = true;
    this.pinsDue = true; // khung hình kết thúc cú bay chưa đặt ghim, để khung sau đặt
    this.onMode(mode);
  }

  start(key) {
    if (this.byKey.has(key)) { this.arrive(this.byKey.get(key)); return; }
    this.walker.place(this.byKey.get('toa-nha').position, 0, 0.2);
    this.setMode('aerial');
    if (!calm.matches) { this.orbit.distance = 620; this.orbit.azimuth = -0.35; }
  }

  rise() {
    if (this.mode === 'aerial' || this.motion || this.mode === 'loading') return;
    if (document.pointerLockElement) document.exitPointerLock();
    const { x, z } = this.camera.position;
    Object.assign(this.wish, { distance: 300, elevation: 0.86, azimuth: this.camera.rotation.y });
    this.wish.target.set(THREE.MathUtils.clamp(x, AREA.minX, AREA.maxX), 0, THREE.MathUtils.clamp(z, AREA.minZ, AREA.maxZ));
    Object.assign(this.orbit, { ...this.wish, target: this.wish.target.clone() });
    const from = { position: this.camera.position.clone(), quaternion: this.camera.quaternion.clone(), fov: this.camera.fov };
    const end = this._orbitPose(this.orbit);
    this._fly(from, { position: end, quaternion: this._facing(end, this.orbit.target), fov: this.air.fov }, 1.5, 1, () => this.setMode('aerial'));
  }

  /** Trở lại đúng chỗ người chơi đang đứng. */
  descend() {
    if (this.mode !== 'aerial' || this.motion) return;
    this._land({ position: this.camera.position.clone(), quaternion: this.camera.quaternion.clone(), fov: this.camera.fov }, () => this.setMode('ground'));
  }

  visit(key) {
    const place = this.byKey.get(key);
    if (!place || this.motion || this.mode === 'loading') return;
    if (document.pointerLockElement) document.exitPointerLock();
    const [x, y, z] = place.position;
    const pose = { position: new THREE.Vector3(x, y, z), quaternion: new THREE.Quaternion().setFromEuler(new THREE.Euler(place.pitch, place.yaw, 0, 'YXZ')), fov: this.camera.fov };
    if (this.mode === 'aerial') this._land(pose, () => this.arrive(place));
    else this._fly({ position: this.camera.position.clone(), quaternion: this.camera.quaternion.clone(), fov: this.camera.fov }, pose, 2, 0, () => this.arrive(place), true);
  }

  arrive(place) {
    this.walker.place(place.position, place.yaw, place.pitch);
    this.setMode('ground');
    this._select(place);
    this.onArrive(place);
  }

  _select(place) {
    if (this.current === place) return;
    this.current = place;
    $('#card-group').textContent = place.room ? place.building : GROUPS[place.group].title;
    $('#card-title').textContent = place.title;
    $('#card-detail').textContent = place.detail;
    $('#card').style.setProperty('--tint', GROUPS[place.group].tint);
    for (const other of this.byKey.values()) other.row.classList.toggle('here', other === place);
    this.hotspots.replaceChildren();
    const near = $('#nearby');
    near.replaceChildren();
    this.arrows = (this.neighbours.get(place.key) ?? []).map(({ key, line, length }) => {
      const other = this.byKey.get(key), label = `${Math.round(length)} m`;
      const spot = el('button', 'hotspot');
      spot.type = 'button';
      spot.style.setProperty('--tint', GROUPS[other.group].tint);
      spot.setAttribute('aria-label', `Đi tới ${other.title}, ${label}`);
      spot.innerHTML = '<svg viewBox="0 0 48 34" aria-hidden="true"><path d="M4 26 24 8l20 18"/><path d="M12 31 24 20l12 11"/></svg>';
      const caption = el('span', 'hotspot-label', other.title);
      caption.append(el('small', '', label));
      spot.append(caption);
      const chip = el('button', 'chip', other.title);
      chip.type = 'button';
      chip.append(el('small', '', label));
      for (const button of [spot, chip]) button.addEventListener('click', () => this.glide(line, other));
      this.hotspots.append(spot);
      near.append(chip);
      let left = Math.min(7.5, length * 0.55), point = line[0];
      for (let i = 1; i < line.length; i++) {
        const [a, b] = [line[i - 1], line[i]], part = Math.hypot(b[0] - a[0], b[2] - a[2]);
        if (left <= part || i === line.length - 1) { const t = Math.min(1, left / (part || 1)); point = a.map((v, k) => v + (b[k] - v) * t); break; }
        left -= part;
      }
      return { spot, world: new THREE.Vector3(point[0], point[1] + 0.05, point[2]) };
    });
    // Phòng cùng tầng ở gần; trong phòng thì thêm lối ra điểm tham quan gần nhất.
    const [x, y, z] = place.position, gap = other => Math.hypot(other.position[0] - x, other.position[2] - z) + Math.abs(other.position[1] - y) * 6;
    const closest = (pool, count, limit) => pool.filter(other => other !== place && gap(other) < limit).sort((a, b) => gap(a) - gap(b)).slice(0, count);
    for (const other of [...closest(this.rooms, place.room ? 4 : 3, place.room ? 45 : 26), ...(place.room ? closest(this.places, 1, 90) : [])]) {
      const chip = el('button', `chip${other.room ? ' chip-room' : ''}`, other.title);
      chip.type = 'button';
      chip.addEventListener('click', () => this.walkTo(other));
      near.append(chip);
    }
  }

  /** Lướt tới một điểm gần đó theo đường đi bộ thật; xa quá thì bay. */
  walkTo(place) {
    if (this.motion || this.mode !== 'ground') return;
    const { x, z } = this.camera.position, [gx, gy, gz] = place.position;
    const line = Math.hypot(gx - x, gz - z) < 60 && this.paths.find([x, this.walker.feet, z], [gx, this.ground.height(gx, gz, gy - EYE), gz]);
    const length = line ? line.slice(1).reduce((sum, p, i) => sum + Math.hypot(p[0] - line[i][0], p[2] - line[i][2]), 0) : Infinity;
    if (length < 110) this.glide(line, place); else this.visit(place.key);
  }

  // ---------- Chuyển động ----------

  _facing(eye, target) {
    return new THREE.Quaternion().setFromRotationMatrix(new THREE.Matrix4().lookAt(eye, target, new THREE.Vector3(0, 1, 0)));
  }

  _land(pose, done) {
    const from = { position: this.air.position.clone(), quaternion: this.air.quaternion.clone(), fov: this.air.fov };
    this._fly(from, pose, 2.3, 0, done);
  }

  /** `hop` bay vọt lên rồi hạ xuống khi đổi điểm từ mặt đất. */
  _fly(from, to, seconds, aerial, done, hop = false) {
    if (calm.matches) { done(); return; }
    const start = this.mode === 'aerial' ? 1 : 0;
    document.body.dataset.mode = 'fly';
    this.walker.enabled = false;
    this.walker.stop();
    this.net.visible = false;
    if (aerial || start) this.night.setAerial(true);
    const flat = Math.hypot(from.position.x - to.position.x, from.position.z - to.position.z);
    const a = from.position.clone(), d = to.position.clone();
    const lift = hop ? Math.min(150, 34 + flat * 0.42) : 0;
    const b = a.clone().lerp(d, hop ? 0.04 : 0.45), c = d.clone().lerp(a, hop ? 0.04 : 0.03);
    b.y = hop ? a.y + lift : THREE.MathUtils.lerp(a.y, d.y, aerial ? 0.9 : 0.35);
    c.y = hop ? d.y + lift : THREE.MathUtils.lerp(d.y, a.y, aerial ? 0.05 : 0.16);
    const curve = new THREE.CubicBezierCurve3(a, b, c, d);
    const down = hop ? this._facing(new THREE.Vector3(a.x, 60, a.z), new THREE.Vector3(d.x, 0, d.z + 0.01)) : null;
    this.motion = { camera: this.air, time: 0, seconds, step: t => {
      const k = ease(t);
      curve.getPoint(k, this.air.position);
      if (hop) {
        if (k < 0.35) this.air.quaternion.slerpQuaternions(from.quaternion, down, k / 0.35);
        else if (k < 0.6) this.air.quaternion.copy(down);
        else this.air.quaternion.slerpQuaternions(down, to.quaternion, (k - 0.6) / 0.4);
      } else this.air.quaternion.slerpQuaternions(from.quaternion, to.quaternion, aerial ? k : ease(Math.min(1, t * 1.08)));
      this.air.fov = THREE.MathUtils.lerp(from.fov, to.fov, k);
      this.air.near = this.air.position.y < 25 ? 0.12 : 4;
      if (innerWidth > 900) this.air.setViewOffset(innerWidth, innerHeight, -150 * THREE.MathUtils.lerp(start, aerial, k), 0, innerWidth, innerHeight);
      this.air.updateProjectionMatrix();
      this.night.mix(THREE.MathUtils.lerp(start, aerial, k));
    }, done: () => { this.air.fov = 44; this.air.near = 4; this.resize(); done(); } };
    this.dirty = true;
  }

  /** Lướt dọc tuyến đi bộ tới điểm kế bên, như mũi tên trong tour VR360. */
  glide(line, place) {
    if (this.motion || this.mode !== 'ground') return;
    const { x, z } = this.camera.position;
    const near = Math.hypot(line[0][0] - x, line[0][2] - z) < 9;
    const track = near ? [[x, this.walker.feet, z], ...line.slice(1)] : line;
    if (!near || calm.matches) { this.visit(place.key); return; }
    const marks = [0];
    for (let i = 1; i < track.length; i++) marks.push(marks[i - 1] + Math.hypot(track[i][0] - track[i - 1][0], track[i][2] - track[i - 1][2]));
    const total = marks.at(-1);
    const at = distance => {
      let i = 1;
      while (i < track.length - 1 && marks[i] < distance) i++;
      const t = THREE.MathUtils.clamp((distance - marks[i - 1]) / ((marks[i] - marks[i - 1]) || 1), 0, 1);
      return track[i - 1].map((v, k) => v + (track[i][k] - v) * t);
    };
    this.walker.enabled = false;
    this.walker.stop();
    document.body.dataset.mode = 'fly';
    let yaw = this.camera.rotation.y, pitch = this.camera.rotation.x, feet = this.walker.feet;
    this.motion = { camera: this.camera, time: 0, seconds: THREE.MathUtils.clamp(total / 15, 1.1, 7), step: (t, dt) => {
      const s = (t * t * (3 - 2 * t)) * total, here = at(s), ahead = at(Math.min(total, s + 5));
      const heading = total - s > 2.5 ? Math.atan2(here[0] - ahead[0], here[2] - ahead[2]) : place.yaw;
      yaw = turn(yaw, heading, 1 - Math.exp(-dt * 5));
      pitch += ((total - s > 2.5 ? 0 : place.pitch) - pitch) * (1 - Math.exp(-dt * 4));
      feet += (this.ground.height(here[0], here[2], here[1] + 0.05) - feet) * (1 - Math.exp(-dt * 12));
      this.camera.position.set(here[0], feet + EYE, here[2]);
      this.camera.rotation.set(pitch, yaw, 0, 'YXZ');
    }, done: () => {
      this.walker.place([track.at(-1)[0], track.at(-1)[1] + EYE, track.at(-1)[2]], yaw, pitch);
      this.setMode('ground');
      this._select(place);
      this.onArrive(place);
      this.settle = { yaw: place.yaw, pitch: place.pitch, time: 0 };
    } };
  }

  // ---------- Chỉ đường ----------

  guideTo(key) {
    const place = this.byKey.get(key);
    if (!place) return;
    if (this.mode === 'aerial') this.descend();
    this._draw(place);
  }

  _draw(place) {
    const { x, z } = this.camera.position, [gx, gy, gz] = place.position;
    const line = this.paths.find([x, this.walker.feet, z], [gx, this.ground.height(gx, gz, gy - EYE), gz]);
    this.stopGuide();
    if (!line) { $('#guide-text').textContent = `Không có đường đi bộ tới ${place.title} từ đây.`; $('#guide').hidden = false; return; }
    const dense = [line[0]];
    for (let i = 1; i < line.length; i++) {
      const [a, b] = [line[i - 1], line[i]], n = Math.max(1, Math.ceil(Math.hypot(b[0] - a[0], b[2] - a[2]) / 1.5));
      for (let k = 1; k <= n; k++) dense.push(a.map((v, j) => v + (b[j] - v) * k / n));
    }
    // Dựa vào cao độ của từng điểm trên đường để vạch bám đúng tầng và bậc thang.
    for (const p of dense) p[1] = this.ground.height(p[0], p[2], p[1] + 0.05) + 0.1;
    this.guide = { place, line: dense, mesh: ribbon([dense], 0.9, pathMaterial({ color: 0xffb648, opacity: 0.95, depthTest: true, chevron: true }), 4) };
    this.scene.add(this.guide.mesh);
    $('#guide').hidden = false;
    this._guideText();
  }

  _guideText() {
    const { x, z } = this.camera.position, { line, place } = this.guide;
    let best = 0, gap = Infinity;
    line.forEach((p, i) => { const d = Math.hypot(p[0] - x, p[2] - z, (p[1] - this.walker.feet) * 2); if (d < gap) { gap = d; best = i; } });
    let rest = 0;
    for (let i = best + 1; i < line.length; i++) rest += Math.hypot(line[i][0] - line[i - 1][0], line[i][2] - line[i - 1][2]);
    if (rest + gap < 4) { this.stopGuide(); this._select(place); this.onArrive(place); return; }
    if (gap > 14) { this._draw(place); return; }
    const text = `Tới ${place.title}: còn ${Math.round(rest + gap)} m`;
    if ($('#guide-text').textContent !== text) $('#guide-text').textContent = text;
  }

  stopGuide() {
    if (this.guide) { this.scene.remove(this.guide.mesh); this.guide.mesh.geometry.dispose(); this.guide.mesh.material.dispose(); }
    this.guide = null;
    $('#guide').hidden = true;
  }

  // ---------- Mỗi khung hình ----------

  update(dt) {
    if (this.motion) {
      const motion = this.motion;
      motion.time += dt;
      motion.step(Math.min(1, motion.time / motion.seconds), dt);
      if (motion.time >= motion.seconds) { this.motion = null; motion.done(); }
      this.dirty = true;
      return;
    }
    if (this.mode === 'aerial') {
      const k = calm.matches ? 1 : 1 - Math.exp(-dt * 7);
      const { orbit, wish } = this;
      const change = Math.abs(wish.distance - orbit.distance) * 0.01 + Math.abs(wish.azimuth - orbit.azimuth) + Math.abs(wish.elevation - orbit.elevation) + wish.target.distanceTo(orbit.target) * 0.01;
      if (change > 0.0006) this.dirty = true;
      for (const key of ['distance', 'azimuth', 'elevation']) orbit[key] += (wish[key] - orbit[key]) * k;
      orbit.target.lerp(wish.target, k);
      this._orbitPose(orbit, this.air.position);
      this.air.lookAt(orbit.target);
      this.air.updateMatrixWorld();
      if (this.dirty || this.pinsDue) { this._placePins(); this.pinsDue = false; }
      return;
    }
    if (this.mode !== 'ground') return;
    if (this.settle) {
      this.settle.time += dt;
      if (this.settle.time > 1.2 || this.walker.moving) this.settle = null;
      else {
        const k = 1 - Math.exp(-dt * 5), { rotation } = this.camera;
        rotation.y = turn(rotation.y, this.settle.yaw, k);
        rotation.x += (this.settle.pitch - rotation.x) * k;
      }
    }
    const { x, y, z } = this.camera.position;
    this.tick = (this.tick ?? 0) + dt;
    if (this.tick > 0.3) {
      this.tick = 0;
      const inside = this.rooms.find(({ box }) => box && x > box[0] && x < box[1] && z > box[2] && z < box[3] && y > box[4] && y < box[5]);
      let best = inside ?? null, gap = inside ? -1 : 15;
      if (!inside) for (const place of this.places) {
        const d = Math.hypot(place.position[0] - x, place.position[2] - z) + Math.abs(place.position[1] - y) * 6;
        if (d < gap) { gap = d; best = place; }
      }
      if (best && best !== this.current) { this._select(best); this.onArrive(best, true); }
      if (this.guide) this._guideText();
    }
    if (this.guide) this.guide.mesh.material.uniforms.time.value += dt;
    if (!document.pointerLockElement) this._placeHotspots();
    this._drawMap();
  }

  _placePins() {
    const w = innerWidth, h = innerHeight, narrow = w <= 900;
    const wide = narrow ? 0 : 318, floor = narrow ? h * .66 : h;
    // Chừa chỗ cho cụm nút phóng to ở góc dưới bên phải.
    const taken = [[w - (narrow ? 196 : 300), w, floor - 62, floor]];
    const spots = this.places.map(place => {
      const p = this.vector.copy(place.world).project(this.air);
      return { place, x: (p.x + 1) * w / 2, y: (1 - p.y) * h / 2, z: p.z };
    }).sort((a, b) => order(a.place) - order(b.place) || a.z - b.z);
    for (const { pin, world, half } of this.roomPins) {
      const p = this.vector.copy(world).project(this.air), x = (p.x + 1) * w / 2, y = (1 - p.y) * h / 2;
      pin.hidden = !(p.z < 1 && x > wide + 12 && x < w - 12 && y > 64 && y < floor - 40);
      if (pin.hidden) continue;
      pin.style.transform = `translate(${x.toFixed(1)}px, ${y.toFixed(1)}px)`;
      taken.push([x - half, x + half, y - 40, y + 8]);
    }
    const main = spots.filter(s => s.place.rank === 1 && s.z < 1);
    for (const { place, x, y, z } of spots) {
      // Mốc rơi trúng tên của mốc khác thì ẩn, phóng to sẽ hiện lại. Mốc chính luôn hiện.
      const lead = LEAD.includes(place.key);
      const covered = !(lead && !this.roomPins.length) && taken.some(t => x > t[0] - 6 && x < t[1] + 6 && y > t[2] - 6 && y < t[3] + 6);
      const visible = z < 1 && !covered && x > wide + 12 && x < w - 12 && y > 64 && y < floor - (narrow ? 12 : 24);
      place.pin.hidden = !visible;
      if (!visible) continue;
      place.pin.style.transform = `translate(${x.toFixed(1)}px, ${y.toFixed(1)}px)`;
      const half = place.title.length * 3.7 + 13;
      const allowed = place.rank === 1 || this.orbit.distance < (place.rank === 2 ? 380 : 210);
      const fits = (box, dots) => box[0] > wide + 6 && box[1] < w - 6 && box[2] > 60 && box[3] < floor - 6
        && !taken.some(t => box[0] < t[1] && box[1] > t[0] && box[2] < t[3] && box[3] > t[2])
        && !dots.some(s => s.place !== place && s.x > box[0] - 8 && s.x < box[1] + 8 && s.y > box[2] - 8 && s.y < box[3] + 8);
      // Tên nằm trên chấm; phía trên chật thì xuống dưới.
      const above = [x - half, x + half, y - 42, y - 10], below = [x - half, x + half, y + 10, y + 42];
      let box = null;
      if (allowed) box = [above, below].find(b => fits(b, main)) ?? (lead ? [above, below].find(b => fits(b, main.filter(s => LEAD.includes(s.place.key)))) : null);
      place.pin.classList.toggle('open', !!box);
      place.pin.classList.toggle('below', box === below);
      taken.push([x - 9, x + 9, y - 9, y + 9]);
      if (box) taken.push(box);
    }
  }

  _placeHotspots() {
    const away = this.current ? Math.hypot(this.current.position[0] - this.camera.position.x, this.current.position[2] - this.camera.position.z) : Infinity;
    this.hotspots.hidden = away > 9;
    if (away > 9) return;
    this.camera.updateMatrixWorld();
    const taken = [];
    for (const { spot, world } of this.arrows) {
      const p = this.vector.copy(world).project(this.camera);
      const visible = p.z < 1 && Math.abs(p.x) < 0.96 && Math.abs(p.y) < 0.94;
      spot.hidden = !visible;
      if (!visible) continue;
      const x = THREE.MathUtils.clamp((p.x + 1) * innerWidth / 2, 90, innerWidth - 90);
      let y = Math.min((1 - p.y) * innerHeight / 2, innerHeight - 62);
      while (taken.some(([a, b]) => Math.abs(a - x) < 130 && Math.abs(b - y) < 74)) y -= 76;
      taken.push([x, y]);
      spot.style.transform = `translate(${x.toFixed(1)}px, ${y.toFixed(1)}px)`;
    }
  }

  _drawMap() {
    if (this.map.hidden || !this.picture.complete || !this.picture.naturalWidth) return;
    const { pen, map, picture } = this, size = map.width, span = 170;
    const { x, z } = this.camera.position, scale = size / span;
    pen.setTransform(1, 0, 0, 1, 0, 0);
    pen.fillStyle = '#0b0f14';
    pen.fillRect(0, 0, size, size);
    pen.translate(size / 2, size / 2);
    pen.scale(scale, scale);
    pen.translate(-x, -z);
    pen.drawImage(picture, MAP.x0, MAP.z0, MAP.width, MAP.depth);
    if (this.guide) {
      pen.strokeStyle = '#ffb648';
      pen.lineWidth = 2.6;
      pen.lineJoin = 'round';
      pen.beginPath();
      this.guide.line.forEach((p, i) => (i ? pen.lineTo(p[0], p[2]) : pen.moveTo(p[0], p[2])));
      pen.stroke();
    }
    for (const place of this.places) {
      pen.fillStyle = GROUPS[place.group].tint;
      pen.globalAlpha = place.rank === 1 ? 1 : 0.6;
      pen.beginPath();
      pen.arc(place.position[0], place.position[2], place.rank === 1 ? 2.4 : 1.5, 0, 7);
      pen.fill();
    }
    pen.globalAlpha = 1;
    pen.translate(x, z);
    pen.rotate(-this.camera.rotation.y);
    const beam = pen.createRadialGradient(0, 0, 2, 0, 0, 34);
    beam.addColorStop(0, '#fff4d08c');
    beam.addColorStop(1, '#fff4d000');
    pen.fillStyle = beam;
    pen.beginPath();
    pen.moveTo(0, 0);
    pen.arc(0, 0, 34, -Math.PI / 2 - 0.55, -Math.PI / 2 + 0.55);
    pen.fill();
    pen.fillStyle = '#ffffff';
    pen.beginPath();
    pen.moveTo(0, -5); pen.lineTo(3.6, 4); pen.lineTo(0, 2); pen.lineTo(-3.6, 4);
    pen.fill();
  }
}
