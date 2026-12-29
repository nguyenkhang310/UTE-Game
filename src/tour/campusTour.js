import * as THREE from 'three';
import { CAMPUS_MAPS, mapURL } from './campusTourData.js';

/** Shared aerial navigator. Uses a separate camera: walking position is never
 * lifted into the air, so floors, collisions and the Khu B loop remain intact. */
export class CampusTour {
  constructor({ mapId, scene, camera, canvas, views = new Map(), onVisit, onMode, onInvalidate }) {
    this.config = CAMPUS_MAPS[mapId];
    this.mapId = mapId;
    this.scene = scene;
    this.groundCamera = camera;
    this.canvas = canvas;
    this.onVisit = onVisit;
    this.onMode = onMode;
    this.onInvalidate = onInvalidate;
    this.active = false;
    this.walking = false;
    this.dirty = true;
    this.selected = null;
    this.zoom = 1;
    this.azimuth = 0;
    this.elevation = this.config.elevation;
    this.target = new THREE.Vector3(...this.config.target);
    this.camera = new THREE.PerspectiveCamera(48, innerWidth / innerHeight, .5, 1100);
    this.projected = new THREE.Vector3();
    this.points = this.config.points.flatMap(definition => {
      const view = views.get(definition.key);
      if (!view && !definition.position) return [];
      return [{ ...definition, position: view?.position.clone() || new THREE.Vector3(...definition.position),
        yaw: view?.yaw ?? definition.yaw ?? 0, pitch: view?.pitch ?? 0 }];
    });
    this.buildUI();
    this.buildRoutes();
    this.bindInput();
    this.resize();
    const initial = new URL(location.href).searchParams.get('view');
    if (this.points.some(point => point.key === initial)) this.visit(initial);
    else this.showOverview();
  }

