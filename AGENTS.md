# UTE Game

Game khám phá góc nhìn thứ nhất mô phỏng khuôn viên HCMUTE. Bản đồ **Toàn khuôn viên** nối mọi khu thành một cảnh liền; bốn bản đồ riêng từng khu vẫn giữ để làm và thử từng phần. Tất cả dùng ánh sáng ban đêm và đèn pin. Khu B có giọng thì thầm và tương tác ở miếu. Khu A có sự kiện âm thanh dưới mái che.

## Chạy và tìm đúng bản đồ

- Chạy `npm run dev` từ gốc repo. Máy chủ Node phục vụ tệp tĩnh trên cổng `8000` mặc định. Dùng `PORT=8010 npm run dev` để chạy phiên kiểm tra riêng khi cổng chính đang được dùng.
- Các bản đồ dùng mô-đun ES và Three.js 0.169 được lưu sẵn ở `vendor/three/`. Các trang nạp thư viện qua import map. Có thể chạy game từ bản clone bằng Node và trình duyệt hỗ trợ WebGL2 mà không cần cài package hay mở Blender.

| Đường dẫn | Mã chạy | Tài nguyên chính |
| --- | --- | --- |
| `/index.html` (Khu B) | `index.html`, `src/main.js`, `styles/main.css` | `assets/khu-b-courtyard.glb`, `mieu-tho-audio.wav` |
| `/maps/khuon-vien/index.html` (Toàn khuôn viên) | `src/campus/`, `styles/campus.css` | `maps/khuon-vien/*.glb` và `*.json` |
| `/` → `/maps/index.html` | Trang chọn bản đồ và giao diện chung trong `maps/maps.css` | Ảnh xem trước từng map |
| `/maps/trung-tam/index.html` | `maps/trung-tam/viewer.js` và `viewer.css` | `maps/trung-tam/trung-tam.glb` |
| `/maps/khu-e/index.html` | Dùng chung viewer trong `maps/trung-tam/` | `maps/khu-e/khu-e.glb` |
| `/maps/khu-a/index.html` | Viewer chung, `maps/khu-a/night.js` và `maps/khu-a/sound.js` | `maps/khu-a/khu-a.glb` |

Dùng URL có `index.html` cho các trang trong `/maps/` vì máy chủ phục vụ từng tệp theo đường dẫn. Trang gốc `/` chuyển đến menu chọn bản đồ.

## Toàn khuôn viên

