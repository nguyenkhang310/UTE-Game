// Dựng tuyến đi bộ giữa các điểm kề nhau của bản đồ toàn trường và kiểm tra điểm đứng.
//   node tools/build_campus_routes.mjs          ghi maps/khuon-vien/routes.json
//   node tools/build_campus_routes.mjs --check  chỉ kiểm tra, không ghi file
import { readFileSync, writeFileSync } from 'node:fs';
import { isMainThread, parentPort, Worker, workerData } from 'node:worker_threads';
import { EYE, Ground } from '../src/campus/ground.js';
import { Paths } from '../src/campus/paths.js';
import { LINKS, PARTS, resolvePlaces } from '../src/campus/places.js';
import { resolveRooms } from '../src/campus/rooms.js';

/** Số luồng tìm tuyến; mỗi luồng giữ bản dữ liệu va chạm riêng nên không cần nhiều. */
const LANES = 3;
const folder = new URL('../maps/khuon-vien/', import.meta.url);
const datas = PARTS.map(name => JSON.parse(readFileSync(new URL(`${name}.json`, folder), 'utf8')));
const ground = new Ground();
for (const data of datas) ground.add(data);
const places = resolvePlaces(datas);
const byKey = new Map(places.map(place => [place.key, place]));
let faults = 0;
const fail = message => { faults++; console.log('LỖI', message); };

const rooms = resolveRooms(datas);
for (const { key, position: [x, y, z] } of isMainThread ? [...places, ...rooms] : []) {
  const feet = y - EYE, floor = ground.height(x, z, feet);
  if (ground.blocked(x, z, floor)) fail(`${key}: điểm đứng nằm trong vật cản`);
  if (Math.abs(feet - floor) > 0.4) fail(`${key}: mắt ở ${y} nhưng sàn ở ${floor.toFixed(2)}`);
}

const paths = new Paths(ground, datas.flatMap(data => data.paved ?? []), datas.flatMap(data => data.passes ?? []));
const feet = ({ position: [x, y, z] }) => [x, ground.height(x, z, y - EYE), z];

/** Đi dọc tuyến từng bước 4 cm như người chơi; trả về mô tả chỗ hụt chân hoặc vướng, không có thì null. */
function trip(route) {
  let [x, h, z] = route[0];
  for (const [tx, , tz] of route.slice(1)) {
    const n = Math.max(1, Math.ceil(Math.hypot(tx - x, tz - z) / 0.04)), dx = (tx - x) / n, dz = (tz - z) / n;
    for (let k = 0; k < n; k++) {
      x += dx; z += dz;
      const next = ground.height(x, z, h), at = `${x.toFixed(2)}, ${next.toFixed(2)}, ${z.toFixed(2)}`;
      if (h - next > 0.4) return `hụt chân từ ${h.toFixed(2)} tại ${at}`;
      if (ground.blocked(x, z, next)) return `vướng tại ${at}`;
      h = next;
    }
  }
  return null;
}

/** Phần việc của một luồng: 'loang' dò phòng từ cổng, số k tìm mỗi tuyến thứ k, k + LANES, … */
function work(task) {
  const notes = [], routes = {};
  if (task === 'loang') {
    // Loang một lần từ cổng: phòng nào không chạm tới nghĩa là cửa, cầu thang hay hành lang bị chặn.
    const flights = paths.flights();
    for (const line of paths.stuck) notes.push(['LỖI', `lối hẹp quanh ${line[1].map(v => v.toFixed(1)).join(', ')} không đi lọt`]);
    const gate = byKey.get('cong').position, walkable = paths.find([gate[0], 0, gate[2]]);
    for (const place of [...places, ...rooms]) if (!walkable(feet(place))) notes.push(['LỖI', `${place.key}: không đi bộ tới được từ cổng`]);
    return { notes, routes, flights: flights.length };
  }
  // Mỗi phòng: đi thử từng bước ngắn từ phòng liền trước trong cùng tòa (phòng đầu thì từ điểm tham quan gần nhất),
  // để lộ khe hở ở bậu cửa mà lưới 0,75 m không thấy.
  const outside = places.filter(({ position }) => position[1] < 2.6);
  rooms.forEach((room, i) => {
    if (i % LANES !== task) return;
    const gap = ({ position: [x, , z] }) => Math.hypot(x - room.position[0], z - room.position[2]);
    const start = rooms[i - 1]?.building === room.building ? rooms[i - 1] : outside.reduce((best, place) => (gap(place) < gap(best) ? place : best));
    const route = paths.find(feet(start), feet(room)), bad = route && trip(route);
    if (bad) notes.push(['LỖI', `${room.key} từ ${start.key}: ${bad}`]);
  });
  for (const [a, b] of LINKS.filter((_, i) => i % LANES === task)) {
    const [from, to] = [byKey.get(a), byKey.get(b)];
    if (!from || !to) { notes.push(['LỖI', `liên kết ${a} – ${b} dùng khóa không tồn tại`]); continue; }
    const route = paths.find(feet(from), feet(to));
    if (!route) { notes.push(['LỖI', `${a} – ${b}: không có đường đi bộ`]); continue; }
    const bad = trip(route);
    if (bad) notes.push(['LỖI', `${a} – ${b}: ${bad}`]);
    const length = route.slice(1).reduce((sum, p, i) => sum + Math.hypot(p[0] - route[i][0], p[2] - route[i][2]), 0);
    const straight = Math.hypot(from.position[0] - to.position[0], from.position[2] - to.position[2]);
    if (length > straight * 2.2 + 25) notes.push(['vòng', `${a} – ${b}: ${length.toFixed(0)} m, đường chim bay ${straight.toFixed(0)} m`]);
    routes[`${a}|${b}`] = route;
  }
  return { notes, routes };
}

if (!isMainThread) {
  parentPort.postMessage(work(workerData));
  process.exit();
}
const began = performance.now();
const results = await Promise.all(['loang', ...Array(LANES).keys()].map(task => new Promise((done, broken) => {
  new Worker(new URL(import.meta.url), { workerData: task }).once('message', done).once('error', broken);
})));
for (const [kind, text] of results.flatMap(result => result.notes)) kind === 'LỖI' ? fail(text) : console.log(kind, text);
const found = Object.assign({}, ...results.map(result => result.routes));
const routes = Object.fromEntries(LINKS.map(link => link.join('|')).filter(key => found[key]).map(key => [key, found[key]]));
for (const { key, box } of rooms) if (!box) fail(`${key}: chưa có hộp phòng`);
console.log(`${places.length} điểm, ${rooms.length} phòng, ${results[0].flights} cửa và vế thang, ${Object.keys(routes).length}/${LINKS.length} tuyến, ${faults} lỗi, ${(performance.now() - began).toFixed(0)} ms`);
if (!process.argv.includes('--check')) writeFileSync(new URL('routes.json', folder), JSON.stringify(routes));
process.exitCode = faults ? 1 : 0;
