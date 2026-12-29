// Coordinates are in Three.js metres (Y up). Ground views come from GLB extras.
// References: https://360.hcmute.edu.vn/ and VR360 HCMUTE (2026-11-26).
// Tour links establish adjacency, not surveyed distances. See docs/campus-tour.md.
export const CAMPUS_MAPS = {
  // Bản ghép cả trường, có trang riêng trong src/campus/.
  'khuon-vien': { title: 'Toàn khuôn viên', url: 'maps/khuon-vien/index.html' },
  'trung-tam': {
    title: 'Tòa nhà Trung tâm', url: 'maps/trung-tam/index.html',
    target: [20, 0, -15], span: [255, 190], elevation: 0.96,
    description: 'Cổng A phía trước, lệch trái vườn. Đường cong dẫn tới Trung tâm; sân bóng bên phải.',
    points: [
      { key: 'cong', title: 'Cổng A · Võ Văn Ngân', detail: 'Cổng phía trước khuôn viên. Qua lối mở để tới đường vòng bên trái vườn.' },
      { key: 'sau-cong', title: 'Khuôn viên sau cổng', detail: 'Theo nhánh cong bên trái vườn tới góc tòa Trung tâm, hoặc rẽ phải tới trục đi bộ giữa vườn.', position: [-43.8, 1.69, 27.5], yaw: 0 },
      { key: 'toa-nha', title: 'Sân trung tâm', detail: 'Trục đi bộ qua vườn, nhìn chính diện tòa nhà.' },
      { key: 'hanh-chinh', title: 'Lối hành chính', detail: 'Đường bên trái uốn quanh vườn, nối đường ngang phía trước.' },
      { key: 'sanh', title: 'Sảnh hành chính', detail: 'Sảnh tầng trệt, sau tam cấp chính.', anchor: [0.8, 7, -41] },
      { key: 'san-bong', title: 'Sân bóng', detail: 'Sân cỏ bên phải Trung tâm, qua đường dọc và khe lưới.' },
      { key: 'cua-san', title: 'Lối vào sân bóng', detail: 'Khe mở của lưới phía giáp tòa nhà.', position: [67, 1.69, -18], yaw: -Math.PI / 2 },
      { key: 'sang-e', title: 'Đường sang Khu E', detail: 'Điểm nối từ lối Hành chính. Bấm bên dưới để chuyển sang Khu E.', position: [-59.35, 1.69, -32], yaw: Math.PI / 2,
        travel: { map: 'khu-e', view: 'tu-trung-tam', label: 'Đi tiếp sang Khu E' } },
    ],
    routes: [
      [[-43.8,58],[-43.8,39],[-43.8,27.5],[-43.8,17.65],[-52,2],[-57.7,-12.5],[-59.35,-22.5],[-59.35,-32],[-16,-32],[-16,-23],[0,-23],[0,-28],[0,-35],[0.81,-48.2]],
      [[-43.8,17.65],[0,17.65],[59.35,17.65],[59.35,-18],[67,-18],[71,-18],[71,-35.45],[104,-35.45]],
      [[0,17.65],[0,9.3],[0,-23]],
    ],
  },
  'khu-e': {
    title: 'Khu E', url: 'maps/khu-e/index.html',
    target: [-9, 0, -33], span: [203, 134], elevation: 1.03,
    description: 'Vườn trước khoa Cơ khí, nhà thể thao bên trái và sân xưởng phía trước.',
    points: [
      { key: 'loi-vao', title: 'Lối vào Khu E', detail: 'Đường ngang trước vườn, rẽ về sân xưởng.' },
      { key: 'vuon', title: 'Vườn · lối gạch màu', detail: 'Lối đi giữa vườn dẫn thẳng tới sảnh khoa.' },
      { key: 'khoa', title: 'Khoa Cơ khí', detail: 'Mái đón xanh, lam trắng và tam cấp vào sảnh.' },
      { key: 'nha-the-thao', title: 'Nhà thể thao', detail: 'Bên trong mái vòm, sân tennis và bóng chuyền.', anchor: [-34.3, 15, -36.72] },
      { key: 'xuong', title: 'Sân xưởng cơ khí', detail: 'Sân rộng trước dãy xưởng và nhà thể thao.' },
      { key: 'tu-trung-tam', title: 'Đường về Trung tâm', detail: 'Nhánh phía phải vườn nối về khu Hành chính.', position: [62, 1.69, 0], yaw: Math.PI / 2,
        travel: { map: 'trung-tam', view: 'sang-e', label: 'Đi tiếp về Trung tâm' } },
    ],
    routes: [
      [[62,0],[6.05,0],[-29,0],[-76.9,0],[-76.9,-12.1]],
      [[6.05,0],[6.05,-8.2],[6.05,-32.4],[7.73,-32.4]],
      [[-29,0],[-29,-23],[-41.5,-23],[-41.5,-29],[-34.3,-29],[-34.3,-36.72]],
    ],
  },
  'khu-a': {
    // Khu A opens at street level in the shared viewer.
    title: 'Khu A', url: 'maps/khu-a/index.html',
  },
  'khu-b': {
    title: 'Khu B', url: 'index.html',
    target: [-17, 0, 17.5], span: [94, 144], elevation: 1.12,
    description: 'Bảng khoa → rẽ phải dưới cầu nối → sân trong. Vườn miếu ở phía ngoài.',
    points: [
      { key: 'cua-khoa', title: 'Bảng khoa', detail: 'Bảng khoa bên trái, đường rẽ vào sân B bên phải.', position: [-10.02,1.65,28.13], yaw: .337 },
      { key: 'cau-noi', title: 'Dưới cầu nối', detail: 'Lối bê tông vào sân, cầu thang ngoài nằm bên phải.', position: [-9.36,1.65,23.6], yaw: -.054 },
      { key: 'san-trong', title: 'Sân trong Khu B', detail: 'Sân có bồn cong, cây lớn và chữ B.', position: [-9.09,1.65,18.9], yaw: -.247 },
      { key: 'vuon-mieu', title: 'Lối gạch vườn miếu', detail: 'Vườn ghế đá và lối đi cạnh bãi xe.', position: [-25.98,1.65,26.58], yaw: 1.807 },
      { key: 'mieu', title: 'Miếu thờ', detail: 'Đứng trước mặt thờ. Vào đi bộ và bấm E để thắp nhang.', position: [-34.4,1.65,32.4], yaw: Math.PI },
    ],
    routes: [
      [[-10.02,28.13],[-9.36,28.13],[-9.36,23.6],[-9.09,18.9]],
      [[-10.02,28.13],[-25.98,26.58],[-29,26.58],[-29,32.5],[-34.4,32.5],[-34.4,32.4]],
    ],
  },
};

const root = new URL('../../', import.meta.url);
export function mapURL(id, view) {
  const url = new URL(CAMPUS_MAPS[id].url, root);
  if (view) url.searchParams.set('view', view);
  return url.href;
}