- Một cảnh gồm Trung tâm, Khu A, B, C, D, E, F, xưởng, ký túc xá và khu dân cư quanh trường. Hệ trục Three.js, mét, gốc trùng gốc map Trung tâm. Mười bốn phần `nen`, `trung-tam`, `mat-tien`, `khu-a`, `khu-f`, `khu-b`, `khu-e`, `noi-that`, `ham`, `quan`, `khu-bc`, `co-khi`, `vien-ngon-ngu`, `mau` trong `maps/khuon-vien/`, mỗi phần một `.glb` (Draco, WebP) và một `.json` (vật cản, sàn, đèn, điểm nhìn, vật đặt lặp, danh sách phòng). `trung-tam`, `khu-b`, `khu-e` tách từ map riêng; `khu-b` chỉ còn vườn miếu và Thư viện, `khu-e` chỉ còn sân vườn và nhà thể thao. Các phần còn lại dựng mới theo ảnh thực tế và ảnh vệ tinh: `mat-tien` (mặt trước, hai cánh A1–A5), `khu-a`, `khu-bc` (Khu B, Khu C), `co-khi` (Khoa Cơ khí, E1), `vien-ngon-ngu` (E5), `ham` (tầng hầm Beehive), `quan` (Synary, Thành Đạt).
- `src/campus/main.js` khởi tạo; `world.js` nạp và ẩn/hiện theo khoảng cách; `night.js` trời, đèn, bóng; `ground.js` va chạm và cao độ; `walker.js` đi bộ; `paths.js` tìm đường; `tour.js` toàn cảnh, bay xuống, chỉ đường; `places.js` 89 địa điểm và các cặp điểm kề nhau; `rooms.js` danh mục 356 phòng lấy từ trường `classes` trong JSON; `touch.js` ngồi ghế và bấm đồ vật; `lifts.js` thang máy; `horror.js` sự kiện dọa. `window.__campus` mở các đối tượng này trong DevTools; `__campus.director.play('blackout')` (hoặc `steps`, `figure`) thử một sự kiện.
- Kéo để xoay, cuộn để phóng, bấm điểm để bay xuống, **Đi bộ** để khóa chuột. Bấm một tòa nhà hoặc thẻ **Phòng học** để chọn phòng theo tầng, vào thẳng phòng hoặc nhờ chỉ đường tới cửa. **M** toàn cảnh, **F** đèn pin, **E** thắp nhang, ngồi xuống hoặc đứng dậy, bấm đồ vật, gọi thang máy, **N** bản đồ nhỏ, Space nhảy, Shift chạy, Esc nhả chuột. `?view=<key>` vào thẳng một điểm; phòng có key dạng `phong-f1-603`, `phong-e503`.
- `ground.js` là luật va chạm chung của game và công cụ dựng tuyến: bước lên tối đa 0,34 m, sàn cao hơn tầm bước mà thấp hơn đầu thì chặn. Cửa và cầu thang hẹp hơn ô lưới 0,75 m đi qua nhờ đường tim trong trường `passes` của JSON: lớp `Hall` (`campus_halls.py`) tự xuất cho mọi cửa phòng và vế thang; cửa hoặc thang dựng tay thì thêm đường tim vào danh sách `passes` của `campus_kit.py` hoặc `STAIRS` của `paths.js`.
- Các mô-đun dựng của bản đồ chung: `campus_front.py` cổng, công viên trước, gift shop, hàng quán; `campus_wings.py` hai cánh A1–A5 và sân trong; `campus_garden.py` đường sau tòa Trung tâm và vườn hoa có hồ súng; `campus_zone_a.py` Hội trường và Khu A; `campus_zone_b.py` Khu B, Khu C và mái Thư viện; `campus_mechanical.py` Khoa Cơ khí; `campus_language.py` Viện Phát triển Ngôn ngữ; `campus_beehive.py` tầng hầm; `campus_store.py` Synary và Thành Đạt; `campus_towers.py` bảy tầng trên của F1; `campus_halls.py` hành lang, phòng, cửa, cầu thang dùng chung; `campus_vehicles.py` ô tô theo dáng dàn xe VinFast (`xe0`–`xe6`) và xe máy (`xm0`–`xm2`), đầu xe quay về +x, mỗi mẫu có bản gần và bản xa. Hàm `skin()` tự quay mặt lưới ra ngoài; đừng thêm mặt bằng tay mà không kiểm tra chiều, vật liệu xe ẩn mặt sau nên mặt lộn sẽ nhìn xuyên thấu.
- Tầng sảnh tòa Trung tâm thông thẳng sang hai sân trong A2–A3 và A4–A5: vách kính trong suốt có hai khoảng mở mỗi bên, chỉ còn lõi thang máy ở giữa. Kích thước nằm ở `HALL`, `CORE`, `CLEAR` trong `campus_wings.py`; đổi thì sửa cả ô khoét của `trung-tam` trong `layout.json`.
- JSON của mỗi phần còn có `classes` (mã phòng, loại, tòa, tầng, điểm đứng, hướng nhìn), `rooms` (hộp phòng), `sealed` (tòa kín: đứng trong tầng nào chỉ vẽ tầng đó). `world.js` ẩn đồ đạc theo ô 9 m, theo tầng và theo khung nhìn; khi thêm vật lớn hơn ô thì kiểm tra có bị mất khi quay đầu không.
- Phòng học và xưởng nằm trong `tools/campus_rooms.py`, đồ đạc trong `tools/campus_furniture.py`, `campus_lounge.py` (Beehive, quán), `campus_labs.py` (hóa, xây dựng) và `campus_machines.py` (cơ khí, xưởng gỗ). Mọi lớp dùng chung hàm `classroom()` để giống nhau. Trong phòng: `u` trái sang phải khi nhìn lên bảng, `v` từ bảng ra cuối phòng, `h` từ sàn. Mặt trước của đồ quay về −v; áp tường trước xoay π, tường trái −π/2, tường phải +π/2.
- `maps/khuon-vien/layout.json` ghi vị trí từng khu cũ và các ô khoét (`cut`, `carve`, `cutWalk`, `carveWalk`) để cửa phòng thông với hành lang. Ô khoét tính theo tọa độ khuôn viên; Khu B đặt ở `[10, −297]`. Bước tách giữ lại phần vật cản nằm dưới và trên ô khoét, nên muốn mở cả lối đi ở tầng trệt thì ô `carveWalk` phải bắt đầu từ cao độ dưới sàn. Vật của khu cũ đã được dựng lại thì ghi tên vào danh sách `drop`.
- Logo trường lấy từ `maps/trung-tam/hcmute-emblem.png`. `assets/hcmute-logo.png` (512 px, nền trong suốt) dùng cho biển, cổng, bảng lớp trong cảnh 3D; `assets/hcmute-logo-nho.png` (128 px) dùng cho giao diện và biểu tượng tab. Không vẽ lại logo.
- Phù hiệu từng khoa và quán nằm trong `assets/logo/`, nguồn ghi ở `docs/campus-tour.md`. `tools/build_signs.py` (cần Pillow) ghép chúng cùng chữ vào `assets/bien-khoa.png`, `assets/bien-quan.png` và `assets/bien.json`; `campus_signs.py` dán lên cảnh bằng `board()` cho mặt nhà, `room()` cho trong phòng. Biển trên cửa phòng khai trong `hall.boards`, mã phòng tự nằm ngay dưới.
- Thang máy: `lift.gate()` trong `campus_lifts.py` dựng cửa và trả về điểm dừng, `lift.shaft()` ghi danh sách tầng vào trường `lifts` của JSON. Đang có ở tòa Trung tâm (xuống được Beehive), dãy A2, dãy A4, F1, Khu C và E5. `src/campus/lifts.js` dựng buồng thang dùng chung lúc chạy.
- Ghế và đồ bấm được lấy từ vật đặt lặp trong JSON theo tên vật mẫu: thêm loại mới thì khai trong `SEATS` hoặc `THINGS` của `src/campus/touch.js`. Ghế không phải vật đặt lặp thì ghi vào trường `seats`.
- Sàn thấp hơn mặt đất (Beehive) phải khai vùng hố trong trường `pits` để `ground.js` không kéo người chơi lên mặt đất.
- Cây không được dính vào nhà. Sau **mỗi lần** dựng lại một phần, chạy `campus_trees.py`: bước này dò lưới nhà theo ô 0,5 m rồi dời, thu nhỏ hoặc bỏ cây; `-- --check` phải báo `0 dính nhà`.
- Tên vật mẫu trong nhà và ngoài trời không được trùng (ví dụ ghế học là `ghe-hs`, ghế đá là `ghe`); bước dựng `mau` tự báo lỗi nếu trùng.

