"""Vẽ mọi biển hiệu có logo và chữ nhỏ vào các tấm ảnh ghép dùng trong cảnh 3D.

  python3 tools/build_signs.py            (cần Pillow; các script Blender khác không cần)

Kết quả: assets/bien-khoa.png, assets/bien-quan.png và assets/bien.json (tên biển → tấm ảnh, ô UV, tỉ lệ rộng/cao).
Logo trong assets/logo/ lấy từ trang chính thức của trường và từng khoa; nguồn ghi ở docs/campus-tour.md. Biển cửa Khu B
chép theo chữ trên biển thật trong hai video 4185 và 4187.
"""
import json
import math
import random
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent.parent
LOGO = ROOT / 'assets/logo'
FONTS = next(p for p in (Path('/System/Library/Fonts/Supplemental'), Path('C:/Windows/Fonts')) if p.exists())
FACE = {'dam': ('Arial Bold.ttf', 'arialbd.ttf'), 'thuong': ('Arial.ttf', 'arial.ttf'), 'den': ('Arial Black.ttf', 'ariblk.ttf')}
NARROW = .80  # chữ 'hep' là Arial Bold ép ngang, vì Arial Narrow trên macOS thiếu chữ tiếng Việt
WHITE, NAVY, SIGN, SKY, RED, YELLOW = (250, 251, 252), (12, 38, 104), (14, 62, 158), (0, 113, 188), (212, 24, 32), (255, 214, 60)
TRUONG = 'TRƯỜNG ĐẠI HỌC CÔNG NGHỆ KỸ THUẬT TP. HỒ CHÍ MINH'


def font(kind, size):
    mac, win = FACE[kind]
    return ImageFont.truetype(str(FONTS / (mac if (FONTS / mac).exists() else win)), max(6, round(size)))


def logo(name, size):
    image = Image.open(LOGO / f'{name}.png').convert('RGBA')
    k = size / max(image.size)
    return image.resize((max(1, round(image.width * k)), max(1, round(image.height * k))), Image.LANCZOS)


class Sign:
    """Một biển: vẽ ở độ phân giải gấp đôi rồi thu lại cho nét chữ mượt."""
    def __init__(self, width, height, ground):
        self.w, self.h = width, height
        self.image = Image.new('RGBA', (width * 2, height * 2), (*ground, 255))
        self.d = ImageDraw.Draw(self.image)

    def rect(self, x0, y0, x1, y1, fill, r=0):
        box = [v * 2 for v in (x0, y0, x1, y1)]
        self.d.rounded_rectangle(box, r * 2, fill=fill) if r else self.d.rectangle(box, fill=fill)

    def text(self, words, x, y, width, height, fill=WHITE, face='hep', anchor='mm'):
        """Chữ một dòng, cỡ lớn nhất vừa khung width × height (tính theo chữ hoa có dấu)."""
        squeeze = NARROW if face == 'hep' else 1
        face = 'dam' if face == 'hep' else face
        size = height * 1.32
        length = font(face, size * 2).getlength(words) / 2 * squeeze
        f = font(face, size * 2 * min(1, width / length))
        if squeeze == 1:
            self.d.text((x * 2, y * 2), words, font=f, fill=fill, anchor=anchor)
            return
        strip = Image.new('RGBA', (round(f.getlength(words)) + 12, round(f.size * 1.7)), (*fill, 0))
        ImageDraw.Draw(strip).text((6, strip.height / 2), words, font=f, fill=fill, anchor='lm')
        strip = strip.resize((round(strip.width * squeeze), strip.height), Image.LANCZOS)
        self.image.alpha_composite(strip, (max(0, round(x * 2 - (strip.width / 2 if anchor == 'mm' else 0))), max(0, round(y * 2 - strip.height / 2))))

    def logo(self, name, x, y, size, plate=False):
        """Logo tâm tại (x, y). `plate` là đĩa trắng lót dưới."""
        mark = logo(name, size * 2)
        if plate:
            self.d.ellipse([(x - size * .5) * 2 - 6, (y - size * .5) * 2 - 6, (x + size * .5) * 2 + 6, (y + size * .5) * 2 + 6], fill=WHITE)
        self.image.alpha_composite(mark, (round(x * 2 - mark.width / 2), round(y * 2 - mark.height / 2)))

    def poly(self, points, fill):
        self.d.polygon([(x * 2, y * 2) for x, y in points], fill=fill)

    def hexagon(self, x, y, r, fill=None, line=None, width=2, turn=0):
        pts = [((x + r * math.cos(turn + k * math.pi / 3)) * 2, (y + r * math.sin(turn + k * math.pi / 3)) * 2) for k in range(6)]
        if fill:
            self.d.polygon(pts, fill=fill)
        if line:
            self.d.line(pts + pts[:2], fill=line, width=width * 2, joint='curve')

    def done(self):
        return self.image.resize((self.w, self.h), Image.LANCZOS)


