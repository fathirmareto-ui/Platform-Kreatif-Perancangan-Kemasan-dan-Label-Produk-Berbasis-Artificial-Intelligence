"""Generator mockup Box KreatifAI.

Kompatibel dengan pemanggilan yang sudah ada di comfyui_service.py:
    generate_box_packaging_series(product_name, description, theme,
        product_image_path, base_box_path, output_dir, count=4)

Empat variasi artwork dibentuk secara lokal (Pillow) dan diproyeksikan
ke satu permukaan depan referensi kotak. Untuk box mode ini tidak memanggil
ComfyUI; fungsi add_product_label tetap tersedia untuk jalur lainnya.
"""

import uuid
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont, ImageOps

AW = 760
AH = 1180


def _font(size, bold=False):
    paths = (
        ["C:/Windows/Fonts/arialbd.ttf", "C:/Windows/Fonts/segoeuib.ttf",
         "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"]
        if bold else
        ["C:/Windows/Fonts/arial.ttf", "C:/Windows/Fonts/segoeui.ttf",
         "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"]
    )
    for name in paths:
        if Path(name).is_file():
            return ImageFont.truetype(name, size)
    return ImageFont.load_default()


def _fit_title(draw, title, max_width, max_height, max_size=83):
    # Nama produk maksimal dua baris, bukan paragraf yang tumpang tindih.
    title = " ".join(str(title).upper().split()) or "PRODUK"
    words = title.split()
    candidates = [title]
    if len(words) > 1:
        for i in range(1, len(words)):
            candidates.append(" ".join(words[:i]) + "\n" + " ".join(words[i:]))
    for size in range(max_size, 21, -2):
        f = _font(size, bold=True)
        for lines in candidates:
            bb = draw.multiline_textbbox((0, 0), lines, font=f, spacing=8, align="center")
            if bb[2] - bb[0] <= max_width and bb[3] - bb[1] <= max_height:
                return lines, f
    return title[:22] + ("…" if len(title) > 22 else ""), _font(22, bold=True)


def _draw_title(draw, name, y, fill, max_width=660, max_height=200):
    lines, f = _fit_title(draw, name, max_width, max_height)
    bb = draw.multiline_textbbox((0, 0), lines, font=f, spacing=8, align="center")
    tx = (AW - (bb[2] - bb[0])) / 2 - bb[0]
    ty = y - (bb[3] - bb[1]) / 2 - bb[1]
    draw.multiline_text((tx, ty), lines, font=f, fill=fill, spacing=8, align="center")


