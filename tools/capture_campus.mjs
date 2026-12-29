// Chụp lại ảnh của khuôn viên từ chính cảnh trong game (không cần cài thêm gói nào):
//   maps/khuon-vien/ban-do.webp        ảnh nền bản đồ nhỏ, nhìn thẳng từ trên xuống
//   maps/khuon-vien/preview-night.jpg  ảnh ở trang chọn bản đồ
//   maps/khuon-vien/kich-thuoc.json    cỡ các file .glb cho thanh tải
// Cần Google Chrome. Mở máy chủ trước (npm run dev) rồi chạy: node tools/capture_campus.mjs [cổng]
import { spawn } from 'node:child_process';
import { mkdtempSync, readdirSync, rmSync, statSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import path from 'node:path';

const OUT = path.resolve(import.meta.dirname, '../maps/khuon-vien');
const url = `http://localhost:${process.argv[2] ?? 8000}/maps/khuon-vien/index.html`;
const chromePath = process.env.CHROME ?? {
  darwin: '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',
  win32: 'C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe',
}[process.platform] ?? 'google-chrome';

const sizes = Object.fromEntries(readdirSync(OUT).filter(name => name.endsWith('.glb')).map(name => [name.slice(0, -4), statSync(path.join(OUT, name)).size]));
writeFileSync(path.join(OUT, 'kich-thuoc.json'), JSON.stringify(sizes));

const profile = mkdtempSync(path.join(tmpdir(), 'ute-chup-'));
const chrome = spawn(chromePath, ['--headless=new', '--remote-debugging-port=0', `--user-data-dir=${profile}`, '--enable-gpu', '--ignore-gpu-blocklist', '--window-size=1600,900', '--mute-audio', 'about:blank'], { stdio: ['ignore', 'ignore', 'pipe'] });
const finish = code => { chrome.once('exit', () => { rmSync(profile, { recursive: true, force: true, maxRetries: 5, retryDelay: 100 }); process.exit(code); }); chrome.kill(); };

try {
  const endpoint = await new Promise((resolve, reject) => {
    let text = '';
    chrome.on('error', reject);
    chrome.stderr.on('data', data => { const found = (text += data).match(/DevTools listening on (ws:\S+)/); if (found) resolve(found[1]); });
    setTimeout(() => reject(new Error('Chrome không khởi động được')), 20000).unref();
  });
  const socket = new WebSocket(endpoint);
  await new Promise((resolve, reject) => { socket.onopen = resolve; socket.onerror = reject; });
  let id = 0;
  const waiting = new Map();
  socket.onmessage = ({ data }) => { const message = JSON.parse(data), done = waiting.get(message.id); waiting.delete(message.id); done?.(message); };
  const send = (method, params = {}, sessionId) => new Promise((resolve, reject) => {
    waiting.set(++id, message => (message.error ? reject(new Error(message.error.message)) : resolve(message.result)));
    socket.send(JSON.stringify({ id, method, params, sessionId }));
  });
  const { targetId } = await send('Target.createTarget', { url });
  const { sessionId } = await send('Target.attachToTarget', { targetId, flatten: true });
  await send('Emulation.setDeviceMetricsOverride', { width: 1600, height: 900, deviceScaleFactor: 1, mobile: false }, sessionId);
  const run = async expression => {
    const { result, exceptionDetails } = await send('Runtime.evaluate', { expression, awaitPromise: true, returnByValue: true }, sessionId);
    if (exceptionDetails) throw new Error(exceptionDetails.exception?.description ?? exceptionDetails.text);
    return result.value;
  };
  const deadline = Date.now() + 60000;
  while (!await run('window.__campus?.tour.mode === "aerial" && document.querySelector("#loading").hidden')) {
    if (Date.now() > deadline) throw new Error(`Không mở được ${url}`);
    await new Promise(resolve => setTimeout(resolve, 300));
  }
  const save = async (name, script) => {
    const data = await run(script);
    writeFileSync(path.join(OUT, name), Buffer.from(data.split(',')[1], 'base64'));
    console.log(`${name}: ${(statSync(path.join(OUT, name)).size / 1024).toFixed(0)} KB`);
  };
  await save('preview-night.jpg', `(() => {
    const c = window.__campus, view = c.tour.air;
    c.renderer.setAnimationLoop(null);
    c.renderer.setPixelRatio(1); c.composer.setPixelRatio(1);
    c.renderer.setSize(1280, 720, false); c.composer.setSize(1280, 720);
    view.aspect = 16 / 9; view.updateProjectionMatrix();
    const near = { distance: 235, azimuth: -0.42, elevation: 0.42 };
    c.tour.net.visible = false;
    for (const pose of [c.tour.wish, c.tour.orbit]) { Object.assign(pose, near); pose.target.set(2, 0, -62); }
    for (let k = 0; k < 3; k++) { c.tour.dirty = true; c.frame(1 / 60); }
    return c.renderer.domElement.toDataURL('image/jpeg', 0.86);
  })()`);
  await save('ban-do.webp', `(() => {
    const { THREE, scene, renderer, world, night, tour } = window.__campus;
    const [x0, z0, width, depth] = [-290, -376, 510, 476]; // trùng MAP trong src/campus/tour.js
    renderer.setSize(width * 2, depth * 2, false);
    const top = new THREE.OrthographicCamera(-width / 2, width / 2, depth / 2, -depth / 2, 1, 400);
    top.position.set(x0 + width / 2, 300, z0 + depth / 2);
    top.up.set(0, 0, -1);
    top.lookAt(top.position.x, 0, top.position.z);
    scene.fog.density = 0;
    night.hemi.intensity = 2.6;
    night.pools.visible = night.glows.visible = tour.net.visible = false;
    world.cull(top.position, true, true);
    renderer.render(scene, top);
    return renderer.domElement.toDataURL('image/webp', 0.82);
  })()`);
  finish(0);
} catch (error) {
  console.error(error.message);
  finish(1);
}