  buildUI() {
    const shell = document.createElement('section');
    shell.className = 'campus-tour';
    shell.setAttribute('aria-label', 'Khám phá khuôn viên');
    shell.innerHTML = `
      <header class="tour-header">
        <a class="tour-brand" href="${new URL('../../maps/index.html', import.meta.url).href}"><img src="${new URL('../../assets/hcmute-logo-nho.png', import.meta.url).href}" alt="" width="40" height="40"><span>HCMUTE</span><small>CHỌN BẢN ĐỒ ↗</small></a>
        <nav class="tour-maps" aria-label="Chuyển khu vực"></nav>
        <button class="tour-overview" type="button">↗ Toàn cảnh <kbd>M</kbd></button>
      </header>
      <div class="tour-pins" aria-label="Các điểm trên mô hình"></div>
      <aside class="tour-sidebar" aria-label="Chọn điểm tham quan">
        <p class="tour-eyebrow">ĐIỂM THAM QUAN</p>
        <h2></h2><div class="tour-stops"></div>
      </aside>
      <div class="tour-tools" aria-label="Điều khiển toàn cảnh">
        <button type="button" data-action="in" aria-label="Phóng to">+</button>
        <button type="button" data-action="out" aria-label="Thu nhỏ">−</button>
        <button type="button" data-action="reset">Góc ban đầu</button>
        <button type="button" data-action="routes" aria-pressed="true">Đường đi</button>
      </div>
      <div class="tour-caption"><p class="tour-eyebrow">TOÀN CẢNH 3D</p><h2></h2><p class="tour-description"></p>
        <p class="tour-help">Kéo để xoay · Cuộn để phóng to · Bấm mốc để xuống xem</p>
        <button class="tour-return" type="button">↙ Về vị trí đang đứng</button>
      </div>
      <p class="tour-walk-hint">WASD di chuyển${this.mapId === 'khu-b' ? ' · Space nhảy' : ''} · F đèn pin · Esc tạm dừng · M toàn cảnh</p>
      <a class="tour-portal" hidden><span></span><small>Bấm để chuyển khu · Khi đi bộ nhấn G</small></a>
      <p class="tour-status" role="status" aria-live="polite"></p>`;
    document.body.append(shell);
    this.shell = shell;
    this.pins = shell.querySelector('.tour-pins');
    this.leaders = document.createElementNS('http://www.w3.org/2000/svg', 'svg');
    this.leaders.classList.add('tour-leaders');
    this.leaders.setAttribute('aria-hidden', 'true');
    this.pins.append(this.leaders);
    this.sidebar = shell.querySelector('.tour-sidebar');
    this.caption = shell.querySelector('.tour-caption');
    this.tools = shell.querySelector('.tour-tools');
    this.overviewButton = shell.querySelector('.tour-overview');
    this.status = shell.querySelector('.tour-status');
    this.portal = shell.querySelector('.tour-portal');
    this.caption.querySelector('h2').textContent = this.config.title;
    this.caption.querySelector('.tour-description').textContent = this.config.description;
    this.sidebar.querySelector('h2').textContent = this.config.title;
    for (const [id, map] of Object.entries(CAMPUS_MAPS)) {
      const link = document.createElement('a');
      link.href = mapURL(id);
      link.textContent = map.title;
      if (id === this.mapId) link.setAttribute('aria-current', 'page');
      shell.querySelector('.tour-maps').append(link);
    }
    this.points.forEach((point, index) => {
      const button = document.createElement('button');
      button.type = 'button';
      button.className = 'tour-stop';
      button.dataset.stop = point.key;
      button.innerHTML = `<span class="tour-number">${index + 1}</span><span></span><span aria-hidden="true">↗</span>`;
      button.children[1].textContent = point.title;
      button.title = point.detail;
      button.addEventListener('click', () => this.visit(point.key));
      shell.querySelector('.tour-stops').append(button);
      const pin = document.createElement('button');
      pin.type = 'button';
      pin.className = 'tour-pin';
      pin.dataset.pin = point.key;
      pin.setAttribute('aria-label', `Xuống xem ${point.title}`);
      pin.innerHTML = `<span class="tour-pin-label"></span><span class="tour-pin-number">${index + 1}</span><i></i>`;
      pin.firstElementChild.textContent = point.title;
      pin.addEventListener('click', () => this.visit(point.key));
      this.pins.append(pin);
      point.pin = pin;
      point.leader = document.createElementNS('http://www.w3.org/2000/svg', 'line');
      this.leaders.append(point.leader);
      point.button = button;
      point.anchor = point.anchor ? new THREE.Vector3(...point.anchor) : point.position.clone();
    });
    this.overviewButton.addEventListener('click', () => this.showOverview());
    shell.querySelector('.tour-return').addEventListener('click', () => this.leaveOverview());
    this.tools.addEventListener('click', event => {
      const action = event.target.closest('[data-action]')?.dataset.action;
      if (action === 'in') this.zoomBy(.8);
      if (action === 'out') this.zoomBy(1.25);
      if (action === 'reset') { this.zoom = 1; this.azimuth = 0; this.elevation = this.config.elevation; this.resize(); }
      if (action === 'routes') {
        this.routes.visible = !this.routes.visible;
        event.target.setAttribute('aria-pressed', String(this.routes.visible));
        this.invalidate();
      }
    });
  }

  buildRoutes() {
    this.routes = new THREE.Group();
    this.routes.name = 'Tour · itinéraires';
    const material = new THREE.LineDashedMaterial({ color: 0x75f0df, dashSize: 1.3, gapSize: .7,
      depthTest: false, transparent: true, opacity: .9, fog: false });
    for (const route of this.config.routes) {
      const geometry = new THREE.BufferGeometry().setFromPoints(route.map(([x,z]) => new THREE.Vector3(x,.22,z)));
      const line = new THREE.Line(geometry, material);
      line.computeLineDistances();
      line.renderOrder = 10;
      this.routes.add(line);
    }
    this.scene.add(this.routes);
    this.routes.visible = false;
    this.showRoutes = true;
  }

