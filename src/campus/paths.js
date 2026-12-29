// Tìm đường đi bộ trên lưới ô vuông. Mỗi ô ghi cao độ lúc tới nên đi được cả tam
// cấp và cầu thang; ô nằm dưới ô khác được tính riêng theo tầng. Ưu tiên mặt đường, lối lát; hạn chế cắt qua cỏ.

const SIZE = 0.75;
const CLEARANCE = 0.42, NARROW = 0.32;
const GRASS = 1.9;
const X0 = -286, Z0 = -384.5, WIDTH = 672, DEPTH = 636;
const CELLS = WIDTH * DEPTH;
const TILE = 32, TILES_X = Math.ceil(WIDTH / TILE), TILES_Z = Math.ceil(DEPTH / TILE);
/** Những gì nhớ cho mỗi trạng thái của một lần tìm. */
const STATE = [['cost', Float32Array], ['height', Float32Array], ['from', Int32Array], ['stamp', Uint32Array], ['closed', Uint32Array]];
/** Cao độ chia lớp mỏng hơn chiều cao người đi (1,75 m) để vế thang và nền ngay dưới nó không trùng một lớp. */
const LAYERS = 20, STOREY = 1.7;
/** Hai lớp đầu dành cho tầng hầm Beehive (sàn ở −2,22 m). */
const BELOW = 2;
const layer = height => Math.min(LAYERS - 1, Math.max(0, Math.floor(height / STOREY) + BELOW));

/** Đường và sân có sẵn trong bốn khu cũ (các khu mới ghi sẵn trong nen.json). */
const OLD_PAVED = [
  [54.4, 64.3, -80, 22.4], [124.8, 131, -80, 13], [64.3, 131, -89, -80.2], [54.3, 131, 13, 22.4],
  [-46, 31.3, -343.4, -336.4], [27.8, 34.8, -336.4, -268.7], [-14, 28, -274, -266], [-21, -14, -336, -261],
  [-267, -64, -31.5, -23.4], [-100, -93, -112, -23], [-267, -190, -56, -30], [-162, -156, -70, -31]];

export class Paths {
  /** `passes`: tim cửa và tim thang hẹp hơn ô lưới, [x, cao độ, z] từ ngoài vào hoặc từ dưới lên. */
  constructor(ground, paved = [], passes = []) {
    this.passes = passes;
    this.ground = ground;
    this.paved = new Uint8Array(CELLS);
    // Các lầu chỉ có ở vài tòa nhà nên trạng thái được cấp theo mảng 32 × 32 ô khi chạm tới, thay vì giữ đủ mọi lớp.
    this.tiles = new Int32Array(TILES_X * TILES_Z * LAYERS).fill(-1);
    this.used = 0;
    for (const [name, Kind] of STATE) this[name] = new Kind(600 * TILE * TILE);
    this.run = 0;
    /** Ô ở mặt đất: 1 = trống, 2 = phải dò kỹ. Giữ lại giữa các lần tìm nên lần sau nhanh hơn nhiều. */
    this.plain = new Uint8Array(CELLS);
    for (const [x0, x1, z0, z1] of [...OLD_PAVED, ...paved]) {
      for (let j = Math.max(0, Math.ceil((z0 - Z0) / SIZE)); j <= Math.min(DEPTH - 1, (z1 - Z0) / SIZE); j++) {
        for (let i = Math.max(0, Math.ceil((x0 - X0) / SIZE)); i <= Math.min(WIDTH - 1, (x1 - X0) / SIZE); i++) this.paved[j * WIDTH + i] = 1;
      }
    }
  }

  /** Vị trí lưu của một trạng thái (lớp cao độ × số ô + ô); cấp mảng mới khi cần. */
  _slot(id) {
    const level = (id / CELLS) | 0, cell = id - level * CELLS, j = (cell / WIDTH) | 0, i = cell - j * WIDTH;
    const t = (level * TILES_Z + (j >> 5)) * TILES_X + (i >> 5);
    let tile = this.tiles[t];
    if (tile < 0) {
      tile = this.tiles[t] = this.used++;
      if (this.used * TILE * TILE > this.stamp.length) {
        for (const [name, Kind] of STATE) { const old = this[name]; this[name] = new Kind(old.length * 2); this[name].set(old); }
      }
    }
    return tile * TILE * TILE + ((j & 31) << 5) + (i & 31);
  }

