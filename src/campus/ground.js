// Va chạm và cao độ của toàn khuôn viên. Không phụ thuộc Three.js để công cụ
// dựng tuyến đường (tools/build_campus_routes.mjs) dùng chung đúng luật này.

export const EYE = 1.69;
export const RADIUS = 0.3;
/** Bậc cao nhất bước lên được mà không cần nhảy. */
export const STEP = 0.34;
/** Hụt sâu hơn mức này thì phải nhảy, đi bộ sẽ dừng lại ở mép. */
export const DROP = 1.2;
const HEAD = 1.75;
const CELL = 2;
const key = (i, j) => i * 4096 + j;

export class Ground {
  constructor() {
    this.walls = new Map();
    this.floors = new Map();
    this.none = [];
    /** Chỗ đất đã đào thành tầng hầm [x0, x1, z0, z1, đáy]; ngoài các ô này mặt đất ở cao độ 0. */
    this.pits = [];
  }

  /** Nạp `colliders` và `floors` từ file JSON của một khu (tọa độ toàn trường). */
  add({ colliders = [], floors = [], pits = [] }) {
    this.pits.push(...pits);
    for (const box of colliders) this._index(this.walls, box, RADIUS + 0.2);
    for (const floor of floors) this._index(this.floors, floor, 0);
  }

  _index(cells, box, pad) {
    const [x0, x1, z0, z1] = box;
    for (let i = Math.floor((x0 - pad) / CELL); i <= Math.floor((x1 + pad) / CELL); i++) {
      for (let j = Math.floor((z0 - pad) / CELL); j <= Math.floor((z1 + pad) / CELL); j++) {
        const id = key(i + 512, j + 512);
        if (!cells.has(id)) cells.set(id, []);
        cells.get(id).push(box);
      }
    }
  }

  _near(cells, x, z) {
    return cells.get(key(Math.floor(x / CELL) + 512, Math.floor(z / CELL) + 512)) ?? this.none;
  }

  /** Cao độ nền đất tự nhiên hoặc đáy hầm tại (x, z). */
  base(x, z) {
    for (const [x0, x1, z0, z1, bottom] of this.pits) if (x > x0 && x < x1 && z > z0 && z < z1) return bottom;
    return 0;
  }

  /** Mặt đứng cao nhất mà bàn chân ở cao độ `feet` với tới. */
  height(x, z, feet = 0, reach = STEP) {
    let best = this.base(x, z);
    for (const [x0, x1, z0, z1, start, end, across] of this._near(this.floors, x, z)) {
      if (x < x0 || x > x1 || z < z0 || z > z1) continue;
      const t = across ? (x - x0) / (x1 - x0) : (z1 - z) / (z1 - z0);
      const height = start + (end - start) * t;
      if (height <= feet + reach && height > best) best = height;
    }
    const pad = RADIUS * 0.5;
    for (const [x0, x1, z0, z1, , top] of this._near(this.walls, x, z)) {
      if (top > feet + 0.1 || top <= best) continue;
      if (x > x0 - pad && x < x1 + pad && z > z0 - pad && z < z1 + pad) best = top;
    }
    return best;
  }

  /**
   * Có vật chặn hình tròn bán kính `radius` tại (x, z) không? Mặt sàn cao hơn tầm
   * bước `reach` mà thấp hơn đầu cũng chặn, để không chui vào dưới nền nhà hay gầm cầu thang.
   */
  blocked(x, z, feet, radius = RADIUS, reach = STEP) {
    // Đang ở dưới hầm mà bước ra ngoài phạm vi đã đào: là vách đất.
    if (feet + reach < 0 && this.base(x, z) === 0) return true;
    for (const [x0, x1, z0, z1, start, end, across] of this._near(this.floors, x, z)) {
      if (x < x0 || x > x1 || z < z0 || z > z1) continue;
      const height = start + (end - start) * (across ? (x - x0) / (x1 - x0) : (z1 - z) / (z1 - z0));
      if (height > feet + reach + 0.02 && height < feet + HEAD) return true;
    }
    for (const [x0, x1, z0, z1, bottom, top] of this._near(this.walls, x, z)) {
      if (top <= feet + 0.1 || bottom >= feet + HEAD) continue;
      const dx = x - Math.min(Math.max(x, x0), x1);
      const dz = z - Math.min(Math.max(z, z0), z1);
      if (dx * dx + dz * dz < radius * radius) return true;
    }
    return false;
  }
}