  bindInput() {
    let drag = null;
    this.canvas.addEventListener('pointerdown', event => {
      if (this.walking || event.button !== 0) return;
      drag = { id: event.pointerId, x: event.clientX, y: event.clientY };
      this.canvas.setPointerCapture(event.pointerId);
    });
    this.canvas.addEventListener('pointermove', event => {
      if (!drag || event.pointerId !== drag.id || this.walking) return;
      const dx = event.clientX - drag.x, dy = event.clientY - drag.y;
      drag.x = event.clientX; drag.y = event.clientY;
      if (this.active) {
        this.azimuth -= dx * .006;
        this.elevation = THREE.MathUtils.clamp(this.elevation + dy * .004, .48, 1.48);
        this.updateCamera();
      } else {
        this.groundCamera.rotation.order = 'YXZ';
        this.groundCamera.rotation.y -= dx * .004;
        this.groundCamera.rotation.x = THREE.MathUtils.clamp(this.groundCamera.rotation.x - dy * .004, -1.4, 1.4);
        this.invalidate();
      }
    });
    for (const type of ['pointerup','pointercancel','lostpointercapture']) {
      this.canvas.addEventListener(type, () => { drag = null; });
    }
    this.canvas.addEventListener('wheel', event => {
      if (!this.active) return;
      event.preventDefault();
      this.zoomBy(Math.exp(THREE.MathUtils.clamp(event.deltaY, -150, 150) * .002));
    }, { passive: false });
    window.addEventListener('resize', () => this.resize());
    window.addEventListener('blur', () => { drag = null; });
    window.addEventListener('keydown', event => {
      if (event.repeat || event.ctrlKey || event.metaKey || event.altKey || /INPUT|TEXTAREA|SELECT/.test(event.target.tagName)) return;
      if (event.code === 'KeyM') {
        event.preventDefault();
        if (this.active) this.leaveOverview(); else this.showOverview();
      } else if (event.code === 'KeyG' && !this.active && this.nearPortal) {
        location.assign(mapURL(this.nearPortal.travel.map, this.nearPortal.travel.view));
      } else if (this.active && event.code === 'Escape') {
        this.leaveOverview();
      } else if (this.active && !event.target.closest('button,a')) {
        if (['Equal','NumpadAdd'].includes(event.code)) this.zoomBy(.8);
        if (['Minus','NumpadSubtract'].includes(event.code)) this.zoomBy(1.25);
        if (event.code === 'ArrowLeft') this.azimuth += .15;
        if (event.code === 'ArrowRight') this.azimuth -= .15;
        if (event.code === 'ArrowUp') this.elevation = Math.min(1.48, this.elevation + .1);
        if (event.code === 'ArrowDown') this.elevation = Math.max(.48, this.elevation - .1);
        if (event.code.startsWith('Arrow')) { event.preventDefault(); this.updateCamera(); }
      }
    });
  }

  resize() {
    this.camera.aspect = innerWidth / innerHeight;
    this.camera.clearViewOffset();
    if (innerWidth > 760) this.camera.setViewOffset(innerWidth, innerHeight, 140, 0, innerWidth, innerHeight);
    this.camera.updateProjectionMatrix();
    const [width, depth] = this.config.span;
    // Reserve room for the point list and caption, including portrait screens.
    const available = innerWidth > 760 ? Math.max(.55, (innerWidth - 320) / innerWidth) : .88;
    const vertical = Math.tan(THREE.MathUtils.degToRad(this.camera.fov / 2));
    this.baseDistance = Math.max(width / (2 * vertical * this.camera.aspect * available), depth / (2 * vertical * .64));
    this.updateCamera();
  }

  zoomBy(factor) {
    this.zoom = THREE.MathUtils.clamp(this.zoom * factor, .45, 1.65);
    this.updateCamera();
  }

  updateCamera() {
    const distance = this.baseDistance * this.zoom;
    this.camera.position.set(
      this.target.x + Math.sin(this.azimuth) * Math.cos(this.elevation) * distance,
      this.target.y + Math.sin(this.elevation) * distance,
      this.target.z + Math.cos(this.azimuth) * Math.cos(this.elevation) * distance);
    this.camera.lookAt(this.target);
    this.camera.updateMatrixWorld();
    this.invalidate();
  }

  invalidate() { this.dirty = true; this.onInvalidate?.(); }

