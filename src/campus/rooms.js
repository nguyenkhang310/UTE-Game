// Danh mục mọi phòng vào được, gom theo tòa nhà và tầng. Mã, vị trí đứng và hướng nhìn nằm trong
// `classes` của từng JSON; `rooms` là các hộp phòng dùng để nhận ra người chơi đang ở phòng nào.

/** Thứ tự tòa nhà trong danh sách và nhóm màu của từng tòa. */
const BUILDINGS = [
  ['Beehive', 'trung-tam'], ['Tháp A1', 'trung-tam'], ['Dãy A2', 'trung-tam'], ['Dãy A3', 'trung-tam'], ['Dãy A4', 'trung-tam'], ['Dãy A5', 'trung-tam'],
  ['Khu A', 'khu-a'], ['Khu A · dãy Tây', 'khu-a'], ['Khu A · dãy Đông', 'khu-a'],
  ['Khu B', 'khu-b'], ['Khu C', 'khu-b'], ['Khu D', 'khu-b'], ['Khoa Cơ khí', 'khu-e'], ['Viện Phát triển Ngôn ngữ', 'khu-e'], ['Khu E', 'khu-e'], ['Tòa F1', 'khu-f'], ['Xưởng thực tập', 'khu-f'],
];
const KINDS = { lop: 'Phòng học', 'van-phong': 'Văn phòng', 'giao-dich': 'Quầy giao dịch', lab: 'Phòng thí nghiệm', xuong: 'Xưởng thực tập' };

export const plain = text => text.normalize('NFD').replace(/[\u0300-\u036f]/g, '').replace(/đ/g, 'd').replace(/Đ/g, 'D').toLowerCase();
export const floorTitle = floor => (floor < 0 ? 'Tầng hầm' : floor ? `Tầng ${floor + 1}` : 'Tầng trệt');
/** Tên phòng ban in hoa trên biển cửa, đổi về chữ thường để đọc trong giao diện. */
const sentence = text => text.replace(/\p{L}+/gu, (word, at) => (/^(BM|PTN|P)$/.test(word) ? word : at ? word.toLowerCase() : word[0] + word.slice(1).toLowerCase()));

export function resolveRooms(datas) {
  const rank = new Map(BUILDINGS.map(([name], i) => [name, i])), used = new Set(), rooms = [];
  for (const data of datas) {
    for (const [code, kind, building, floor, x, y, z, yaw, pitch, lit, label = ''] of data.classes ?? []) {
      if (kind === 'wc') continue;
      if (!rank.has(building)) throw new Error(`Phòng ${code}: chưa khai báo tòa ${building}`);
      let key = `phong-${plain(code).replace(/[^a-z0-9]+/g, '-')}`;
      while (used.has(key)) key += '-b';
      used.add(key);
      // Trần 0 trong dữ liệu là mái dốc của nhà xưởng.
      const box = (data.rooms ?? []).map(b => b[5] ? b : [...b.slice(0, 5), b[4] + 6]).find(([x0, x1, z0, z1, low, high]) => x > x0 && x < x1 && z > z0 && z < z1 && y > low && y < high);
      const name = label ? sentence(label) : '';
      const wide = box && (box[1] - box[0]) * (box[3] - box[2]);
      rooms.push({ key, code, room: true, group: BUILDINGS[rank.get(building)][1], building, floor, lit: Boolean(lit), box, rank: 3,
        title: /^\d|^[A-Z]{1,3}\d?[-.\d]/.test(code) ? `Phòng ${code}` : code, position: [x, y, z], yaw, pitch,
        anchor: box ? [(box[0] + box[1]) / 2, box[4] + 1.6, (box[2] + box[3]) / 2] : [x, y, z],
        detail: [name || KINDS[kind] || 'Phòng', building, floorTitle(floor).toLowerCase(), wide && `khoảng ${Math.round(wide)} m²`, lit ? 'đèn còn sáng' : 'đèn đã tắt'].filter(Boolean).join(' · ') });
    }
  }
  return rooms.sort((a, b) => rank.get(a.building) - rank.get(b.building) || a.floor - b.floor || a.code.localeCompare(b.code, 'vi', { numeric: true }));
}

/** [{ name, group, rooms, floors: Map(tầng → phòng), box }] theo thứ tự danh sách. */
export function groupRooms(rooms) {
  const blocks = new Map();
  for (const room of rooms) {
    if (!blocks.has(room.building)) blocks.set(room.building, { name: room.building, group: room.group, rooms: [], floors: new Map() });
    const block = blocks.get(room.building);
    block.rooms.push(room);
    if (!block.floors.has(room.floor)) block.floors.set(room.floor, []);
    block.floors.get(room.floor).push(room);
  }
  for (const block of blocks.values()) {
    const span = (k, pad) => [Math.min(...block.rooms.map(r => r.anchor[k])) - pad, Math.max(...block.rooms.map(r => r.anchor[k])) + pad];
    block.box = [span(0, 6), [0, span(1, 3)[1]], span(2, 6)];
  }
  return [...blocks.values()];
}