```bash
B=/Applications/Blender.app/Contents/MacOS/Blender
$B -b --python-exit-code 1 -P tools/campus_parts.py -- khu-b          # hoặc trung-tam, khu-e: sau khi xuất lại GLB của khu cũ
$B -b --python-exit-code 1 -P tools/build_campus.py -- noi-that mau   # hoặc nen, khu-f, khu-a, mat-tien, ham, quan, khu-bc, co-khi, vien-ngon-ngu
$B -b --python-exit-code 1 -P tools/campus_trees.py                   # tách cây khỏi nhà; thêm -- --check để chỉ kiểm tra
node tools/build_campus_routes.mjs                                    # phải báo 0 lỗi: đi thử từng bước 4 cm tới mọi điểm và cả 356 phòng
node tools/capture_campus.mjs 8000                                    # ảnh bản đồ nhỏ và ảnh bìa, cần máy chủ đang chạy và Chrome
$B -b --python-exit-code 1 -P tools/build_campus.py -- ghep           # khuon-vien.blend để mở xem toàn trường
```

`khuon-vien.blend` là kết quả ghép để xem, chỉnh trong đó không đi ngược về game. Muốn đổi cảnh thì sửa builder hoặc `.blend` của từng khu rồi chạy các lệnh trên. Mỗi tệp phải dưới 100 MB để đẩy lên GitHub.

