// Các điểm tham quan của toàn khuôn viên. Tọa độ Three.js (mét), y là cao độ mắt.
// Điểm có sẵn `viewKey` trong GLB chỉ ghi khóa; vị trí và hướng lấy từ JSON của khu.
// Bố trí đối chiếu tour VR360, tour 360.hcmute.edu.vn, ảnh vệ tinh và ảnh thực địa 11–12/2026.

export const PARTS = ['nen', 'trung-tam', 'mat-tien', 'khu-a', 'khu-f', 'khu-b', 'khu-e', 'noi-that', 'ham', 'quan', 'khu-bc', 'co-khi', 'vien-ngon-ngu'];

export const GROUPS = {
  'trung-tam': { title: 'Cổng chính và Trung tâm', tint: '#ffcf7a' },
  'khu-a': { title: 'Hội trường và Khu A', tint: '#ff9d6b' },
  'khu-b': { title: 'Khu B, C, D và miếu', tint: '#ff6f61' },
  'khu-f': { title: 'Khu F và xưởng', tint: '#8fd0c8' },
  'khu-e': { title: 'Khu E và thể thao', tint: '#9db9ff' },
};

// rank 1 luôn hiện tên trên toàn cảnh; rank 2 hiện khi còn chỗ hoặc phóng to.
export const PLACES = [
  { key: 'cong', group: 'trung-tam', rank: 1, title: 'Cổng chính · Võ Văn Ngân', detail: 'Khung gạch cam, dầm lam trắng mang tên trường và hàng cờ phía trên.', anchor: [-22, 9.5, 44.5] },
  { key: 'tuong-ute', group: 'trung-tam', rank: 3, title: 'Tường UTE', detail: 'Tường đá vân be, chữ UTE xanh cobalt và dòng Since 1962.', anchor: [-36, 4, 54] },
  { key: 'sau-cong', group: 'trung-tam', rank: 2, title: 'Khuôn viên sau cổng', detail: 'Đầu đại lộ cong, bên phải là vườn cây dầu trước tòa Trung tâm.', anchor: [-24, 3, 33] },
  { key: 'gift-shop', group: 'trung-tam', rank: 2, title: 'Gift shop HCM-UTE', detail: 'Tiệm quà lưu niệm cột xanh đậm, trong sáng đèn và mở cửa.', anchor: [-46.4, 6, 33.6] },
  { key: 'cong-vien', group: 'trung-tam', rank: 2, title: 'Công viên Trung tâm', detail: 'Lối đá xám và dãy ghế đá trắng chạy song song đại lộ.', anchor: [-62, 4, 2] },
  { key: 'hang-quan', group: 'trung-tam', rank: 3, title: 'Dãy hàng quán', detail: 'Các quán nhìn ra sân nhựa trước cổng, vài nơi còn mở đèn.', anchor: [30, 6, 31] },
  { key: 'toa-nha', group: 'trung-tam', rank: 1, title: 'Tòa nhà Trung tâm', detail: 'Sân gạch lát chữ 60 HCMUTE, bảng tên phát sáng trên đỉnh tháp.', anchor: [0, 58, -60] },
  { key: 'sanh', group: 'trung-tam', rank: 2, title: 'Sảnh hành chính', detail: 'Sảnh tầng trệt sau tam cấp chính.', anchor: [0.8, 9, -44] },
  { key: 'beehive', group: 'trung-tam', rank: 1, title: 'Beehive · Debut Center', detail: 'Tầng hầm tòa Trung tâm: vách kệ tổ ong gỗ, ghế gấp khúc và vòng đèn lục giác. Đi thang cạnh sảnh hoặc thang máy nút B.', anchor: [21, 7, -42] },
  { key: 'goc-se-chia', group: 'trung-tam', rank: 3, title: 'Góc sẻ chia UTE', detail: 'Khoảng nghỉ dưới tầng hầm, ngay trước ba cửa thang máy.', anchor: [6, 5, -41] },
  { key: 'thu-vien-so', group: 'trung-tam', rank: 2, title: 'Thư viện số Beehive', detail: 'Phòng đọc sau vách kính trong tầng hầm, kệ sách và máy tra cứu.', anchor: [-33, 7, -42] },
  { key: 'duong-truoc', group: 'trung-tam', rank: 3, title: 'Hàng cau trước dãy A2', detail: 'Lối sát mặt nhà giữa hàng cau vua và dãy ô đỗ xe lát gạch.', anchor: [-42, 5, -42] },
  { key: 'san-a2', group: 'trung-tam', rank: 1, title: 'Sân trong A2 – A3', detail: 'Giếng trời bốn tầng, sàn lục giác nâu đen, quán cà phê và chậu xoan.', anchor: [-32, 22, -66] },
  { key: 'san-a4', group: 'trung-tam', rank: 1, title: 'Sân trong A4 – A5', detail: 'Giếng trời phía đông, có cầu nối các tầng và bàn tự học.', anchor: [32, 22, -66] },
  { key: 'hanh-chinh', group: 'trung-tam', rank: 2, title: 'Đại lộ hông dãy A2', detail: 'Đường dọc phía tây tòa nhà, rẽ được sang Khu E và lên Khu A.', anchor: [-59.6, 3, -33] },
  { key: 'synary', group: 'trung-tam', rank: 1, title: 'Synary Coffee', detail: 'Quán góc tòa siêu thị sinh viên, biển đen chữ trắng, bậc đá đen và bồn hoa trước cửa kính.', anchor: [-79, 11, -42] },
  { key: 'synary-trong', group: 'trung-tam', rank: 3, title: 'Trong quán Synary', detail: 'Trần đen treo vòng đèn lục giác, vách tổ ong, cây hoa vàng giữa quán và quầy nan gỗ.', anchor: [-84, 6, -45] },
  { key: 'thanh-dat', group: 'trung-tam', rank: 1, title: 'Cửa hàng Thành Đạt', detail: 'Cửa hàng tiện lợi ở đầu bắc tòa siêu thị, mặt kính sáng đèn, bàn dù đỏ ngoài vỉa hè.', anchor: [-79, 11, -63] },
  { key: 'thanh-dat-trong', group: 'trung-tam', rank: 3, title: 'Trong cửa hàng Thành Đạt', detail: 'Ba dãy kệ hàng, tủ mát cuối phòng, quầy tính tiền và bàn ghế nhựa đỏ, xanh.', anchor: [-84, 6, -62] },
  { key: 'can-tin', group: 'trung-tam', rank: 2, title: 'Căn tin A', detail: 'Nhà ăn trệt để trống tường, mái bạt xanh ngọc, sau lưng tòa siêu thị.', anchor: [-82, 9, -89] },
  { key: 'san-bong', group: 'trung-tam', rank: 1, title: 'Sân bóng', detail: 'Sân cỏ nhân tạo có sáu trụ đèn, bên phải Trung tâm.', anchor: [96, 4, -33] },
  { key: 'bai-xe', group: 'trung-tam', rank: 2, title: 'Bãi giữ xe sinh viên', detail: 'Các dãy mái tôn gắn pin mặt trời phía đông sân bóng.', anchor: [178, 5, -36] },

  { key: 'sau-trung-tam', group: 'khu-a', rank: 1, title: 'Đường sau tòa Trung tâm', detail: 'Đường nhựa vạch vàng, một bên là hàng xe đỗ và dốc cỏ, bên kia là hàng hoàng nam thẳng tắp.', anchor: [22, 3, -104] },
  { key: 'duong-sau', group: 'khu-a', rank: 2, title: 'Khúc cua vườn hoa', detail: 'Đoạn đường cong từ hông dãy A3 sang Hội trường.', anchor: [-31, 3, -106] },
  { key: 'vuon-hoa', group: 'khu-a', rank: 1, title: 'Vườn hoa trước Khu A', detail: 'Hồ súng lát gạch men xanh, lối đá cong viền chậu hoa, cây đa rễ phụ và liễu rủ.', anchor: [-33.6, 4, -129.6] },
  { key: 'via-he', group: 'khu-a', rank: 1, title: 'Hội trường', detail: 'Mặt trước Hội trường. Hai lối bên hông dẫn vào khán phòng.', position: [2.8, 1.69, -101.5], yaw: 0, pitch: 0.12, anchor: [3.5, 14, -136] },
  { key: 'hoi-truong', group: 'khu-a', rank: 3, title: 'Trong Hội trường', detail: 'Sân khấu màn đỏ và các dãy ghế gập, đèn khán phòng gần như tắt hết.', anchor: [3.5, 12, -148] },
  { key: 'san-be-tong', group: 'khu-a', rank: 2, title: 'Sân bê tông', detail: 'Sân bóng chuyền ngoài trời kiêm chỗ đỗ xe cạnh Hội trường.', anchor: [42, 2, -131] },
  { key: 'san-nho', group: 'khu-a', rank: 2, title: 'Sảnh trệt Khu A', detail: 'Khoảng sảnh dưới sân tầng 2, giữa Hội trường và vành lớp học.', anchor: [9.9, 3, -161] },
  { key: 'san-tang-2', group: 'khu-a', rank: 2, title: 'Sân tầng 2', detail: 'Sân nối các dãy, mái vòm xanh ngọc, bàn học màu cam và chậu hoa giấy.', anchor: [-7.6, 9, -158] },
  { key: 'tret-06', group: 'khu-a', rank: 2, title: 'Hành lang tầng trệt', detail: 'Hành lang gạch cam ôm quanh sân cây, cửa lớp nằm một bên.', anchor: [-10.5, 3, -176] },
  { key: 'tang-2-06', group: 'khu-a', rank: 3, title: 'Hành lang tầng 2', detail: 'Hành lang tầng 2 của vành lớp học, nhìn xuống sân cây.', anchor: [2.4, 7, -175] },
  { key: 'tang-3-06', group: 'khu-a', rank: 3, title: 'Hành lang tầng 3', detail: 'Tầng trên cùng của vành lớp học.', anchor: [-5.2, 11, -184] },
  { key: 'san-cay', group: 'khu-a', rank: 1, title: 'Sân cây Khu A', detail: 'Sân giữa bốn dãy lớp ba tầng, lát đá xám, có bách tán và các gốc sứ.', anchor: [3.5, 16, -211] },
  { key: 'rung-cay', group: 'khu-a', rank: 2, title: 'Lối cây phía đông', detail: 'Lối bê tông nhỏ giữa hàng rào cắt thẳng và rừng dầu. Rất tối.', anchor: [40, 17, -215] },
  { key: 'duong-tay', group: 'khu-a', rank: 2, title: 'Đường phía tây', detail: 'Đường dọc dưới hàng dầu cao, qua Khu D lên vườn miếu.', anchor: [-59.6, 3, -118] },

  { key: 'cua-khoa', group: 'khu-b', rank: 1, title: 'Khoa Hóa học và Khoa học Sự sống', detail: 'Khu B: bậc đá lên hành lang, biển khoa treo trên lan can tầng 2.', position: [-25.2, 1.69, -268.4], yaw: -0.85, pitch: 0.08, anchor: [-16.4, 15, -300] },
  { key: 'khoa-xay-dung', group: 'khu-b', rank: 1, title: 'Khoa Xây dựng', detail: 'Cánh đông Khu B: các xưởng nghề xây dựng, vật liệu, trắc địa và MEP.', position: [30.9, 1.69, -269.6], yaw: 0.92, pitch: 0.1, anchor: [22.8, 15, -300] },
  { key: 'thu-vien', group: 'khu-b', rank: 1, title: 'Thư viện', detail: 'Lối vào Thư viện ở mặt quay sang Khu B, giữa hai cầu nối.', position: [9.2, 1.69, -272.4], yaw: 2.35, pitch: 0.06, anchor: [3, 16, -259] },
  { key: 'cau-noi', group: 'khu-b', rank: 3, title: 'Dưới cầu nối', detail: 'Cầu nối tầng 2 bụng cong trước bậc khoa Hóa, thang ngoài ở cuối cầu.', position: [-7.4, 1.69, -271.4], yaw: 0.62, pitch: 0.1 },
  { key: 'san-trong', group: 'khu-b', rank: 2, title: 'Sân trong Khu B', detail: 'Lối bê tông, hàng ghế đá, bồn cây cong và chữ B trên thanh ngang.', position: [-7.5, 1.69, -277.6], yaw: -0.55, pitch: 0.04, anchor: [3, 8, -290] },
  { key: 'vuon-mieu', group: 'khu-b', rank: 3, title: 'Lối gạch vườn miếu', detail: 'Ngã rẽ giữa Khu B, Khu C và khu vườn có miếu thờ.', position: [-29.4, 1.69, -271.9], yaw: -2.6 },
  { key: 'lop-d', group: 'khu-b', rank: 3, title: 'Phòng học Khu B', detail: 'Lớp học trên tầng 2 cánh đông, nhìn xuống sân trong.' },
  { key: 'lab-hoa', group: 'khu-b', rank: 2, title: 'Phòng thí nghiệm Hóa', detail: 'B109 Quá trình và Thiết bị: giàn chưng cất, bàn gỗ nâu, tủ sấy.', anchor: [-16.4, 11, -284] },
  { key: 'nghe-xay-dung', group: 'khu-b', rank: 2, title: 'Xưởng Nghề Xây dựng', detail: 'B103: tường gạch xây dở, lồng thép cột, giàn giáo, máy trộn.', anchor: [22.8, 11, -305] },
  { key: 'khu-c', group: 'khu-b', rank: 2, title: 'Khu C', detail: 'Tòa năm tầng gạch cam lan can trắng, có thang máy kính ở đầu phía miếu.', position: [-31.6, 1.69, -286.2], yaw: 0.5, pitch: 0.14, anchor: [-43.5, 22, -308] },
  { key: 'sanh-c', group: 'khu-b', rank: 3, title: 'Sảnh Khu C', detail: 'Lối xuyên cạnh phòng C-100: ghế inox, đồng hồ, cầu thang sơn xanh nhạt.', position: [-39.4, 2.44, -279.1], yaw: 1.5 },
  { key: 'ge-ute', group: 'khu-b', rank: 3, title: 'GE-UTE Training Center', detail: 'Phòng đào tạo tự động hóa ở tầng trệt Khu C.' },
  { key: 'dien-tu', group: 'khu-b', rank: 3, title: 'Phòng tự động hóa', detail: 'Bàn gỗ gắn bảng PLC, tường chữ đỏ xám, tủ gỗ dọc cửa sổ.' },
  { key: 'dien-tu-2', group: 'khu-b', rank: 3, title: 'Thực hành điện tử', detail: 'Các bàn khung xám đánh số, chân tường xanh dương.' },
  { key: 'may-dien', group: 'khu-b', rank: 3, title: 'Phòng máy điện', detail: 'Bàn mặt đỏ, ghế tựa xanh và vách kính mờ. Đèn đã tắt.' },
  { key: 'he-thong-dien', group: 'khu-b', rank: 3, title: 'Thí nghiệm hệ thống điện', detail: 'Dãy bàn khung xám và các tủ điện màu kem dọc tường.' },
  { key: 'trong-thu-vien', group: 'khu-b', rank: 2, title: 'Trong Thư viện', detail: 'Quầy thủ thư, các dãy kệ sách hai mặt và bàn đọc.', anchor: [12, 14, -259] },
  { key: 'mieu', group: 'khu-b', rank: 1, title: 'Miếu thờ', detail: 'Ánh lửa đỏ giữa vườn. Đứng trước mặt thờ và bấm E để thắp nhang.', position: [-24.4, 1.69, -264.9], yaw: Math.PI, anchor: [-24.4, 3, -262.35] },
  { key: 'ktx', group: 'khu-b', rank: 1, title: 'Ký túc xá D', detail: 'Dãy phòng bốn tầng ở phía bắc khuôn viên.', anchor: [22, 17, -368] },

  { key: 'giao-lo', group: 'khu-f', rank: 2, title: 'Giao lộ phía đông', detail: 'Ngã tư nối Trung tâm, sân bóng, dãy A và Khu F.', anchor: [59.4, 3, -104] },
  { key: 'viet-duc', group: 'khu-f', rank: 1, title: 'Trung tâm Việt Đức', detail: 'Nhà hai tầng mái xanh ngọc cạnh giao lộ.', anchor: [95, 12, -126] },
  { key: 'f1', group: 'khu-f', rank: 1, title: 'Tòa nhà F1', detail: 'Tám tầng, khung cam đào và mặt kính xanh két. Hai cầu thang sau sảnh lên bảy lầu phòng học.', anchor: [98, 34, -165] },
  { key: 'sanh-f1', group: 'khu-f', rank: 3, title: 'Sảnh tòa F1', detail: 'Sảnh trệt với quầy trực và hai cửa thang máy.', anchor: [98, 4, -156] },
  { key: 'xuong-oto', group: 'khu-f', rank: 1, title: 'Xưởng khung gầm ô tô', detail: 'Cửa cuốn kéo lên một nửa, đèn tuýp bên trong còn sáng.', anchor: [110, 9, -238] },
  { key: 'trong-xuong', group: 'khu-f', rank: 3, title: 'Trong xưởng khung gầm', detail: 'Xe van trên cầu nâng vàng, bàn nguội chân xanh, tủ điều khiển xanh ngọc.', anchor: [114, 9, -228] },
  { key: 'xuong-diesel', group: 'khu-f', rank: 2, title: 'Xưởng Diesel', detail: 'Bàn nguội dài sát cửa sổ song trắng, cụm bơm cao áp và tranh sơ đồ động cơ.', anchor: [79, 9, -197] },
  { key: 'xuong-xang', group: 'khu-f', rank: 2, title: 'Xưởng động cơ xăng', detail: 'Bàn mặt đỏ xếp chữ U, tủ mô hình động cơ cam và xanh dương.', anchor: [104, 9, -197] },
  { key: 'xuong-lanh', group: 'khu-f', rank: 2, title: 'Xưởng nhiệt - điện lạnh', detail: 'Giá máy lạnh thực tập, thùng sấy bọc tôn bạc và dàn ống nước nóng.', anchor: [81, 9, -238] },
  { key: 'xuong-go', group: 'khu-f', rank: 2, title: 'Xưởng thực tập gỗ', detail: 'Máy cưa vanh, máy bào cuốn dưới đường ống hút bụi bạc.', anchor: [89, 8, -281] },
  { key: 'xuong-dong-son', group: 'khu-f', rank: 2, title: 'Xưởng đồng sơn', detail: 'Buồng sơn xanh, xe cũ trên cầu nâng và hai thân xe trần.', anchor: [121, 8, -281] },
  { key: 'cong-lvc', group: 'khu-f', rank: 1, title: 'Cổng Lê Văn Chí', detail: 'Cổng phía đông ra đường Lê Văn Chí. Ban đêm cổng khóa.', anchor: [205, 7, -84.6] },

  { key: 'loi-vao', group: 'khu-e', rank: 2, title: 'Đường vào Khu E', detail: 'Đường nội bộ trước vườn, một bên rẽ vào sân xưởng.' },
  { key: 'vuon', group: 'khu-e', rank: 3, title: 'Vườn lối gạch màu', detail: 'Lối gạch nhiều màu dẫn thẳng tới sảnh khoa.' },
  { key: 'khoa', group: 'khu-e', rank: 1, title: 'Khoa Cơ khí', detail: 'Mái đón xanh, lam trắng và sảnh lõm giữa hai cánh nhà bốn tầng.', anchor: [-157, 17, -78] },
  { key: 'sanh-co-khi', group: 'khu-e', rank: 3, title: 'Sảnh Khoa Cơ khí', detail: 'Từ sảnh rẽ hai bên hành lang vào các phòng thí nghiệm, thang bộ ở phía sau.' },
  { key: 'automation-hub', group: 'khu-e', rank: 2, title: 'Automation Hub', detail: 'Robot cam, các trạm nhôm định hình và bàn vàng dọc cửa sổ.', anchor: [-172, 8, -78] },
  { key: 'cnc-robot', group: 'khu-e', rank: 3, title: 'Phòng CNC và Robot', detail: 'Hai trung tâm gia công, máy đo tọa độ và máy in 3D trước tường cam.' },
  { key: 'industry-lab', group: 'khu-e', rank: 3, title: 'Industry Factory Lab', detail: 'Hai dãy trạm sản xuất tự động nối dài tới biển xanh đầu phòng.' },
  { key: 'co-dien-tu', group: 'khu-e', rank: 3, title: 'Phòng cơ điện tử', detail: 'Các trạm mô hình sản xuất trên bục trắng, tường xanh nhạt.' },
  { key: 'iot-lab', group: 'khu-e', rank: 3, title: 'Phòng IoT', detail: 'Bàn gỗ họp nhóm, màn hình lớn và dãy trạm cảm biến.' },
  { key: 'phong-uav', group: 'khu-e', rank: 2, title: 'Phòng bay UAV', detail: 'Rèm xanh lá ba mặt quanh sàn bay, máy bay không người lái còn lơ lửng.', anchor: [-143, 8, -92] },
  { key: 'nha-the-thao', group: 'khu-e', rank: 1, title: 'Nhà thể thao', detail: 'Mái vòm xanh mint, bên trong có sân tennis và sân bóng chuyền.', anchor: [-208, 14, -82] },
  { key: 'xuong', group: 'khu-e', rank: 2, title: 'Sân xưởng cơ khí', detail: 'Sân rộng trước dãy xưởng, cạnh nhà thể thao.' },
  { key: 'xuong-co-khi', group: 'khu-e', rank: 1, title: 'Xưởng cơ khí', detail: 'Các dãy máy tiện, máy phay dưới mái răng cưa, nền gạch tàu kẻ vạch vàng.', anchor: [-232, 11, 3] },
  { key: 'co-khi-may', group: 'khu-e', rank: 2, title: 'Phòng công nghệ khuôn mẫu', detail: 'Máy ép nhựa, bàn khuôn xanh và cẩu trục đen trước tường lục giác.', anchor: [-225, 11, 34] },
  { key: 'xuong-in', group: 'khu-e', rank: 2, title: 'Xưởng in', detail: 'Máy in offset bốn đơn vị và cụm bàn ghép màu vàng.', anchor: [-187, 8, -2] },
  { key: 'day-chuyen', group: 'khu-e', rank: 3, title: 'Dây chuyền chiết rót', detail: 'Máy chiết rót inox, băng tải lục chở chai và tủ khóa xám.', anchor: [-173, 8, -13] },
  { key: 'khi-nen', group: 'khu-e', rank: 2, title: 'Phòng khí nén', detail: 'Bàn gỗ dài giữa hai tường sơ đồ xanh nhạt, bình khí nén xanh dương.', anchor: [-173, 8, 4] },
  { key: 'vien-ngon-ngu', group: 'khu-e', rank: 1, title: 'Viện Phát triển Ngôn ngữ (E5)', detail: 'Tòa bảy tầng lam xanh đậm, văn phòng E5.101 ở tầng trệt, có thang máy.', anchor: [-177, 30, 28] },
  { key: 'sanh-e5', group: 'khu-e', rank: 3, title: 'Sảnh tòa E5', detail: 'Quầy tiếp tân của viện, thang máy ở cuối hành lang bên phải.' },
  { key: 'san-mai-che', group: 'khu-e', rank: 1, title: 'Sân mái che', detail: 'Hai sân bóng dưới mái bạt trắng.', anchor: [-118, 11, 14] },
  { key: 'bat-giac', group: 'khu-e', rank: 2, title: 'Khối lớp học E4', detail: 'Khối nhà bát giác mái xanh quanh một sân nhỏ, phía nam sân mái che.', anchor: [-141, 11, 52] },
  { key: 'cong-phu', group: 'khu-e', rank: 2, title: 'Cổng phụ Võ Văn Ngân', detail: 'Cổng nhỏ phía Khu E, ban đêm khóa.', anchor: [-203.5, 7, 79.5] },
];