  _cell(x, z, feet) {
    const ci = Math.round((x - X0) / SIZE), cj = Math.round((z - Z0) / SIZE);
    let best = -1, bestDistance = Infinity;
    for (let j = cj - 3; j <= cj + 3; j++) for (let i = ci - 3; i <= ci + 3; i++) {
      if (i < 0 || j < 0 || i >= WIDTH || j >= DEPTH) continue;
      const px = X0 + i * SIZE, pz = Z0 + j * SIZE, d = (px - x) ** 2 + (pz - z) ** 2;
      if (d < bestDistance && !this.ground.blocked(px, pz, this.ground.height(px, pz, feet), CLEARANCE)) { best = j * WIDTH + i; bestDistance = d; }
    }
    return best;
  }

  /** Bước thử dọc một đường gấp khúc bằng đúng thân người chơi. */
  _passable(points) {
    let feet = points[0][1];
    for (let i = 1; i < points.length; i++) {
      const [ax, , az] = points[i - 1], [bx, by, bz] = points[i], n = Math.max(1, Math.ceil(Math.hypot(bx - ax, bz - az) / 0.12));
      for (let k = 1; k <= n; k++) {
        const x = ax + (bx - ax) * k / n, z = az + (bz - az) * k / n, next = this.ground.height(x, z, feet);
        if (feet - next > DROP_LIMIT || this.ground.blocked(x, z, next)) return false;
        feet = next;
      }
      if (Math.abs(feet - by) > 0.4) return false;
    }
    return true;
  }

  /**
   * Các lối hẹp đi lọt được, tính một lần khi mọi khu đã nạp. Cánh cửa mở choán một bên nên dò lệch sang hai phía;
   * lối nào vẫn kẹt nằm trong `stuck` để công cụ dựng tuyến báo lỗi.
   */
  flights() {
    if (this._flights) return this._flights;
    this._flights = [];
    this.stuck = [];
    for (const line of this.passes) {
      const [a, b] = line, length = Math.hypot(b[0] - a[0], b[2] - a[2]) || 1, nx = (b[2] - a[2]) / length, nz = (a[0] - b[0]) / length;
      let found = null;
      for (const off of line.length > 3 ? [0] : [0, 0.15, -0.15, 0.3, -0.3, 0.45, -0.45]) {
        const points = line.map(([x, y, z]) => [x + nx * off, y, z + nz * off]);
        const ends = [points[0], points.at(-1)].map(([x, y, z]) => this._cell(x, z, y));
        if (ends[0] < 0 || ends[1] < 0) continue;
        const spot = (cell, y) => [X0 + cell % WIDTH * SIZE, y, Z0 + ((cell / WIDTH) | 0) * SIZE];
        if (!this._passable([spot(ends[0], points[0][1]), ...points, spot(ends[1], points.at(-1)[1])])) continue;
        const total = points.slice(1).reduce((sum, p, i) => sum + Math.hypot(p[0] - points[i][0], p[2] - points[i][2]), 0);
        found = { low: layer(points[0][1]) * CELLS + ends[0], high: layer(points.at(-1)[1]) * CELLS + ends[1], bottom: points[0][1], top: points.at(-1)[1], points, length: total };
        break;
      }
      if (found) this._flights.push(found); else this.stuck.push(line);
    }
    this.doors = new Map();
    for (const flight of this._flights) for (const id of [flight.low, flight.high]) this.doors.set(id, [...this.doors.get(id) ?? [], flight]);
    return this._flights;
  }