## Toàn cảnh 3D và các điểm tham quan của từng khu

- Cả ba bản đồ mở ở góc nhìn trên cao. `src/tour/campusTour.js` quản lý camera toàn cảnh riêng, mốc bấm, đường chỉ dẫn và chuyển bản đồ; `src/tour/campusTourData.js` giữ dữ liệu mốc và tuyến theo hệ tọa độ Three.js. Giao diện dùng chung trong `styles/tour.css`.
- Kéo để xoay, cuộn hoặc bấm +/− để thu phóng. Bấm mốc hoặc danh sách để xuống xem, kéo để nhìn quanh rồi bấm **Đi bộ** để khóa chuột. **M** mở/đóng toàn cảnh và giữ vị trí người chơi; **Esc** thoát toàn cảnh hoặc nhả chuột khi đi bộ.
- URL `?view=<key>` hợp lệ vào thẳng điểm tương ứng; giá trị không hợp lệ mở toàn cảnh. Liên kết chuyển khu nằm ở mốc `sang-e` của Trung tâm và `tu-trung-tam` của Khu E. Đến gần mốc sẽ thấy nút chuyển khu; phím **G** cũng kích hoạt liên kết. Mỗi trang chỉ tải GLB của map hiện tại.
- Toàn cảnh chỉ render khi góc nhìn/giao diện cần cập nhật. Toàn cảnh cả ba map giữ tông trời đêm, tăng nhẹ ánh trăng và bỏ sương mù để đọc bố trí. Khu B tắt âm lượng khi xem trên cao; xuống đất khôi phục sương mù, đèn gần người chơi và trạng thái đèn pin. Không dùng camera người chơi để bay lên: sẽ ảnh hưởng cao độ, va chạm và giới hạn vòng lặp Khu B.
- Khi thêm mốc, đối chiếu `viewKey` trong GLB hoặc đặt vị trí rõ ràng; kiểm tra vị trí và từng đoạn tuyến với collider. Mốc mái nhà chỉ là `anchor` cho nút; `position` phải là vị trí đứng hợp lệ ở mặt đất. Ghi nhận nguồn tham chiếu và giới hạn trong `docs/campus-tour.md`.

## Khu B

- `src/config.js` giữ điểm vào, giới hạn chơi, vị trí miếu, tốc độ, thông số đèn pin và ngân sách render. `src/main.js` khởi tạo game, gắn bàn phím và cập nhật mỗi khung hình.
- `src/world/worldLoader.js` đọc GLB, va chạm, cao độ, mốc đèn và hướng mặt thờ. `walkCollider` chỉ mô tả mặt bằng, nên loader đo đỉnh vật cản từ hình học lần đầu người chơi chạm vào. Tường lửng, lan can, ghế và bồn cây thấp hơn đỉnh nhảy (khoảng 1 m, chỉnh bằng `jumpSpeed` và `gravity`) có thể nhảy qua hoặc đứng lên. Vật thể kéo cao quá 2,2 m so với sàn luôn chặn. `src/player/player.js` xử lý di chuyển, khóa chuột, bậc thềm và vòng lặp khi đi quá giới hạn.
- `src/world/shrine.js` điều khiển lửa, khói, lời thì thầm và bóng lướt qua. `src/audio/audio.js` và `src/ui/hud.js` xử lý âm thanh và giao diện nhắc tương tác.
- Bấm nút vào game, dùng WASD và chuột để đi, Shift để chạy, Space để nhảy, F để bật hoặc tắt đèn, E để thắp nhang khi có lời nhắc. Alt hoặc Esc nhả chuột.

