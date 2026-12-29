import * as THREE from 'three';

// Những thứ chạm được khi đi bộ: ngồi xuống ghế, lục ngăn bàn, bật máy tính, mua nước. Danh sách lấy từ vật đặt lặp
// trong JSON nên mọi ghế, mọi bàn của khuôn viên đều dùng được mà không phải khai báo tay từng cái.

const CELL = 3, REACH = 1.75;
/** Ghế: các chỗ ngồi [dọc ghế, sâu, cao độ mặt ngồi]; người ngồi nhìn về mặt trước (−v) của vật mẫu. `turn` xoay thêm. */
const one = (h, v = 0) => ({ spots: [[0, v, h]] });
const SEATS = {
  'ghe-hs': one(0.45), 'ghe-tua': one(0.46), 'ghe-luoi': one(0.48), 'ghe-go': one(0.46), 'ghe-vang': one(0.46), 'ghe-xep': one(0.45), 'ghe-nhua': one(0.46), 'don-go': one(0.5),
  'ghe-dai': { spots: [[-0.4, 0, 0.46], [0.4, 0, 0.46]] }, 'ghe-cho': { spots: [[-0.78, 0, 0.45], [-0.26, 0, 0.45], [0.26, 0, 0.45], [0.78, 0, 0.45]] },
  'ghe-hoi-truong': { spots: [[-1.12, 0, 0.45], [-0.56, 0, 0.45], [0, 0, 0.45], [0.56, 0, 0.45], [1.12, 0, 0.45]] },
  'sofa-vang': one(0.42, 1.36), 'sofa-la': one(0.42, 1.36), 'sofa-xanh': one(0.42, 1.36),
  'ban-picnic': { spots: [[-0.45, -0.72, 0.47, Math.PI], [0.45, -0.72, 0.47, Math.PI], [-0.45, 0.72, 0.47, 0], [0.45, 0.72, 0.47, 0]] },
  // Ba loại ghế đá, ghế gỗ ngoài sân có lưng tựa ở phía −v nên người ngồi quay ngược lại.
  ghe: { spots: [[-0.36, 0, 0.45, Math.PI], [0.36, 0, 0.45, Math.PI]] }, 'ghe-trang': { spots: [[-0.36, 0, 0.45, Math.PI], [0.36, 0, 0.45, Math.PI]] },
  'ghe-vuon': { spots: [[-0.42, 0, 0.45, Math.PI], [0.42, 0, 0.45, Math.PI]] },
  'ghe-inox': { spots: [[-0.56, 0, 0.44], [0, 0, 0.44], [0.56, 0, 0.44]] },
  'ghe-banh-cam': one(0.45), 'ghe-banh-xam': one(0.45), 'ghe-bar': one(0.74), 'ghe-nan-do': one(0.45), 'ghe-nan-xanh': one(0.45), 'ghe-ban-viet': one(0.45), 'ghe-xoay-xanh': one(0.46), 'ghe-dau-xanh': one(0.46),
  'ghe-cafe': one(0.47), 'ghe-ong': { spots: [[0, 0, 0.47], [-1.27, 0.52, 0.47], [1.06, 0.4, 0.47]] },
  'cot-ong': { spots: [[0, -0.8, 0.46, 0], [0, 0.8, 0.46, Math.PI], [-0.8, 0, 0.46, Math.PI / 2], [0.8, 0, 0.46, -Math.PI / 2]] },
  'ban-du-do': { spots: [0, 1, 2, 3].map(k => { const a = k * Math.PI / 2 + 0.6; return [0.82 * Math.cos(a), 0.82 * Math.sin(a), 0.45, Math.PI / 2 - a]; }) },
};
/** Vật bấm được khác: nhãn lời nhắc, khoảng với tới và việc xảy ra. */
const THINGS = {
  ban: ['Lục ngăn bàn', 'drawer'], 'ban-gv': ['Xem bàn giáo viên', 'teacher'], 'ban-may': ['Bật máy tính', 'computer'], 'ban-may-xam': ['Bật máy tính', 'computer'],
  'may-ban-nuoc': ['Mua một lon nước', 'vend'], 'tu-locker': ['Thử mở tủ', 'locker'], 'tu-kinh': ['Nhìn vào tủ kính', 'cabinet'], 'tu-lanh': ['Mở tủ lạnh', 'fridge'], 'tu-mat': ['Mở tủ mát', 'fridge'], 'tu-mat-ba': ['Mở tủ mát', 'fridge'],
  'ban-lab': ['Xem bàn thí nghiệm', 'chemistry'], 'tu-hoa-chat': ['Xem tủ hóa chất', 'chemistry'], 'gian-chung': ['Xem giàn chưng cất', 'chemistry'], 'tu-hut': ['Kéo cửa tủ hút', 'chemistry'],
  'may-cnc': ['Bấm bảng điều khiển', 'machine'], 'tram-nhom': ['Chạy thử trạm', 'machine'], 'robot-cam': ['Bật robot', 'machine'], 'may-in-3d': ['Bật máy in 3D', 'machine'], 'may-do': ['Chạm máy đo', 'machine'],
  'may-cua-go': ['Bấm nút máy cưa', 'machine'], 'may-bao-go': ['Bấm nút máy bào', 'machine'], tien: ['Bấm nút máy tiện', 'machine'], phay: ['Bấm nút máy phay', 'machine'], khoan: ['Bấm nút máy khoan', 'machine'],
  'may-keo': ['Bấm nút máy kéo thép', 'machine'], 'may-nen-mau': ['Bấm nút máy nén mẫu', 'machine'], 'tu-dung-cu': ['Mở ngăn đồ nghề', 'tools'], 'ban-uav': ['Cầm thử điều khiển bay', 'tools'],
};
const NOTES = [
  'Ngăn bàn trống. Có mùi mực cũ.', 'Một tờ đề thi giữa kỳ, phần tên đã bị gạch kín.', 'Mẩu giấy ghi: “Đừng ngồi bàn cuối sau chín giờ.”', 'Một chiếc bút bi còn ấm tay.',
  'Vỏ kẹo và một thẻ giữ xe quá hạn.', 'Ai đó khắc bốn con số vào gỗ: 0317.', 'Quyển vở chép lại đúng một câu, kín cả trang.', 'Ngăn bàn kẹt. Phía trong có tiếng gì vừa lăn.',
  'Ảnh chụp lớp cũ. Hàng sau có một người không ai ghi tên.', 'Thẻ sinh viên không có ảnh.', 'Tai nghe đứt một bên, vẫn đang rè rè.', 'Một nhúm tóc dài kẹp trong tập giấy trắng.',
];
const TEACHER = ['Sổ đầu bài mở ở trang hôm nay. Sĩ số dư một.', 'Viên phấn đỏ gãy đôi, bụi còn mới.', 'Danh sách điểm danh, dòng cuối bỏ trống tên.', 'Micro trên bàn vẫn bật, bạn nghe thấy tiếng thở của chính mình.'];
const LOCKER = ['Tủ khóa. Bên trong có tiếng gõ đáp lại đúng ba nhịp.', 'Tủ khóa chặt.', 'Cửa tủ hé ra. Trống không, chỉ có một chiếc áo thực hành.'];
const CABINET = ['Dụng cụ xếp ngay ngắn. Kính in dấu một bàn tay ở phía trong.', 'Tủ kính khóa, nhãn ghi ngày kiểm kê từ học kỳ trước.', 'Bóng bạn trong kính chậm hơn bạn nửa nhịp.'];
const CHEMISTRY = ['Nhãn chai ghi ngày mai.', 'Một ống nghiệm còn sủi bọt dù điện đã cắt.', 'Sổ thí nghiệm dừng giữa câu: “Khi đèn tắt, đừng quay”.', 'Mùi ete thoảng qua rồi mất.', 'Kim giờ của đồng hồ bấm chạy ngược.'];
const MACHINE = ['Đèn báo chuyển đỏ. Máy rung nhẹ rồi im.', 'Màn hình hiện một chương trình tên bạn.', 'Động cơ quay nửa vòng, không ai cắm điện.', 'Nút dừng khẩn cấp đã được nhấn sẵn từ bên trong.', 'Máy đếm sản phẩm nhảy thêm một.'];
const TOOLS = ['Thiếu đúng một chiếc cờ lê. Vết bụi còn nguyên hình.', 'Ngăn kéo có một thẻ thực tập sinh năm ngoái.', 'Pin vẫn còn đầy. Có tiếng cánh quạt ở đâu đó trên trần.'];
const hash = (x, z) => Math.abs(Math.floor(Math.sin(x * 12.9 + z * 78.2) * 43758.5));
const pick = (list, x, z) => list[hash(x, z) % list.length];