# ---------- Khoa ----------

def door(khoa, vi, en, mark, w=384, h=132):
    """Biển cửa phòng Khu B: logo trường bên trái, logo khoa bên phải, tên khoa nhỏ, tên phòng lớn, tiếng Anh ở dưới."""
    s = Sign(w, h, SIGN)
    s.rect(3, 3, w - 3, 5, (120, 160, 220)); s.rect(3, h - 5, w - 3, h - 3, (120, 160, 220))
    s.logo('truong', 26, 24, 38, True)
    if mark:
        s.logo(mark, w - 26, 24, 38, True)
    s.text('TRƯỜNG ĐẠI HỌC CÔNG NGHỆ KỸ THUẬT TP. HỒ CHÍ MINH', w / 2, 15, w - 104, 10, (225, 234, 250))
    s.text(khoa, w / 2, 31, w - 104, 11, (225, 234, 250))
    lines = vi.split('\n')
    if len(lines) == 1:
        s.text(vi, w / 2, 70, w - 22, 30)
    else:
        s.text(lines[0], w / 2, 56, w - 24, 19); s.text(lines[1], w / 2, 83, w - 24, 19)
    s.text(en, w / 2, 112, w - 30, 15, (255, 240, 170), 'dam')
    return s.done()


def banner(vi, en, mark, w=1240, h=206, ground=(20, 88, 190)):
    """Bảng khoa lớn trên lan can hoặc mái đón."""
    s = Sign(w, h, ground)
    for k in range(h):  # chuyển sắc nhẹ như bạt in
        t = k / h
        s.d.rectangle([0, k * 2, w * 2, k * 2 + 1], fill=tuple(round(c * (1.12 - .25 * t)) if c * 1.12 < 250 else c for c in ground))
    s.rect(0, 0, w, 5, (235, 240, 250)); s.rect(0, h - 5, w, h, (235, 240, 250))
    s.logo('truong', h * .56, h * .5, h * .78, True)
    if mark:
        s.logo(mark, w - h * .56, h * .5, h * .78, True)
    m, wide = w / 2 if mark else w / 2 + h * .5, w - h * (2.3 if mark else 1.4)
    s.text(TRUONG, m, h * .20, wide * .86, h * .125)
    s.text(vi, m, h * .50, wide, h * .30)
    s.text(en, m, h * .81, wide * .94, h * .13, (255, 236, 130), 'dam')
    return s.done()


def plate(vi, en, mark, w=384, h=116):
    """Biển văn phòng khoa trong tháp A1: nền trắng, logo khoa, chữ xanh."""
    s = Sign(w, h, (246, 248, 250))
    s.rect(0, 0, w, 6, SKY); s.rect(0, h - 6, w, h, SKY)
    s.logo(mark, 58, h / 2, 92)
    s.text(vi, 116 + (w - 126) / 2, 46, w - 130, 28, (0, 78, 150)); s.text(en, 116 + (w - 126) / 2, 82, w - 130, 13, (60, 72, 90), 'dam')
    return s.done()


def ban():
    """Dải bốn biển cấm dán trên cánh cửa phòng thí nghiệm."""
    s = Sign(232, 78, (248, 248, 248))
    for k, name in enumerate(('NO SMOKING', 'NO PHONE', 'NO FOOD', 'NO LITTERING')):
        x = 29 + k * 58
        if k == 0:
            s.rect(x - 14, 29, x + 9, 33, (30, 30, 30)); s.rect(x + 10, 29, x + 14, 33, (220, 120, 40))
        elif k == 1:
            s.rect(x - 7, 18, x + 7, 43, (30, 30, 30), 2); s.rect(x - 5, 21, x + 5, 38, (190, 210, 225))
        elif k == 2:
            s.rect(x - 9, 24, x - 1, 42, (30, 30, 30), 2); s.poly([(x + 1, 28), (x + 12, 28), (x + 10, 42), (x + 3, 42)], (30, 30, 30))
        else:
            s.poly([(x - 8, 24), (x + 8, 24), (x + 6, 43), (x - 6, 43)], (30, 30, 30))
        s.d.ellipse([(x - 21) * 2, 10 * 2, (x + 21) * 2, 52 * 2], outline=RED, width=9)
        s.d.line([(x - 14) * 2, 17 * 2, (x + 14) * 2, 45 * 2], fill=RED, width=9)
        s.text(name, x, 65, 54, 9, (30, 30, 30), 'dam')
    return s.done()