### Mốc bố trí cần đối chiếu

- Từ điểm vào, bảng **Khoa Hóa học và Khoa học Sự sống** ở bên trái. Rẽ phải theo lối gạch rồi đi dưới cầu nối để vào sân trong có bồn cong, ghế đá và chữ **B**. Cầu thang ngoài nằm bên phải cầu nối. Giữ đường đi bên phải thông thoáng quanh cây, ghế và chân cầu thang.
- Khối B có mặt bằng chữ H, khối C chạy song song. Vườn miếu nằm giữa khối C và D, phía trái thư viện trên sơ đồ. Bãi xe máy nằm cạnh lối gạch phía vườn.
- Miếu lấy từ `hcmute-khu-b.glb`, nhận diện bằng tiền tố node `tripo_node_9f7`. Tâm miếu trong Three.js là `(-34.4, 0.03, 34.65)`. Mặt thờ quay về khe mở của hàng rào, tức hướng Z âm trong game. Đèn và khói nhang theo hướng node, nên khi xoay hoặc dời miếu hãy kiểm tra cả góc nhìn và tương tác E.
- Tư liệu tham chiếu nếu có ở máy là `src về trường/IMG_4185.MOV` và `src về trường/IMG_4187.MOV`. Đầu video 4185 có bảng khoa và bậc lên hành lang. Khoảng 1:30–2:00 của video 4187 nối bậc khoa, cầu nối và đường vào sân. Khoảng cách trong mô hình được ước lượng từ ảnh, video và sơ đồ.

## Tòa nhà Trung tâm

- `maps/trung-tam/viewer.js` quản lý di chuyển, chiếu sáng và kiểm tra va chạm cho Trung tâm, Khu E và Khu A. Từng trang chọn GLB và điểm vào qua `data-model` và `data-start-view`. Các điểm vào được lấy từ mốc trong GLB. Chọn điểm đứng, bấm **Đi bộ**, rồi dùng WASD hoặc phím mũi tên, Shift, F và Esc.
- Bảng đỉnh tháp ghi hai dòng theo ảnh mới: **TRƯỜNG ĐẠI HỌC CÔNG NGHỆ KỸ THUẬT** / **THÀNH PHỐ HỒ CHÍ MINH**. Builder tạo chữ đỏ nổi phát sáng, phù hiệu bên trái, khung thép và hai đèn hắt. Material `nightLandmark` giữ chữ rõ trong sương; `landmarkLight`, `landmarkTarget` (tọa độ Blender) và `landmarkRange` cấp dữ liệu cho đèn rọi không đổ bóng. Khi sửa phải xuất lại cả `.blend` và `.glb`.
- Cổng A nằm ở ranh phía trước, lệch trái trục vườn, mặt cổng cùng hướng với mặt chính Trung tâm. Tâm cổng trong Blender là `(-40, -39, 0)`; lối ô tô đi theo X = `-43.8`. Từ cổng đi vào nhánh cong bên trái vườn, tới góc tòa rồi rẽ vào sân trước; đường ngang còn nối tới trục đi bộ giữa vườn và sân bóng. Đối chiếu tour chính thức `https://360.hcmute.edu.vn/`, không đặt cổng trở lại bên hông tòa. Mốc `sau-cong` ở Three.js `(-43.8, 1.69, 27.5)`. Kích thước vẫn ước lượng từ ảnh.
- Trung tâm dùng `CONFIG.environmentProfiles['trung-tam']`: sương `0.0065`, ánh nền `1.05`, ánh trăng `1.4` chiếu từ phía trước. Giữ trời tối nhưng phải nhìn rõ kính, lam và các tầng từ sân/cổng; không áp sương dày `0.027` của sân B cho khoảng nhìn xa 60–120 m. Khu B/E giữ cấu hình mặc định.
- Khi nhìn chính diện tòa nhà, sân bóng nằm bên phải, qua đường dọc. Có thể đi qua khe lưới ở cạnh giáp tòa nhà hoặc chọn **Sân bóng** để vào thẳng sân. Đường bên trái uốn quanh vườn và gặp đường ngang phía trước.
- Trời đêm dùng chung `src/world/environment.js`, màu trời/sương trong `src/config.js`. `src/world/localLights.js` dùng tối đa 6 đèn cục bộ (Trung tâm dành 2 đèn cho bảng tên và 4 đèn gần camera), lấy mốc từ GLB và các chụp đèn đã có trong builder. Cả bốn map dùng chung `src/player/flashlight.js`; Nhấn F để bật hoặc tắt đèn pin. Ở Trung tâm và Khu E, đèn pin tạo bóng 512 px. Cảnh Trung tâm/E chỉ vẽ lại khi di chuyển, đổi góc, chọn điểm, resize hoặc khi đèn pin đang bật để cập nhật chập chờn. Khi sửa render của một map, kiểm tra entry point của map đó trước.