def _description(draw, text, center_y, fill, max_width=600, max_lines=2, size=29):
    words = " ".join(str(text).split()).split()
    if not words:
        return
    font = _font(size)
    lines, current = [], ""
    for word in words:
        candidate = (current + " " + word).strip()
        if draw.textbbox((0, 0), candidate, font=font)[2] <= max_width:
            current = candidate
        else:
            if current:
                lines.append(current)
            current = word
        if len(lines) >= max_lines:
            break
    if current and len(lines) < max_lines:
        lines.append(current)
    for i, line in enumerate(lines[:max_lines]):
        draw.text((AW // 2, center_y + 43 * i), line,
                  font=font, fill=fill, anchor="mm")


def _circle_photo(canvas, image, xy, diameter, rim, rim_width=22):
    cx, cy = xy
    x0, y0 = int(cx - diameter / 2), int(cy - diameter / 2)
    draw = ImageDraw.Draw(canvas)
    draw.ellipse((x0-rim_width, y0-rim_width,
                  x0+diameter+rim_width, y0+diameter+rim_width), fill=rim)
    photo = ImageOps.fit(image, (diameter, diameter), method=Image.Resampling.LANCZOS)
    mask = Image.new("L", (diameter, diameter))
    ImageDraw.Draw(mask).ellipse((0, 0, diameter-1, diameter-1), fill=255)
    canvas.paste(photo, (x0, y0), mask)


def _rounded_photo(canvas, image, box, radius, outline):
    l, t, r, b = box
    sz = (r-l, b-t)
    photo = ImageOps.fit(image, sz, method=Image.Resampling.LANCZOS)
    mask = Image.new("L", sz, 0)
    ImageDraw.Draw(mask).rounded_rectangle((0, 0, sz[0]-1, sz[1]-1), radius=radius, fill=255)
    canvas.paste(photo, (l, t), mask)
    ImageDraw.Draw(canvas).rounded_rectangle(box, radius=radius, outline=outline, width=14)


def _palette(theme):
    themes = {
        "minimalis": [("#112B39", "#F5DBA7", "#F6F1E8"),
                     ("#F6E8D2", "#CE6638", "#162C38"),
                     ("#164B45", "#EBC48C", "#F9F4E8"),
                     ("#8A3A51", "#FFD795", "#FCF5EA")],
        "modern": [("#102C46", "#FFB03A", "#FFFFFF"),
                   ("#FBEACF", "#F2693C", "#182942"),
                   ("#064D49", "#E4C46D", "#FFFFFF"),
                   ("#593C92", "#FFD34E", "#FFFFFF")],
        "premium": [("#19252C", "#D4AD55", "#FFFFFF"),
                    ("#F4E9D8", "#9B552C", "#28211B"),
                    ("#193B31", "#DBB76C", "#FFFFFF"),
                    ("#502A3B", "#E6C287", "#FFF8EE")],
        "natural": [("#244B3E", "#F2CD82", "#FFFFFF"),
                    ("#F2EAD7", "#8E9E52", "#293D32"),
                    ("#3C5B38", "#D9AE6E", "#FFFFFF"),
                    ("#8B6346", "#EAC989", "#FFF8EE")],
    }
    return themes.get(str(theme).strip().lower(), themes["modern"])


def _artwork(name, desc, theme, photo, variant, palette_offset=0):
    bg, accent, text = _palette(theme)[(variant + palette_offset) % 4]
    canvas = Image.new("RGB", (AW, AH), bg)
    d = ImageDraw.Draw(canvas)
    v = variant % 4

    if v == 0:
        # Bold editorial: warna gelap, judul besar, hero foto lingkaran.
        d.polygon([(0,0),(AW,0),(AW,130),(0,250)], fill=accent)
        d.text((AW//2, 58), "SIGNATURE COLLECTION", fill=bg,
               font=_font(27, True), anchor="mm")
        _draw_title(d, name, 295, text)
        for r in (610, 650, 700):
            d.arc((380-r//2, 720-r//2, 380+r//2, 720+r//2),
                  205, 335, fill=accent, width=7)
        _circle_photo(canvas, photo, (380, 715), 490, accent, 19)
        d.rounded_rectangle((75, 1022, 685, 1138), 26, fill=accent)
        _description(d, desc, 1057, bg, 530, size=25)
    elif v == 1:
        # Pop bright: foto asimetris dan judul di bagian bawah.
        d.ellipse((-190, -260, 420, 350), fill=accent)
        d.ellipse((575, 70, 860, 355), outline=accent, width=24)
        d.text((85, 92), "FRESH • BOLD", font=_font(30, True), fill=text)
        d.rounded_rectangle((75, 230, 680, 835), radius=92, fill="#FFFFFF")
        _circle_photo(canvas, photo, (372, 524), 500, accent, 17)
        d.rounded_rectangle((60, 865, 700, 1055), radius=40, fill=text)
        _draw_title(d, name, 960, bg, max_width=585, max_height=155)
        _description(d, desc, 1102, text, 615, max_lines=1, size=26)
    elif v == 2:
        # Natural / premium: bingkai geometris dengan layout simetris.
        d.rectangle((26, 26, AW-26, AH-26), outline=accent, width=13)
        d.line((75, 105, 685, 105), fill=accent, width=6)
        d.text((AW//2, 165), "CRAFTED FOR YOUR PRODUCT",
               fill=accent, font=_font(26, True), anchor="mm")
        _draw_title(d, name, 290, text)
        _rounded_photo(canvas, photo, (115, 455, 645, 942), 68, accent)
        d.line((115, 975, 645, 975), fill=accent, width=7)
        _description(d, desc, 1055, text, 565, max_lines=2, size=26)
        for x in (120, 655):
            d.ellipse((x-25, 1040, x+25, 1090), fill=accent)
    else:
        # Playful: color blocking + lebih banyak ruang untuk foto.
        d.polygon([(0,0),(AW,0),(AW,340),(0,210)], fill=accent)
        d.ellipse((-110, 510, 240, 865), fill=accent)
        d.ellipse((610, 550, 890, 840), outline=accent, width=20)
        _draw_title(d, name, 200, bg)
        _rounded_photo(canvas, photo, (105, 350, 655, 900), 65, "#FFFFFF")
        d.rounded_rectangle((90, 950, 670, 1125), radius=36, fill=text)
        _description(d, desc, 1008, bg, 495, max_lines=2, size=27)

    return canvas


def _perspective_coefficients(destination, source):
    """Pillow memerlukan transformasi dari koordinat output ke sumber."""
    m, v = [], []
    for (x,y), (u,w) in zip(destination, source):
        m.extend([[x,y,1,0,0,0,-u*x,-u*y],
                  [0,0,0,x,y,1,-w*x,-w*y]])
        v.extend([u,w])
    for i in range(8):
        pivot = max(range(i,8), key=lambda r: abs(m[r][i]))
        m[i],m[pivot] = m[pivot],m[i]
        v[i],v[pivot] = v[pivot],v[i]
        if abs(m[i][i]) < 1e-12:
            raise ValueError("Bentuk panel box tidak valid")
        for j in range(i+1,8):
            f = m[j][i]/m[i][i]
            for k in range(i,8):
                m[j][k] -= f*m[i][k]
            v[j] -= f*v[i]
    r = [0.0]*8
    for i in reversed(range(8)):
        r[i] = (v[i]-sum(m[i][j]*r[j] for j in range(i+1,8)))/m[i][i]
    return r


def generate_box_packaging_series(product_name, description, theme,
                                  product_image_path, base_box_path, output_dir,
                                  count=4):
    """Menghasilkan 4 mockup box tanpa mengubah kode views.py / comfyui_service.py."""
    base_box_path = Path(base_box_path)
    output_dir = Path(output_dir)
    if not base_box_path.is_file():
        raise FileNotFoundError(f"Referensi box tidak ditemukan: {base_box_path}")
    if not product_image_path or not Path(product_image_path).is_file():
        raise FileNotFoundError("Foto produk tidak ditemukan. Unggah ulang foto produk.")
    output_dir.mkdir(parents=True, exist_ok=True)

    with Image.open(product_image_path) as opened:
        photo = ImageOps.exif_transpose(opened).convert("RGB")
    with Image.open(base_box_path) as opened:
        base = opened.convert("RGBA")

    # Skala 3x untuk hasil download lebih jelas, walau sumber box 512px.
    scale = 3
    W,H = base.size
    box = base.resize((W*scale,H*scale), Image.Resampling.LANCZOS)
    # Koordinat ini sesuai dengan referensi box_tall_blank.png 512x512.
    # Bukan angka piksel 2048px yang membuat desain sebelumnya hilang.
    face_512 = [(144,138), (287,169), (287,430), (148,399)]
    face = [(x*W/512*scale, y*H/512*scale) for x,y in face_512]
    src = [(0,0), (AW-1,0), (AW-1,AH-1), (0,AH-1)]
    coeffs = _perspective_coefficients(face, src)

    paths = []
    for i in range(count):
        artwork = _artwork(product_name, description, theme, photo, i).convert("RGBA")
        warped = artwork.transform(box.size, Image.Transform.PERSPECTIVE,
                                   coeffs, resample=Image.Resampling.BICUBIC,
                                   fillcolor=(0,0,0,0))
        # Mask menghindari latar hasil transformasi menutupi foto box.
        panel_mask = Image.new("L", box.size, 0)
        ImageDraw.Draw(panel_mask).polygon(face, fill=255)
        warped.putalpha(Image.composite(warped.getchannel("A"), Image.new("L",box.size,0),panel_mask))
        final = Image.alpha_composite(box, warped)
        result_path = output_dir / f"kemasan_{uuid.uuid4().hex}.png"
        final.convert("RGB").save(result_path, "PNG")
        paths.append(str(result_path))
    return paths


def add_product_label(image_path, product_name, reference_path=None,
                      product_image_path=None):
    """Kompatibilitas untuk jalur non-box lama; tidak mengubah perilakunya."""
    image_path = Path(image_path)
    with Image.open(image_path) as opened:
        image = opened.convert("RGB")
    d = ImageDraw.Draw(image)
    width,height = image.size
    margin = int(width*0.06)
    bar_height = int(height*0.12)
    d.rounded_rectangle((margin,margin,width-margin,margin+bar_height),
                        radius=max(5,int(width*.02)), fill="white")
    name = str(product_name).upper()
    font_size = max(14,int(width*.045))
    while font_size > 10:
        f = _font(font_size, True)
        bb = d.textbbox((0,0),name,font=f)
        if bb[2]-bb[0] <= width-2*margin-20:
            break
        font_size -= 1
    d.text((width/2,margin+bar_height/2),name,font=_font(font_size,True),
           fill="#222222",anchor="mm")
    image.save(image_path,"PNG")
    return str(image_path)