def danger():
    s = Sign(150, 196, (250, 250, 250))
    s.rect(4, 4, 146, 62, (20, 20, 20)); s.d.ellipse([18 * 2, 12 * 2, 132 * 2, 54 * 2], fill=RED); s.text('DANGER', 75, 33, 96, 22, WHITE, 'dam')
    for k, line in enumerate(('RESTRICTED AREA', 'KHU VỰC HẠN CHẾ', 'KHÔNG PHẬN SỰ', 'MIỄN VÀO')):
        s.text(line, 75, 84 + k * 26, 134, 15, (20, 20, 20), 'dam')
    return s.done()


def map_board():
    """Sơ đồ phòng Khu B treo trên tường gạch cạnh bậc khoa."""
    s = Sign(420, 300, (247, 247, 240))
    s.rect(0, 0, 420, 46, SKY); s.text('SƠ ĐỒ PHÒNG KHU B · TẦNG TRỆT', 210, 24, 380, 22)
    rooms = [(40, 60, 'B106'), (76, 60, 'B106A'), (112, 60, 'B107'), (168, 60, 'WC'), (204, 60, 'B108'), (240, 60, 'B109')]
    for k, (a, b, name) in enumerate((r[0], r[1], r[2]) for r in rooms):
        x = 26 + k * 62
        s.rect(x, 70, x + 58, 122, (214, 226, 238)); s.text(name, x + 29, 96, 50, 14, NAVY, 'dam')
        s.rect(x, 210, x + 58, 262, (238, 222, 205)); s.text(f'B10{k + 1}' if k < 5 else 'KHO', x + 29, 236, 50, 14, (120, 50, 30), 'dam')
    s.rect(150, 130, 212, 202, (222, 232, 214)); s.text('THANG', 181, 166, 54, 13, NAVY, 'dam')
    s.rect(26, 126, 394, 130, (150, 150, 150)); s.rect(26, 202, 394, 206, (150, 150, 150))
    s.d.ellipse([360 * 2, 158 * 2, 372 * 2, 170 * 2], fill=RED); s.text('Bạn đang ở đây', 300, 164, 100, 12, RED, 'dam')
    s.text('PCCC 114   ·   CẤP CỨU 115', 210, 282, 300, 14, RED, 'dam')
    return s.done()


def notice(title, tint, seed):
    """Tờ thông tin dán tường: đầu đề thật, phần còn lại là khối chữ không đọc được ở tầm nhìn trong game."""
    r = random.Random(seed)
    s = Sign(180, 250, (250, 250, 246))
    s.rect(0, 0, 180, 44, tint); s.text(title, 90, 23, 164, 17)
    y = 56
    while y < 236:
        if r.random() < .16 and y < 170:
            tall = r.randrange(34, 58)
            s.rect(14, y, 166, y + tall, tuple(r.randrange(120, 225) for _ in range(3))); y += tall + 8
            continue
        s.rect(14, y, 14 + r.randrange(80, 150), y + 3, (110, 116, 126)); y += 9
    return s.done()


KHOA_HOA = 'KHOA HÓA HỌC VÀ KHOA HỌC SỰ SỐNG'
KHOA_XD, KHOA_D, KHOA_CK = 'KHOA XÂY DỰNG', 'KHOA ĐIỆN - ĐIỆN TỬ', 'KHOA CƠ KHÍ'