function screenTexture() {
  const canvas = document.createElement('canvas');
  canvas.width = 256; canvas.height = 144;
  const g = canvas.getContext('2d');
  g.fillStyle = '#0b2f5c'; g.fillRect(0, 0, 256, 144);
  g.fillStyle = '#e9f1ff'; g.font = '700 22px Arial'; g.fillText('HCM-UTE', 18, 44);
  g.font = '12px Arial'; g.fillText('Phiên làm việc trước chưa đăng xuất.', 18, 70); g.fillText('Đăng nhập lần cuối: 03:17', 18, 90);
  g.fillStyle = '#ffb648'; g.fillRect(18, 104, 92, 22); g.fillStyle = '#1a1204'; g.font = '700 12px Arial'; g.fillText('Tiếp tục', 40, 119);
  const texture = new THREE.CanvasTexture(canvas);
  texture.colorSpace = THREE.SRGBColorSpace;
  return texture;
}

export class Touch {
  constructor({ scene, camera, walker, hud, audio, places }) {
    Object.assign(this, { scene, camera, walker, hud, audio });
    this.cells = new Map();
    this.focus = null;
    this.screens = new Map();
    this.forward = new THREE.Vector3();
    this.count = 0;
    for (const { props = {}, seats = [] } of places) {
      for (const [kind, spots] of Object.entries(props)) {
        const seat = SEATS[kind], thing = THINGS[kind];
        if (!seat && !thing) continue;
        for (const [x, z, yaw, size = 1, floor = 0] of spots) {
          const c = Math.cos(yaw), s = Math.sin(yaw), at = (u, v) => [x + (u * c + v * s) * size, z + (-u * s + v * c) * size];
          if (seat) for (const [u, v, h, turn = 0] of seat.spots) { const [px, pz] = at(u, v); this._add({ type: 'seat', x: px, z: pz, floor, h: h * size, yaw: yaw + turn, label: 'Ngồi xuống' }); }
          else this._add({ type: thing[1], x, z, floor, h: 0.8, yaw, label: thing[0], at });
        }
      }
      for (const [x, floor, z, yaw, h = 0.45] of seats) this._add({ type: 'seat', x, z, floor, h, yaw, label: 'Ngồi xuống' });
    }
  }

