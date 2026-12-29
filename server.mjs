import { createReadStream, statSync } from 'node:fs';
import { createServer } from 'node:http';
import { extname, join, normalize, resolve, sep } from 'node:path';

// Static server tối giản, không phụ thuộc package ngoài.
// Chạy: npm run dev  ->  http://localhost:8000

const root = resolve(process.cwd());
const port = Number(process.env.PORT) || 8000;

const MIME = {
  '.html': 'text/html; charset=utf-8',
  '.css': 'text/css; charset=utf-8',
  '.js': 'text/javascript; charset=utf-8',
  '.mjs': 'text/javascript; charset=utf-8',
  '.json': 'application/json; charset=utf-8',
  '.glb': 'model/gltf-binary',
  '.gltf': 'model/gltf+json',
  '.wav': 'audio/wav',
  '.mp3': 'audio/mpeg',
  '.png': 'image/png',
  '.jpg': 'image/jpeg',
  '.jpeg': 'image/jpeg',
  '.webp': 'image/webp',
  '.svg': 'image/svg+xml',
  '.bin': 'application/octet-stream',
  '.wasm': 'application/wasm',
};

const server = createServer((request, response) => {
  try {
    const url = new URL(request.url, `http://${request.headers.host}`);
    const pathname = decodeURIComponent(url.pathname);
    if (pathname === '/') {
      response.writeHead(302, { Location: '/maps/index.html' + url.search }).end();
      return;
    }

    const filePath = normalize(join(root, pathname));
    if (!filePath.startsWith(root + sep)) {
      response.writeHead(403).end('Forbidden');
      return;
    }

    const stats = statSync(filePath);
    if (!stats.isFile()) {
      response.writeHead(404).end('Not found');
      return;
    }

    // Tệp chưa đổi thì trình duyệt dùng lại bản đã lưu, khỏi tải lại các file .glb lớn.
    const headers = { 'Cache-Control': 'no-cache', ETag: `"${stats.size}-${Math.round(stats.mtimeMs)}"` };
    if (request.headers['if-none-match'] === headers.ETag) {
      response.writeHead(304, headers).end();
      return;
    }

    response.writeHead(200, {
      ...headers,
      'Content-Type': MIME[extname(filePath).toLowerCase()] || 'application/octet-stream',
      'Content-Length': stats.size,
    });
    if (request.method === 'HEAD') {
      response.end();
      return;
    }
    createReadStream(filePath).on('error', () => response.destroy()).pipe(response);
  } catch {
    response.writeHead(404).end('Not found');
  }
});

server.listen(port, () => {
  console.log(`UTE-Game đang chạy tại http://localhost:${port}`);
});