def khoa():
    out = {
        'khoa-hoa': banner(KHOA_HOA, 'FACULTY OF CHEMISTRY AND LIFE SCIENCES', 'khoa-hoa'),
        'khoa-dien': banner(KHOA_D, 'FACULTY OF ELECTRICAL & ELECTRONICS ENGINEERING', 'khoa-dien', 1240, 224, (14, 70, 170)),
        'khoa-xay-dung': banner(KHOA_XD, 'FACULTY OF CIVIL ENGINEERING', 'khoa-xay-dung', 1000, 184, (18, 78, 172)),
        'khoa-co-khi': banner(KHOA_CK, 'FACULTY OF MECHANICAL ENGINEERING', 'khoa-co-khi', 1100, 196, (14, 74, 170)),
        'vien-ngon-ngu': banner('VIỆN PHÁT TRIỂN NGÔN NGỮ', 'TRUNG TÂM NGOẠI NGỮ HCM-UTE  ·  FOREIGN LANGUAGE CENTER', None, 1100, 196, (10, 84, 160)),
        'bien-cam': ban(), 'nguy-hiem': danger(), 'so-do-b': map_board(),
    }
    for key, vi, en in (('b109', 'PHÒNG THÍ NGHIỆM\nQUÁ TRÌNH VÀ THIẾT BỊ', 'Unit Operations Lab'), ('b108', 'KHO HÓA CHẤT', 'CHEMICAL WAREHOUSE'),
                        ('b107', 'XƯỞNG THỰC TẬP\nCÔNG NGHỆ THỰC PHẨM 3', 'Food Technology Lab 3'), ('b106a', 'PHÒNG THÍ NGHIỆM\nPHÂN TÍCH MÔI TRƯỜNG', 'Environmental Analysis Lab'),
                        ('b106', 'PHÒNG THÍ NGHIỆM XỬ LÝ CHẤT THẢI', 'Waste Treatment Pilot Lab'), ('b106b', 'PHÒNG PHÂN TÍCH\nKỸ THUẬT CAO 1', 'Advanced Technology Lab 1')):
        out[key] = door(KHOA_HOA, vi, en, 'khoa-hoa')
    for key, vi, en in (('b103', 'PHÒNG THỰC TẬP\nNGHỀ XÂY DỰNG', 'Construction Practice Workshop'), ('b101', 'PHÒNG THÍ NGHIỆM\nCƠ HỌC ĐẤT', 'Soil Mechanics Lab'),
                        ('b102', 'PHÒNG THÍ NGHIỆM\nVẬT LIỆU XÂY DỰNG', 'Construction Materials Lab'), ('b104', 'PHÒNG THỰC HÀNH\nTRẮC ĐỊA', 'Surveying Lab'), ('b105', 'PHÒNG THỰC HÀNH MEP', 'Mechanical, Electrical and Plumbing Lab')):
        out[key] = door(KHOA_XD, vi, en, 'khoa-xay-dung')
    for key, vi, en in (('bm-tdh', 'BỘ MÔN\nTỰ ĐỘNG ĐIỀU KHIỂN', 'Department of Automatic Control'), ('bm-dtcn', 'BỘ MÔN KỸ THUẬT\nĐIỆN TỬ CÔNG NGHIỆP', 'Department of Industrial Electronics'),
                        ('bm-dcn', 'BỘ MÔN\nĐIỆN CÔNG NGHIỆP', 'Department of Industrial Electricity'), ('c-tdh', 'PTN TỰ ĐỘNG HÓA\nCÔNG NGHIỆP', 'Industrial Automation Lab'),
                        ('c-dt', 'PHÒNG THỰC HÀNH\nĐIỆN TỬ', 'Electronics Practice Lab'), ('c-md', 'PHÒNG THÍ NGHIỆM MÁY ĐIỆN', 'Electrical Machines Lab'), ('c-htd', 'PHÒNG THÍ NGHIỆM\nHỆ THỐNG ĐIỆN', 'Power Systems Lab')):
        out[key] = door(KHOA_D, vi, en, 'khoa-dien')
    for key, vi, en in (('ck-hub', 'AUTOMATION HUB', 'Robot và dây chuyền sản xuất linh hoạt'), ('ck-cnc', 'XƯỞNG CNC - ROBOT', 'CNC and Robotics Workshop'), ('ck-uav', 'PHÒNG THÍ NGHIỆM UAV', 'Unmanned Aerial Vehicle Lab'),
                        ('ck-iot', 'PTN IOT VÀ\nDOANH NGHIỆP SỐ', 'IoT and Digital Enterprise Lab'), ('ck-go', 'XƯỞNG CÔNG NGHỆ GỖ', 'Wood Technology Workshop'), ('ck-smc', 'INDUSTRY FACTORY LAB', 'Khí nén và nhà máy mô hình'),
                        ('ck-khuon', 'XƯỞNG ÉP NHỰA\nVÀ KHUÔN MẪU', 'Plastic Injection and Mould Workshop'), ('ck-hoc', 'PHÒNG HỌC DOANH NGHIỆP', 'Company Sponsored Classroom')):
        out[key] = door(KHOA_CK, vi, en, 'khoa-co-khi')
    for key, vi, en, mark in (('vp-kinh-te', 'KHOA KINH TẾ', 'FACULTY OF ECONOMICS', 'khoa-kinh-te'), ('vp-cntt', 'KHOA CÔNG NGHỆ THÔNG TIN', 'FACULTY OF INFORMATION TECHNOLOGY', 'truong'),
                              ('vp-khud', 'KHOA KHOA HỌC ỨNG DỤNG', 'FACULTY OF APPLIED SCIENCES', 'truong'), ('vp-xay-dung', 'KHOA XÂY DỰNG', 'FACULTY OF CIVIL ENGINEERING', 'khoa-xay-dung'),
                              ('vp-luat', 'KHOA CHÍNH TRỊ VÀ LUẬT', 'FACULTY OF POLITICAL SCIENCE AND LAW', 'khoa-luat'), ('vp-hoa', 'KHOA HÓA HỌC VÀ KHSS', 'FACULTY OF CHEMISTRY AND LIFE SCIENCES', 'khoa-hoa'),
                              ('vp-fae', 'FAE', 'FACULTY OF ADVANCED EDUCATION', 'fae'), ('vp-ngoai-ngu', 'KHOA NGOẠI NGỮ', 'FACULTY OF FOREIGN LANGUAGES', 'truong')):
        out[key] = plate(vi, en, mark)
    out['e5101'] = plate('VĂN PHÒNG TRUNG TÂM', 'TRUNG TÂM NGOẠI NGỮ HCM-UTE · E5.101', 'truong')
    for name in ('khoa-hoa', 'khoa-dien', 'khoa-xay-dung', 'khoa-co-khi', 'khoa-kinh-te', 'khoa-luat', 'fae'):
        out[f'logo-{name}'] = logo(name, 300)
    mark = logo('truong-chu', 380)
    out['logo-truong'] = mark
    for k, (title, tint) in enumerate((('NỘI QUY PHÒNG THÍ NGHIỆM', SKY), ('QUY TRÌNH VẬN HÀNH', (20, 120, 80)), ('AN TOÀN ĐIỆN', RED), ('LỊCH THỰC HÀNH', NAVY), ('THÔNG BÁO KHOA', SKY), ('NGHIÊN CỨU KHOA HỌC', (120, 60, 20)))):
        out[f'to-{k}'] = notice(title, tint, k)
    return out