  showOverview() {
    if (this.active) return;
    this.active = true;
    if (document.pointerLockElement) document.exitPointerLock();
    this.savedFog = this.scene.fog;
    this.scene.fog = null;
    this.routes.visible = this.showRoutes;
    this.onMode(true);
    this.refreshUI();
    this.status.textContent = `Toàn cảnh ${this.config.title}. Chọn một điểm để xuống xem.`;
    this.invalidate();
  }

  leaveOverview() {
    if (this.active) {
      this.active = false;
      this.scene.fog = this.savedFog;
      this.showRoutes = this.routes.visible;
      this.routes.visible = false;
    }
    this.onMode(false);
    this.refreshUI();
    this.invalidate();
  }

  visit(key) {
    const point = this.points.find(point => point.key === key);
    if (!point) return;
    this.selected = point;
    this.onVisit(point);
    this.leaveOverview();
    for (const other of this.points) other.button.setAttribute('aria-pressed', String(other === point));
    this.status.textContent = `${point.title}. ${point.detail}`;
  }

  setWalking(value) {
    this.walking = value;
    this.refreshUI();
  }

  refreshUI() {
    document.body.classList.toggle('tour-aerial', this.active);
    document.body.classList.toggle('tour-walking', this.walking);
    this.sidebar.hidden = !this.active;
    this.pins.hidden = !this.active;
    this.caption.hidden = !this.active;
    this.tools.hidden = !this.active;
    this.overviewButton.hidden = this.active;
    if (this.active) { this.portal.hidden = true; this.nearPortal = null; }
  }

  /** Called only before rendering. Pin positions follow the aerial camera. */
  update() {
    if (!this.active) {
      const position = this.groundCamera.position;
      const nearby = this.points.find(point => point.travel && Math.hypot(position.x-point.position.x, position.z-point.position.z) < 5.5);
      if (nearby !== this.nearPortal) {
        this.nearPortal = nearby;
        this.portal.hidden = !nearby;
        if (nearby) {
          this.portal.href = mapURL(nearby.travel.map, nearby.travel.view);
          this.portal.firstElementChild.textContent = `${nearby.travel.label} →`;
        }
      }
      return;
    }
    if (!this.active || !this.dirty) return;
    this.dirty = false;
    const occupied = [];
    const compact = innerWidth <= 760;
    const caption = this.caption.getBoundingClientRect();
    for (const point of this.points) {
      const p = this.projected.copy(point.anchor).project(this.camera);
      const x = (p.x + 1) * innerWidth / 2, y = (1 - p.y) * innerHeight / 2;
      const visible = p.z > -1 && p.z < 1 && x > 28 && x < innerWidth - 28 && y > 100 && y < innerHeight - 60;
      point.pin.hidden = !visible;
      point.leader.style.display = visible ? '' : 'none';
      if (!visible) continue;
      // Separate close destinations without changing their actual world anchors.
      // Leaders retain the connection to the exact point on the model.
      let px = x, py = y;
      for (let attempt = 0; attempt < 32; attempt++) {
        // The front gate can project behind the introduction panel. Keep its
        // clickable marker above the panel; the leader still points to the gate.
        if (px > caption.left - 25 && px < caption.right + 25 && py > caption.top - 8) {
          py = caption.top - 8;
        }
        if (!occupied.some(([ox,oy]) => Math.hypot(ox-px, oy-py) < 48)) break;
        const angle = attempt * 2.4;
        const radius = 48 + Math.floor(attempt / 8) * 28;
        px = THREE.MathUtils.clamp(x + Math.cos(angle) * radius, 32, innerWidth - 32);
        py = THREE.MathUtils.clamp(y + Math.sin(angle) * radius, 150, innerHeight - 160);
      }
      point.pin.style.left = `${px}px`;
      point.pin.style.top = `${py}px`;
      for (const [key,value] of Object.entries({ x1: x, y1: y, x2: px, y2: py - 13 })) point.leader.setAttribute(key, value);
      const overlap = occupied.some(([ox,oy]) => Math.abs(ox-px) < 165 && Math.abs(oy-py) < 75);
      point.pin.classList.toggle('tour-pin-compact', compact || overlap);
      occupied.push([px,py]);
    }
  }
}