## Khu E

- Đường nội bộ chạy dọc mép trước vườn. Lối gạch nhiều màu đưa từ đường qua vườn tới Khoa Cơ khí Chế tạo máy. Khoa có hai cánh xanh xám ốp gạch cam, lam trắng ở sảnh lõm và mái đón xanh. Có thể đi lên tam cấp và vào sảnh giữa.
- Nhà thể thao mái vòm xanh mint đứng bên trái khoa, lối vào mở ra sân xưởng. Bên trong có sân tennis và sân bóng chuyền, lưới chia ở giữa và lối đi vòng ở đầu sân.

## Khu A

- Mở `khu-a-demo.blend`. Trong **Scripting**, mở `tools/build_zone_a.py` (hoặc **Text → Reload** nếu đã mở) rồi **Run Script** để dựng lại phần tự động. Hướng trái/phải lấy theo người đứng ở vỉa hè phía Tòa nhà Trung tâm nhìn vào. Tên và vị trí mười khu có trong [sơ đồ quy ước](personal/khu-a/so-do-quy-uoc-demo-v1.png).
- Trong Outliner, đặt vật thể mới vào **Khu A · Chi tiết chỉnh tay** → Collection của mã khu. Để thay một vật sinh tự động, nhân bản vật đó sang Collection chỉnh tay, đặt thuộc tính chuỗi `ka_replaces` trên bản sao bằng giá trị `ka_id` của bản gốc, rồi chạy lại script. Vật thể có `ka_walk` bằng `wall` tạo vật cản theo mặt bằng, còn `floor` tạo mặt đứng ở cao độ đỉnh. Với mái che hoặc tán cây cần đi qua bên dưới, chỉ gắn va chạm cho cột hoặc thân.
- Builder Khu A lấy mẫu cây, ghế đá và texture bề mặt đã đóng gói từ `khu-b-mo-rong.blend`. Bản xuất GLB nhúng các texture dùng trong game.
- Lưu file Blender rồi xuất từ thư mục gốc bằng `blender -b khu-a-demo.blend --python-exit-code 1 -P tools/export_zone_a.py`. Nếu chỉnh tay trong Blender, bước xuất đọc trực tiếp cảnh vừa lưu. Bản xuất dùng màu nền của các vật liệu thủ tục trong demo.
- Mở **Chọn bản đồ → Khu A → Vỉa hè → Đi bộ**. Men theo hông phải nhà mái sáng, tới sân nhỏ rồi rẽ vào lối mái che hướng về khối nối. Đi dưới khối nối tới lối lát cạnh bồn cây dài. Các nút **Sân nhỏ** và **Sân cây** cho phép thử riêng từng đoạn.
- Trang Khu A chọn tông ban đêm bằng `data-lighting="night"`. Các đèn hành lang lấy vị trí từ mốc `zoneLampPower` trong GLB. Mốc `zoneLampShadow` bật bóng tĩnh ở ba đèn. Bấm F khi đi bộ để bật hoặc tắt đèn pin.
- Âm côn trùng đặt ở sân nhỏ. Lần đầu đi từ sân vào một trong hai lối mái che, âm nền giảm và một bước chân phát từ tầng trên. Esc mở menu và ngắt âm. Tải lại trang để thử sự kiện thêm lần nữa.
- Ảnh thực tế `20261126_155209.jpg` chụp từ tầng 3 tại chỗ dãy lớp bên phải (KA-09) gặp khối nối trước (KA-06). Dùng ảnh để đối chiếu lan can, mép sàn và mặt hành lang nhìn thấy từ điểm nối này. [Ảnh trên Drive](https://drive.google.com/open?id=1x6XpV00jAdm6tXp4yG145R3uZvXfWlo6)
- Hai ảnh đối chiếu nằm trong `maps/khu-a/preview-tren-cao.jpg` và `maps/khu-a/preview-mat-dat.jpg`. Đặt tên ảnh tư liệu mới theo mã và hướng nhìn, ví dụ `KA-05_tu-moc-tron_nhin-ve-day-lop.jpg`.

## Chỉnh cảnh và xuất từ Blender

| Bản đồ | Script nguồn | Kết quả |
| --- | --- | --- |
| Khu B | `tools/build_courtyard.py` | `khu-b-mo-rong.blend`, `assets/khu-b-courtyard.glb` |
| Trung tâm | `tools/build_central_campus.py`, `tools/campus_pitch.py` | `toa-nha-trung-tam.blend`, `maps/trung-tam/trung-tam.glb` |
| Khu E | `tools/build_zone_e.py` | `khu-e.blend`, `maps/khu-e/khu-e.glb` |
| Khu A | `tools/build_zone_a.py`, `tools/export_zone_a.py` | `khu-a-demo.blend`, `maps/khu-a/khu-a.glb` |
| Toàn khuôn viên | `tools/campus_parts.py`, `tools/build_campus.py`, `tools/campus_kit.py`, `tools/campus_halls.py`, các `tools/campus_*.py` khác | `maps/khuon-vien/*.glb`, `*.json`, `khuon-vien.blend` |

Trung tâm và Khu E dùng chung các helper hình học và vật liệu trong `tools/campus_mesh.py`.

Dùng Blender nền để dựng lại cảnh khi thay đổi hình học. Các script dùng `bpy` và `numpy` trong Blender. Dự án đã được dựng bằng Blender 5.3. Trên macOS, nếu lệnh `blender` chưa có trên PATH, dùng `/Applications/Blender.app/Contents/MacOS/Blender`. Trên Windows, dùng `"C:\Program Files\Blender Foundation\Blender 5.3\blender.exe"`. Hai builder đọc font Arial và Times từ `/System/Library/Fonts/Supplemental` trên macOS hoặc `C:\Windows\Fonts` trên Windows. Builder Trung tâm dùng ảnh phù hiệu trong `maps/trung-tam/`.

```bash
blender --background --python-exit-code 1 --python tools/build_courtyard.py
blender --background --python-exit-code 1 --python tools/build_central_campus.py
blender --background --python-exit-code 1 --python tools/build_zone_e.py
```

Để đối chiếu Khu B với ảnh, thêm `-- --preview /tmp/ute-khu-b cua-khoa re-phai san-trong mat-bang` vào lệnh đầu. Tham số đầu là tiền tố đường dẫn ảnh. Với Trung tâm và Khu E, thêm `-- --preview` để render các ảnh `preview-*.jpg` vào thư mục map. Có thể truyền các tên góc sau `--preview` để chỉ dựng các ảnh cần dùng.

- Các cảnh dùng mét. Blender có trục Z hướng lên, xuất GLB sang Three.js theo `(x, y, z) -> (x, z, -y)`. Dùng đúng hệ trục khi phối hợp điểm đặt trong builder và `src/config.js`.
- Giữ tùy chọn xuất glTF extras. `walkCollider` đánh dấu thể tích chặn, `floorStart`, `floorEnd` và `floorAxis` mô tả cao độ sàn hoặc dốc. Đường dốc theo `depth` đọc từ Z lớn về Z nhỏ trong Three.js. `courtyardLight` và `centralLight` là mốc đèn của từng map; `centralRange` tùy chọn đặt tầm đèn đường (mặc định 12 m). Trung tâm có thêm `viewKey`, `viewYaw`, `viewPitch`. Các helper trong builder đã tạo metadata theo dạng loader cần.
- Khi thay hình học, cập nhật builder và xuất lại cả cặp `.blend` và `.glb` tương ứng. Mở trang game để kiểm tra bản GLB vì camera và đèn render trong Blender có thiết lập riêng. Ánh sáng đêm hiện được áp dụng lúc chạy Three.js; ảnh Blender cũ có thể vẫn là ban ngày. Trang chọn map dùng `preview-night.jpg` chụp từ game cho Trung tâm/E.

## Kiểm tra thay đổi và hiệu năng

- Repo hiện chưa có bộ test tự động. Chạy `node --check <tệp-js>` cho các tệp JS đã sửa và `git diff --check`. Mở trang chọn bản đồ và các entry point liên quan khi thay đường dẫn hoặc tài nguyên dùng chung.
- Với Toàn khuôn viên, chạy `node tools/build_campus_routes.mjs --check`, rồi mở game thử: bay xuống vài điểm, đi qua cửa vào lớp và xưởng, lên tầng 2–3 Khu A, vào vài phòng ở F1, Khoa Cơ khí và E5 từ danh sách phòng, đi thang máy ở cả sáu chỗ, ngồi ghế và bấm máy tính, xuống Beehive, chỉ đường, M, F, N, E ở miếu, `?view=` đúng và sai, màn hình hẹp, đổi mức đồ họa.
- Với toàn cảnh từng khu, thử cả mốc trên mô hình và danh sách, xoay/zoom/đặt lại, ẩn đường đi, M từ trạng thái đang đi bộ rồi trở lại vị trí cũ. Kiểm tra liên kết Trung tâm ↔ Khu E, `?view=`, màn hình hẹp và tương tác E/F của Khu B sau khi quay về mặt đất. `window.__campus` cung cấp camera, tour, collider và renderer của hai map Trung tâm/Khu E; Khu B dùng `window.__demo.tour`.
- Với Khu B, thử vào game, di chuyển từ bảng khoa tới sân trong, qua lối gạch tới miếu và bấm E ở mặt thờ. Kiểm tra va chạm khi lên bậc hoặc áp sát bồn cây. Bật F, thử đứng yên, quay nhìn và đi bộ.
- Với Trung tâm, thử đi qua cổng, bậc sảnh và cửa, theo đường dọc qua khe lưới vào sân bóng. Với Khu E, thử đi dọc lối gạch từ đường vào sảnh khoa và từ sân xưởng vào nhà thể thao. Thử đổi điểm đứng và Esc để mở lại menu ở cả hai map.
- Ngân sách đèn cục bộ là 6: Trung tâm gồm 4 đèn gần người chơi và 2 đèn hắt bảng tên; Khu E có 6 đèn gần người chơi; Khu B có 6 đèn sân và thêm đèn miếu riêng. Bóng đèn pin chỉ được tạo khi bật đèn và cập nhật theo vị trí hoặc góc nhìn. Độ phân giải render có giới hạn riêng cho màn hình mật độ cao. Khi chỉnh chất lượng, đo trong cùng trình duyệt, cùng kích thước cửa sổ, cùng vị trí và thử cả lúc bật lẫn tắt đèn. `window.__demo` cho phép xem camera, trạng thái game và `renderer.info.render` trong DevTools.
- Trước khi commit, xem danh sách tệp đã stage. Các video tham chiếu lớn phục vụ dựng cảnh cục bộ. Bản chơi chỉ cần tài nguyên được trang và loader nạp. Viết commit tiếng Việt nêu rõ thay đổi.