# ---------- Cửa hàng và Beehive ----------

NAVY2 = (31, 44, 88)


def white_words(size):
    """Logo trường có chữ HCM-UTE đổi sang trắng để nổi trên nền xanh than hoặc đỏ."""
    mark = logo('truong-chu', size)
    lower = mark.crop((0, round(mark.height * .81), mark.width, mark.height))
    pale = Image.new('RGBA', lower.size, (*WHITE, 0))
    pale.putalpha(lower.getchannel('A'))
    mark.paste(pale, (0, round(mark.height * .81)))
    return mark


def fascia_synary(w, h, badge):
    s = Sign(w, h, NAVY2)
    word = Image.open(LOGO / 'synary-chu.png').convert('RGBA')
    tall = h * .50
    a = word.resize((round(word.width * tall * 2 / word.height), round(tall * 2)), Image.LANCZOS)
    f = font('dam', tall * 2 * 1.36)
    wide = round(f.getlength('COFFEE') * NARROW)
    gap = tall * .55 * 2
    total = a.width + gap + wide
    x = w - total / 2 - (h * .5 if badge else 0)
    s.image.alpha_composite(a, (round(x), round(h - a.height / 2)))
    s.text('COFFEE', (x + a.width + gap + wide / 2) / 2, h * .5, 999, tall * 1.03)
    s.image.alpha_composite(logo('synary', h * 1.36), (round(h * .5), round(h * .32)))
    if badge:
        mark = white_words(h * 1.68)
        s.image.alpha_composite(mark, (round((w - h * .72) * 2 - mark.width / 2), round(h - mark.height / 2)))
    return s.done()


def thanh_dat(w=1560, h=214):
    s = Sign(w, h, (206, 24, 30))
    s.rect(0, 0, w, 6, (240, 200, 90)); s.rect(0, h - 6, w, h, (240, 200, 90))
    mark = white_words(352)
    s.image.alpha_composite(mark, (round(216 - mark.width / 2), round(h - mark.height / 2)))
    s.rect(196, 20, 198, h - 20, (240, 160, 130))
    s.text('TRƯỜNG ĐẠI HỌC CÔNG NGHỆ KỸ THUẬT TP. HỒ CHÍ MINH', 206 + (w - 420) / 2, 40, w - 620, 22, (255, 220, 110), 'dam')
    f = font('dam', 226)
    words, x, y = 'CỬA HÀNG TIỆN ÍCH THÀNH ĐẠT', 206 + (w - 420) / 2, 126
    size = 226 * min(1, (w - 440) * 2 / f.getlength(words))
    s.d.text((x * 2, y * 2), words, font=font('dam', size), fill=WHITE, stroke_width=9, stroke_fill=(20, 60, 160), anchor='mm')
    s.rect(w - 196, 24, w - 22, h - 24, WHITE); s.rect(w - 190, 30, w - 28, h - 30, (206, 24, 30))
    s.text('THÀNH ĐẠT', w - 109, 84, 146, 24, WHITE, 'dam'); s.text('HCM-UTE', w - 109, 130, 140, 22, (255, 224, 120), 'dam')
    return s.done()