  _add(item) {
    const key = `${Math.floor(item.x / CELL)}|${Math.floor(item.z / CELL)}`;
    if (!this.cells.has(key)) this.cells.set(key, []);
    this.cells.get(key).push(item);
    this.count++;
  }

  /** Vật gần tâm nhìn nhất trong tầm với. `ray` thay cho hướng nhìn khi người chơi bấm bằng con trỏ. */
  aim(ray = null) {
    const { position } = this.camera, feet = this.walker.feet;
    const direction = ray ?? this.camera.getWorldDirection(this.forward), flat = Math.hypot(direction.x, direction.z) || 1e-6;
    const ci = Math.floor(position.x / CELL), cj = Math.floor(position.z / CELL);
    let best = null, score = ray ? 0.42 : 0.62;
    for (let i = ci - 1; i <= ci + 1; i++) for (let j = cj - 1; j <= cj + 1; j++) for (const item of this.cells.get(`${i}|${j}`) ?? []) {
      if (Math.abs(item.floor - feet) > 0.7 || item === this.seat) continue;
      const dx = item.x - position.x, dz = item.z - position.z, gap = Math.hypot(dx, dz), reach = REACH + (ray ? 0.9 : 0);
      if (gap > reach) continue;
      // Góc lệch ngang là chính; đứng sát thì nhìn xuống vẫn tính là nhắm trúng.
      const side = gap < 0.35 ? 0.2 : Math.acos(Math.min(1, Math.max(-1, (dx * direction.x + dz * direction.z) / (gap * flat))));
      const down = Math.abs(Math.atan2(item.floor + item.h - position.y, Math.max(0.3, gap)) - Math.asin(Math.max(-1, Math.min(1, direction.y))));
      const value = side + down * 0.28 + gap * 0.10 + (item.type === 'seat' ? 0 : 0.06);
      if (value < score) { score = value; best = item; }
    }
    return best;
  }