/** Các cặp điểm đứng cạnh nhau. Đường đi thật nằm trong routes.json. */
export const LINKS = [
  ['cong', 'tuong-ute'], ['cong', 'hang-quan'], ['cong', 'sau-cong'], ['sau-cong', 'gift-shop'], ['sau-cong', 'cong-vien'], ['gift-shop', 'cong-vien'], ['sau-cong', 'toa-nha'],
  ['cong-vien', 'hanh-chinh'], ['toa-nha', 'sanh'], ['toa-nha', 'duong-truoc'], ['toa-nha', 'san-bong'], ['duong-truoc', 'hanh-chinh'], ['sanh', 'san-a2'], ['sanh', 'san-a4'], ['san-a4', 'beehive'], ['beehive', 'goc-se-chia'], ['goc-se-chia', 'thu-vien-so'], ['san-a2', 'thu-vien-so'], ['san-a2', 'hanh-chinh'],
  ['san-a4', 'san-bong'], ['hanh-chinh', 'synary'], ['synary', 'synary-trong'], ['synary', 'thanh-dat'], ['thanh-dat', 'thanh-dat-trong'], ['thanh-dat', 'can-tin'], ['can-tin', 'duong-sau'],
  ['san-bong', 'giao-lo'], ['giao-lo', 'bai-xe'], ['bai-xe', 'cong-lvc'], ['hanh-chinh', 'loi-vao'], ['hanh-chinh', 'duong-sau'], ['hanh-chinh', 'duong-tay'],
  ['duong-sau', 'sau-trung-tam'], ['duong-sau', 'vuon-hoa'], ['duong-tay', 'vuon-hoa'], ['duong-tay', 'mieu'], ['vuon-hoa', 'via-he'], ['vuon-hoa', 'san-nho'],
  ['sau-trung-tam', 'via-he'], ['sau-trung-tam', 'san-be-tong'], ['sau-trung-tam', 'giao-lo'], ['via-he', 'hoi-truong'], ['via-he', 'san-nho'], ['san-be-tong', 'giao-lo'],
  ['san-nho', 'tret-06'], ['san-nho', 'san-tang-2'], ['san-tang-2', 'tang-2-06'], ['tret-06', 'san-cay'], ['tret-06', 'tang-2-06'], ['tang-2-06', 'tang-3-06'], ['san-nho', 'rung-cay'],
  ['san-cay', 'thu-vien'], ['thu-vien', 'cua-khoa'], ['cua-khoa', 'cau-noi'], ['cau-noi', 'san-trong'], ['cua-khoa', 'vuon-mieu'], ['vuon-mieu', 'mieu'], ['thu-vien', 'khoa-xay-dung'], ['khoa-xay-dung', 'rung-cay'], ['vuon-mieu', 'khu-c'], ['khu-c', 'sanh-c'],
  ['rung-cay', 'giao-lo'], ['khoa-xay-dung', 'ktx'], ['ktx', 'xuong-oto'], ['giao-lo', 'viet-duc'], ['viet-duc', 'f1'], ['f1', 'sanh-f1'],
  ['f1', 'cong-lvc'], ['f1', 'xuong-oto'], ['xuong-oto', 'trong-xuong'], ['giao-lo', 'cong-lvc'],
  ['loi-vao', 'vuon'], ['vuon', 'khoa'], ['loi-vao', 'nha-the-thao'], ['loi-vao', 'xuong'], ['nha-the-thao', 'xuong'], ['loi-vao', 'san-mai-che'],
  ['loi-vao', 'cong-phu'], ['san-mai-che', 'bat-giac'], ['bat-giac', 'cong-phu'], ['xuong', 'cong-phu'],
  ['san-trong', 'lop-d'], ['cua-khoa', 'lab-hoa'], ['lab-hoa', 'san-trong'], ['san-trong', 'nghe-xay-dung'], ['nghe-xay-dung', 'khoa-xay-dung'], ['sanh-c', 'ge-ute'], ['sanh-c', 'he-thong-dien'], ['he-thong-dien', 'may-dien'], ['may-dien', 'dien-tu-2'],
  ['dien-tu-2', 'dien-tu'], ['thu-vien', 'trong-thu-vien'], ['f1', 'xuong-xang'], ['xuong-xang', 'xuong-diesel'], ['xuong-oto', 'xuong-lanh'], ['xuong-oto', 'xuong-dong-son'], ['xuong-dong-son', 'xuong-go'],
  ['xuong', 'xuong-co-khi'], ['xuong-co-khi', 'co-khi-may'], ['co-khi-may', 'cong-phu'], ['xuong-co-khi', 'xuong-in'], ['san-mai-che', 'khi-nen'], ['khi-nen', 'day-chuyen'],
  ['co-khi-may', 'vien-ngon-ngu'], ['vien-ngon-ngu', 'sanh-e5'], ['vien-ngon-ngu', 'bat-giac'], ['khoa', 'sanh-co-khi'], ['sanh-co-khi', 'automation-hub'], ['automation-hub', 'cnc-robot'], ['sanh-co-khi', 'co-dien-tu'], ['co-dien-tu', 'industry-lab'], ['sanh-co-khi', 'iot-lab'], ['sanh-co-khi', 'phong-uav'],
];

/** Gắn vị trí thật từ JSON của các khu vào danh sách điểm. */
export function resolvePlaces(datas) {
  const views = Object.assign({}, ...datas.map(data => data.views));
  return PLACES.map((place, index) => {
    const view = views[place.key];
    if (!view && !place.position) throw new Error(`Điểm ${place.key} chưa có vị trí`);
    const position = place.position ?? view.slice(0, 3);
    return { ...place, index: index + 1, position, yaw: place.position ? place.yaw ?? 0 : view[3], pitch: place.position ? place.pitch ?? 0 : view[4],
      anchor: place.anchor ?? [position[0], position[1] + 2, position[2]] };
  });
}