def menu(k):
    """Bảng thực đơn treo sau quầy Synary."""
    lists = [('CÀ PHÊ VIỆT', ['Cà phê đen', 'Cà phê nâu', 'Bạc xỉu', 'Cà phê cốt dừa']), ('CÀ PHÊ PHA MÁY', ['Espresso', 'Americano', 'Cappuccino', 'Latte', 'Mocha']),
             ('TRÀ SỮA', ['Trà sữa đường đen', 'Hồng trà sữa', 'Trà sen macchiato', 'Trà xoài macchiato']), ('TRÀ HOA QUẢ', ['Trà cam đào', 'Trà ổi hồng', 'Trà dưa lưới', 'Trà chanh dây'])]
    title, rows = lists[k]
    s = Sign(230, 300, (36, 26, 22) if k % 2 else (246, 240, 228))
    ink = WHITE if k % 2 else (50, 34, 26)
    s.rect(14, 14, 216, 50, (232, 112, 36)); s.text(title, 115, 33, 190, 20)
    for j, row in enumerate(rows):
        y = 78 + j * 34
        s.text(row, 20, y, 190, 14, ink, 'dam', 'lm')
        s.rect(20, y + 14, 210, y + 15, (150, 130, 110))
    r = random.Random(k)
    for j in range(5):
        s.d.ellipse([(20 + j * 40) * 2, 252 * 2, (44 + j * 40) * 2, 276 * 2], fill=(200 + r.randrange(50), 90 + r.randrange(110), 30 + r.randrange(60)))
        s.rect(26 + j * 40, 268, 38 + j * 40, 290, (228, 214, 190))
    return s.done()


def hexmark():
    """Logo sáu cạnh màu cam cũ còn treo trên tường quầy (ảnh nội thất)."""
    s = Sign(300, 300, (0, 0, 0))
    s.image.paste((0, 0, 0, 0), (0, 0, *s.image.size))
    orange, brown = (236, 92, 28), (96, 40, 18)
    s.hexagon(150, 122, 96, line=brown, width=10, turn=math.pi / 6)
    for x, y in ((150, 80), (113, 142), (187, 142)):
        s.hexagon(x, y, 36, orange, turn=math.pi / 6)
    s.text('Synary', 150, 264, 220, 46, orange, 'den')
    return s.done()


def shelf(seed, kind):
    """Một tầng kệ đầy hàng nhìn thẳng: hộp, gói, chai với màu và khối chữ, không có nhãn hiệu thật."""
    r = random.Random(seed)
    s = Sign(512, 124, (34, 36, 40))
    x = 3
    while x < 500:
        tint = tuple(r.choice(((214, 40, 36), (240, 180, 40), (30, 110, 200), (40, 150, 80), (240, 240, 236), (130, 60, 150), (240, 120, 40), (20, 150, 170), (230, 90, 130))))
        light = tuple(min(255, c + 60) for c in tint)
        count = r.randrange(2, 5)
        if kind == 'chai':
            w, h = r.randrange(17, 24), r.randrange(84, 106)
            for _ in range(count):
                if x + w > 508:
                    break
                s.rect(x, 122 - h * .72, x + w, 122, tint, 5); s.rect(x + w * .3, 122 - h, x + w * .7, 122 - h * .66, tint, 2); s.rect(x + w * .28, 122 - h, x + w * .72, 122 - h * .9, light)
                s.rect(x, 122 - h * .5, x + w, 122 - h * .22, light); s.rect(x + 3, 122 - h * .40, x + w - 4, 122 - h * .34, tint); s.rect(x + 2, 122 - h * .7, x + 4, 120, tuple(min(255, c + 90) for c in tint))
                x += w + 2
        elif kind == 'goi':
            w, h = r.randrange(40, 58), r.randrange(70, 104)
            for _ in range(min(count, 3)):
                if x + w > 508:
                    break
                s.rect(x, 122 - h, x + w, 122, tint, 6); s.rect(x + 1, 122 - h, x + w - 1, 122 - h + 5, light); s.rect(x + 1, 116, x + w - 1, 121, light)
                s.d.ellipse([(x + w * .16) * 2, (122 - h * .72) * 2, (x + w * .84) * 2, (122 - h * .30) * 2], fill=light); s.rect(x + w * .24, 122 - h * .56, x + w * .76, 122 - h * .47, tint)
                x += w + 1
        else:
            w, h = r.randrange(24, 44), r.randrange(48, 100)
            for _ in range(count):
                if x + w > 508:
                    break
                s.rect(x, 122 - h, x + w, 122, tint); s.rect(x, 122 - h, x + 3, 122, light); s.rect(x + 5, 122 - h * .86, x + w - 4, 122 - h * .62, light); s.rect(x + 7, 122 - h * .5, x + w - 7, 122 - h * .45, light); s.rect(x + 7, 122 - h * .38, x + w - 12, 122 - h * .34, light)
                x += w + 1
        x += r.randrange(0, 5)
    return s.done()