  /**
   * Trả về [[x, y, z], …] hoặc null khi không có đường đi bộ. Điểm đầu và cuối là [x, cao độ chân, z].
   * Bỏ trống `goal` thì loang hết khuôn viên và trả về hàm kiểm tra một điểm có đi bộ tới được không.
   */
  find(start, goal = null) {
    const startCell = this._cell(start[0], start[2], start[1]), goalCell = goal ? this._cell(goal[0], goal[2], goal[1]) : -2;
    if (startCell < 0 || goalCell === -1) return null;
    const { ground, paved, plain } = this, slot = id => this._slot(id);
    const run = ++this.run;
    const gi = goalCell % WIDTH, gj = (goalCell / WIDTH) | 0;
    const guess = !goal ? () => 0 : id => {
      const dx = Math.abs(id % WIDTH - gi), dz = Math.abs(((id / WIDTH) | 0) - gj);
      return SIZE * (Math.max(dx, dz) + 0.4142 * Math.min(dx, dz));
    };
    const heap = [], score = [];
    const push = (id, value) => {
      let i = heap.length;
      heap.push(id); score.push(value);
      while (i > 0) {
        const p = (i - 1) >> 1;
        if (score[p] <= value) break;
        heap[i] = heap[p]; score[i] = score[p]; i = p;
      }
      heap[i] = id; score[i] = value;
    };
    const pop = () => {
      const top = heap[0], id = heap.pop(), value = score.pop(), n = heap.length;
      if (n) {
        let i = 0;
        for (;;) {
          let c = 2 * i + 1;
          if (c >= n) break;
          if (c + 1 < n && score[c + 1] < score[c]) c++;
          if (score[c] >= value) break;
          heap[i] = heap[c]; score[i] = score[c]; i = c;
        }
        heap[i] = id; score[i] = value;
      }
      return top;
    };
    // Mã trạng thái = lớp cao độ × số ô + ô.
    const px = cell => X0 + cell % WIDTH * SIZE, pz = cell => Z0 + ((cell / WIDTH) | 0) * SIZE;
    const floor = ground.height(px(startCell), pz(startCell), start[1]);
    const a = layer(floor) * CELLS + startCell;
    const mark = (at, total, parent, feet) => { this.stamp[at] = run; this.cost[at] = total; this.from[at] = parent; this.height[at] = feet; };
    /** Trạng thái đã xong, hoặc đã có đường rẻ hơn `total`. */
    const settled = (at, total) => this.closed[at] === run || (this.stamp[at] === run && total >= this.cost[at]);
    mark(slot(a), 0, -1, floor);
    push(a, guess(startCell));
    let b = -1;
    const flights = this.flights(), { doors } = this;
    // Mặt phẳng thì xét thẳng ô kế; gặp bậc hay dốc thì dò từng phần tư mét như bước chân thật.
    const open = (cell, feet, x0, z0) => {
      if (feet === 0 && plain[cell] === 1) return 0;
      const x = px(cell), z = pz(cell);
      if (feet !== 0 || !plain[cell]) {
        const flat = ground.height(x, z, feet), free = Math.abs(flat - feet) < 0.02 && !ground.blocked(x, z, flat, CLEARANCE);
        if (feet === 0) plain[cell] = free && flat === 0 ? 1 : 2;
        // Đi chéo có thể lướt qua mép tường cạnh cửa nên xét thêm điểm giữa hai ô.
        if (free && (feet === 0 && flat === 0 && plain[cell] === 1 || !ground.blocked((x0 + x) / 2, (z0 + z) / 2, flat, NARROW))) return flat;
      }
      const n = 3;
      let h = feet;
      for (let k = 1; k <= n; k++) {
        const sx = x0 + (x - x0) * k / n, sz = z0 + (z - z0) * k / n, next = ground.height(sx, sz, h);
        if (h - next > DROP_LIMIT || ground.blocked(sx, sz, next, NARROW)) return null;
        h = next;
      }
      return h;
    };
    while (heap.length) {
      const id = pop();
      const here = slot(id);
      if (this.closed[here] === run) continue;
      this.closed[here] = run;
      const cell = id % CELLS, i = cell % WIDTH, j = (cell / WIDTH) | 0, feet = this.height[here], spent = this.cost[here], x = px(cell), z = pz(cell);
      if (cell === goalCell && Math.abs(feet - goal[1]) < 1) { b = id; break; }
      for (const flight of doors.get(id) ?? []) {
        const next = id === flight.low ? flight.high : flight.low, total = spent + flight.length, at = slot(next);
        if (settled(at, total)) continue;
        mark(at, total, id, id === flight.low ? flight.top : flight.bottom);
        push(next, total + guess(next % CELLS));
      }
      for (let dj = -1; dj <= 1; dj++) for (let di = -1; di <= 1; di++) {
        if ((!di && !dj) || i + di < 0 || j + dj < 0 || i + di >= WIDTH || j + dj >= DEPTH) continue;
        const nextCell = cell + dj * WIDTH + di;
        const h = open(nextCell, feet, x, z);
        if (h === null) continue;
        const next = layer(h) * CELLS + nextCell, at = slot(next);
        const total = spent + SIZE * (di && dj ? 1.4142 : 1) * (paved[nextCell] || Math.abs(h) > 0.02 ? 1 : GRASS);
        if (settled(at, total)) continue;
        if (di && dj && (open(cell + di, feet, x, z) === null || open(cell + dj * WIDTH, feet, x, z) === null)) continue;
        mark(at, total, id, h);
        push(next, total + guess(nextCell));
      }
    }
    if (!goal) {
      return ([x, y, z]) => {
        const cell = this._cell(x, z, y);
        return cell >= 0 && [layer(y), layer(y - 0.15), layer(y + 0.15)].some(k => { const at = slot(k * CELLS + cell); return this.stamp[at] === run && Math.abs(this.height[at] - y) < 0.6; });
      };
    }
    if (b < 0) return null;
    const states = [];
    for (let id = b; id >= 0; id = this.from[slot(id)]) states.push(id);
    states.reverse();
    const points = [], spent = [];
    states.forEach((id, k) => {
      const flight = k && flights.find(({ low, high }) => (low === id && high === states[k - 1]) || (high === id && low === states[k - 1]));
      if (flight) {
        const steps = flight.high === id ? flight.points : [...flight.points].reverse();
        for (const step of steps) { points.push(step); spent.push(this.cost[slot(states[k - 1])]); }
      }
      points.push([px(id % CELLS), this.height[slot(id)], pz(id % CELLS)]); spent.push(this.cost[slot(id)]);
    });
    return this._straighten(points, spent);
  }