  /** Lời nhắc của khung hình này, hoặc null. */
  prompt() {
    if (this.seat) return this.focusText = 'E  Đứng dậy';
    this.focus = this.aim();
    if (!this.focus) return null;
    const on = this.focus.type === 'computer' && this.screens.has(this.focus);
    return `E  ${on ? 'Tắt máy tính' : this.focus.label}`;
  }

  interact(item = this.focus) {
    if (this.seat) { this.stand(); return true; }
    if (!item) return false;
    const { x, z } = item, knock = (freq, gain, when = 0) => this.audio.ready && this.audio._burst({ duration: 0.13, type: 'lowpass', freq, gain, when });
    if (item.type === 'seat') { this.sit(item); return true; }
    if (item.type === 'drawer') { knock(420, 0.10); knock(260, 0.08, 0.16); this.hud.showSubtitle(pick(NOTES, x, z), 3400); }
    if (item.type === 'teacher') { knock(300, 0.09); this.hud.showSubtitle(pick(TEACHER, x, z), 3400); }
    if (item.type === 'locker') { for (let k = 0; k < 3; k++) knock(520, 0.12, k * 0.2); this.hud.showSubtitle(pick(LOCKER, x, z), 3200); }
    if (item.type === 'cabinet') { knock(900, 0.05); this.hud.showSubtitle(pick(CABINET, x, z), 3200); }
    if (item.type === 'chemistry') { knock(2600, 0.05); knock(3100, 0.04, 0.12); this.hud.showSubtitle(pick(CHEMISTRY, x, z), 3200); }
    if (item.type === 'machine') { knock(120, 0.16); knock(90, 0.14, 0.18); knock(150, 0.10, 0.4); this.hud.showSubtitle(pick(MACHINE, x, z), 3200); }
    if (item.type === 'tools') { knock(1500, 0.07); knock(700, 0.06, 0.1); this.hud.showSubtitle(pick(TOOLS, x, z), 3200); }
    if (item.type === 'fridge') { knock(200, 0.10); this.hud.showSubtitle('Hơi lạnh tràn ra. Đèn trong tủ nháy hai lần rồi tắt.', 3000); }
    if (item.type === 'vend') { knock(180, 0.16, 0.5); knock(700, 0.10, 0.62); this.hud.showSubtitle('Một lon nước rơi xuống khay. Bạn chưa hề bỏ tiền.', 3200); }
    if (item.type === 'computer') this._computer(item);
    return true;
  }

  _computer(item) {
    if (this.screens.has(item)) { this.scene.remove(this.screens.get(item)); this.screens.delete(item); return; }
    this.screen ??= new THREE.MeshBasicMaterial({ map: screenTexture(), toneMapped: false, color: 0xbfc8d6 });
    const group = new THREE.Group();
    for (const u of [-0.31, 0.31]) {
      const plane = new THREE.Mesh(new THREE.PlaneGeometry(0.51, 0.30), this.screen);
      plane.position.set(u, 1.077, -0.154);
      plane.rotation.x = -0.09;
      group.add(plane);
    }
    group.position.set(item.x, item.floor, item.z);
    group.rotation.y = item.yaw;
    this.scene.add(group);
    this.screens.set(item, group);
    if (this.audio.ready) this.audio._burst({ duration: 0.5, type: 'highpass', freq: 5200, gain: 0.02 });
    this.hud.showSubtitle('Màn hình sáng lên. Phiên trước chưa đăng xuất.', 2800);
  }

  sit(item) {
    this.seat = item;
    this.walker.sit(item);
    if (this.audio.ready) this.audio._burst({ duration: 0.16, type: 'lowpass', freq: 240, gain: 0.07 });
  }

  stand() {
    if (!this.seat) return;
    this.seat = null;
    this.walker.stand();
  }
}