def price():
    s = Sign(512, 20, (236, 238, 240))
    for k in range(12):
        x = 8 + k * 42
        s.rect(x, 2, x + 30, 18, WHITE if k % 3 else (255, 224, 90)); s.rect(x + 3, 5, x + 20, 8, (90, 90, 90)); s.rect(x + 3, 11, x + 26, 15, RED)
    return s.done()


def beehive():
    """Biển đen treo ở đầu thang xuống tầng hầm: chữ trắng, mũi tên cam chỉ xuống (ảnh 20261130_172023)."""
    s = Sign(300, 340, (16, 17, 19))
    s.hexagon(150, 74, 46, line=(255, 178, 30), width=7); s.hexagon(150, 74, 20, (255, 178, 30))
    s.text('BEEHIVE', 150, 164, 262, 46, WHITE, 'dam')
    for k in range(3):
        y = 214 + k * 36
        s.poly([(92, y), (150, y + 34), (208, y), (208, y + 14), (150, y + 48), (92, y + 14)], (255, 122 + k * 22, 22))
    return s.done()


def debut():
    s = Sign(900, 96, (10, 10, 12))
    s.text('DEBUT CENTER', 230, 49, 380, 58, (255, 176, 44), 'dam'); s.text('DEBUT CENTER', 680, 49, 380, 58, (255, 176, 44), 'dam')
    return s.done()


def panel(title, sub, ground, ink=WHITE, w=620, h=120, mark=None):
    s = Sign(w, h, ground)
    m, wide = w / 2, w - 40
    if mark:
        s.logo(mark, h * .55, h / 2, h * .8); m, wide = (h * 1.1 + w) / 2, w - h * 1.1 - 30
    s.text(title, m, h * (.42 if sub else .5), wide, h * (.36 if sub else .44), ink, 'dam')
    if sub:
        s.text(sub, m, h * .77, wide, h * .17, ink, 'dam')
    return s.done()


def books(seed):
    r = random.Random(seed)
    s = Sign(512, 124, (54, 40, 28))
    x = 2
    while x < 506:
        w, h = r.randrange(7, 19), r.randrange(78, 118)
        tint = tuple(r.choice(((150, 32, 30), (28, 66, 128), (34, 98, 66), (222, 214, 196), (230, 170, 50), (70, 70, 76), (120, 60, 110), (226, 226, 230), (40, 130, 160))))
        s.rect(x, 122 - h, x + w, 122, tint); s.rect(x, 122 - h, x + 1.5, 122, tuple(min(255, c + 40) for c in tint)); s.rect(x + 2, 122 - h * .82, x + w - 2, 122 - h * .74, tuple(min(255, c + 80) for c in tint))
        if w > 12:
            s.rect(x + w * .35, 122 - h * .62, x + w * .6, 122 - h * .22, tuple(min(255, c + 70) for c in tint))
        x += w + 1
    return s.done()