  /** Bỏ các điểm gấp khúc nhỏ khi đoạn thẳng thay thế vẫn trống và không tốn hơn. */
  _straighten(points, cost) {
    const result = [points[0]];
    let i = 0;
    while (i < points.length - 1) {
      let best = i + 1;
      for (let j = Math.min(points.length - 1, i + 90); j > i + 1; j--) {
        if (this._clear(points[i], points[j], cost[j] - cost[i])) { best = j; break; }
      }
      result.push(points[best]);
      i = best;
    }
    return result.map(p => p.map(v => Math.round(v * 100) / 100));
  }

  _clear(a, b, budget) {
    const length = Math.hypot(b[0] - a[0], b[2] - a[2]), n = Math.ceil(length / 0.1);
    let feet = a[1], spent = 0;
    for (let k = 1; k <= n; k++) {
      const x = a[0] + (b[0] - a[0]) * k / n, z = a[2] + (b[2] - a[2]) * k / n;
      const h = this.ground.height(x, z, feet);
      if (feet - h > DROP_LIMIT || Math.abs(h - (a[1] + (b[1] - a[1]) * k / n)) > 0.3 || this.ground.blocked(x, z, h, CLEARANCE)) return false;
      feet = h;
      const cell = Math.round((z - Z0) / SIZE) * WIDTH + Math.round((x - X0) / SIZE);
      spent += length / n * (this.paved[cell] || Math.abs(h) > 0.02 ? 1 : GRASS);
    }
    return Math.abs(feet - b[1]) < 0.3 && spent <= budget * 1.02 + 0.3;
  }
}

const DROP_LIMIT = 0.4;