def quan():
    out = {'synary-dong': fascia_synary(1500, 150, True), 'synary-nam': fascia_synary(1200, 150, False), 'thanh-dat': thanh_dat(), 'synary-tron': logo('synary', 300), 'synary-cam': hexmark(),
           'synary-tea': panel('SYNARY TEA', None, (196, 198, 200), RED, 420, 96), 'beehive': beehive(), 'debut': debut(),
           'thu-vien-so': panel('BEEHIVE DIGITAL LIBRARY', 'PHÒNG ĐỌC BEEHIVE · THƯ VIỆN HCM-UTE', (14, 60, 140), WHITE, 760, 120, 'truong'),
           'cisat': panel('TRUNG TÂM SÁNG TẠO VÀ KHỞI NGHIỆP', 'CISAT · HCM-UTE', (250, 176, 30), (26, 26, 30), 760, 120, 'truong'),
           'goc-se-chia': panel('GÓC SẺ CHIA UTE', 'HCM-UTE', (232, 92, 60), WHITE, 480, 120), 'gift': panel('GIFT SHOP HCM-UTE', 'QUÀ LƯU NIỆM', (22, 50, 112), WHITE, 520, 120, 'truong'),
           'doan-hoi': panel('VĂN PHÒNG ĐOÀN – HỘI', 'KHOA CÔNG NGHỆ THÔNG TIN', (0, 92, 170), WHITE, 560, 120, 'truong'),
           'can-tin': panel('CĂN TIN A', 'HCM-UTE', (240, 240, 236), (190, 80, 40), 620, 110, 'truong'), 'exit': panel('EXIT', 'LỐI THOÁT', (10, 120, 60), WHITE, 200, 90),
           'thang-may': panel('THANG MÁY', 'ELEVATOR', (28, 32, 40), WHITE, 260, 80), 'dam-me': panel('SÁNG TẠO · KẾT NỐI · KHỞI NGHIỆP', None, (250, 190, 40), (40, 34, 20), 900, 90),
           'gia': price()}
    for k in range(4):
        out[f'menu-{k}'] = menu(k)
    for k, kind in enumerate(('hop', 'goi', 'chai', 'hop', 'goi', 'chai')):
        out[f'ke-{k}'] = shelf(k, kind)
    for k in range(4):
        out[f'sach-{k}'] = books(k)
    for k, (title, tint) in enumerate((('CUỘC THI Ý TƯỞNG KHỞI NGHIỆP', (240, 150, 20)), ('LỊCH SINH HOẠT CLB', (0, 113, 188)), ('KHUYẾN MÃI HÔM NAY', RED), ('TUYỂN CỘNG TÁC VIÊN', (40, 140, 90)))):
        out[f'ap-phich-{k}'] = notice(title, tint, 20 + k)
    return out


# ---------- Ghép ----------

def pack(name, signs, width):
    """Xếp kín bằng cách luôn chọn ô trống vừa khít nhất, chừa viền 4 px chống lem khi thu nhỏ."""
    order = sorted(signs.items(), key=lambda item: (-max(item[1].size), -item[1].width * item[1].height))
    height = 512
    while True:
        free, spots = [(0, 0, width, height)], {}
        for key, image in order:
            w, h = image.width + 8, image.height + 8
            fits = [(min(r[2] - w, r[3] - h), r) for r in free if r[2] >= w and r[3] >= h]
            if not fits:
                break
            x, y = min(fits)[1][:2]
            spots[key] = (x + 4, y + 4)
            left = []
            for a, b, c, d in free:
                if x >= a + c or x + w <= a or y >= b + d or y + h <= b:
                    left.append((a, b, c, d))
                    continue
                left += [q for q in ((a, b, x - a, d), (x + w, b, a + c - x - w, d), (a, b, c, y - b), (a, y + h, c, b + d - y - h)) if q[2] > 8 and q[3] > 8]
            left = list(dict.fromkeys(left))
            free = [q for q in left if not any(q != p and q[0] >= p[0] and q[1] >= p[1] and q[0] + q[2] <= p[0] + p[2] and q[1] + q[3] <= p[1] + p[3] for p in left)]
        if len(spots) == len(signs):
            break
        height += 128
    sheet = Image.new('RGBA', (width, height), (60, 66, 76, 0))
    result = {}
    for key, image in signs.items():
        left, top = spots[key]
        image = image.convert('RGBA')
        for dx, dy in ((-3, 0), (3, 0), (0, -3), (0, 3)):  # kéo màu ra viền
            sheet.paste(image, (left + dx, top + dy))
        sheet.paste(image, (left, top))
        result[key] = [name, round(left / width, 5), round(1 - (top + image.height) / height, 5), round((left + image.width) / width, 5), round(1 - top / height, 5), round(image.width / image.height, 4)]
    sheet.save(ROOT / f'assets/bien-{name}.png', optimize=True)
    print(f'bien-{name}.png {sheet.size}, {len(signs)} biển')
    return result


if __name__ == '__main__':
    index = {**pack('khoa', khoa(), 2048), **pack('quan', quan(), 2048)}
    (ROOT / 'assets/bien.json').write_text(json.dumps(index, ensure_ascii=False, separators=(',', ':')), encoding='utf8')
