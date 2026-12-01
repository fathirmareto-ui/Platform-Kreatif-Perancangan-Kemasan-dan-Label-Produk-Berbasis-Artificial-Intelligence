"""KreatifAI | eksperimen empat bentuk kotak berbeda.

Mode ini memakai foto referensi empat bentuk kotak dan mencetak artwork
pada bidang kemasan. Bentuk kotak tidak dibuat oleh AI; latar artwork dapat
berasal dari ComfyUI jika disediakan oleh comfyui_service.py.

Kompatibel sebagai pengganti generate_box_packaging_series pada
comfyui_service.py, tanpa mengganti label_service.py lama.
"""

from pathlib import Path
from uuid import uuid4

from PIL import Image, ImageDraw, ImageFont, ImageOps, ImageFilter, ImageEnhance

SIZE = 1200


def _font(size, bold=False):
    candidates = (
        ["C:/Windows/Fonts/arialbd.ttf", "C:/Windows/Fonts/segoeuib.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"]
        if bold else
        ["C:/Windows/Fonts/arial.ttf", "C:/Windows/Fonts/segoeui.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"]
    )
    for candidate in candidates:
        if Path(candidate).is_file():
            return ImageFont.truetype(candidate, size)
    return ImageFont.load_default()


def _color_scheme(theme, variant):
    schemes = {
        "modern": [
            ("#102F4B", "#F8B53F", "#FFFFFF"),
            ("#FFF0DD", "#E55E35", "#20293D"),
            ("#163B32", "#E2BA69", "#FFFFFF"),
            ("#4A327A", "#FFD04E", "#FFFFFF"),
        ],
        "minimalis": [
            ("#193C49", "#D8E7E7", "#FFFFFF"),
            ("#F9EEDD", "#9C5940", "#26313A"),
            ("#315A43", "#E6D6AB", "#FFFFFF"),
            ("#B85A56", "#F9DED8", "#FFFFFF"),
        ],
        "premium": [
            ("#171F2C", "#D7B25C", "#FFFFFF"),
            ("#FCF2E4", "#9F5F34", "#30261C"),
            ("#19382E", "#D6BC77", "#FFFFFF"),
            ("#533143", "#DFC18B", "#FFFFFF"),
        ],
        "natural": [
            ("#214B3D", "#EBC47A", "#FFFFFF"),
            ("#F2E9D5", "#9B824A", "#293D32"),
            ("#506D38", "#D6C284", "#FFFFFF"),
            ("#866143", "#E8CE94", "#FFFFFF"),
        ],
    }
    return schemes.get(str(theme).lower().strip(), schemes["modern"])[variant % 4]


def _fit_title(draw, title, max_w, max_h, max_size=110):
    title = " ".join(str(title).upper().split()) or "PRODUK"
    pieces = title.split()
    options = [title]
    for i in range(1, len(pieces)):
        options.append(" ".join(pieces[:i]) + "\n" + " ".join(pieces[i:]))
    for size in range(max_size, 20, -2):
        font = _font(size, True)
        for option in options:
            bbox = draw.multiline_textbbox((0, 0), option, font=font, align="center", spacing=8)
            if bbox[2] - bbox[0] < max_w and bbox[3] - bbox[1] < max_h:
                return option, font
    return title[:22], _font(24, True)


def _title(draw, product_name, rect, ink):
    l, t, r, b = rect
    text, font = _fit_title(draw, product_name, r - l - 28, b - t - 18, min(112, max(30, int((b - t) * .55))))
    bb = draw.multiline_textbbox((0, 0), text, font=font, spacing=8, align="center")
    tw, th = bb[2] - bb[0], bb[3] - bb[1]
    draw.multiline_text(((l + r - tw) / 2 - bb[0], (t + b - th) / 2 - bb[1]),
                        text, font=font, fill=ink, spacing=8, align="center")


def _small_desc(draw, desc, rect, color):
    l,t,r,b = rect
    d = " ".join(str(desc).split())
    if not d:
        d = "PILIHAN LEZAT UNTUK HARI INI"
    max_w = r-l
    f = _font(max(20, min(34, int((b-t)/2.6))))
    text = ""
    for word in d.split():
        test = (text + " " + word).strip()
        if draw.textbbox((0,0), test, font=f)[2] > max_w:
            break
        text = test
    if not text:
        text = d[:20]
    draw.text(((l+r)/2, (t+b)/2), text, font=f, fill=color, anchor="mm")


def _put_photo(canvas, photo, rect, roundness, rim):
    """Foto produk menjadi hero image, dengan bingkai dan bayangan halus."""
    l, t, r, b = (int(v) for v in rect)
    pw, ph = r - l, b - t
    target = ImageOps.fit(photo, (pw, ph), method=Image.Resampling.LANCZOS)
    mask = Image.new("L", (pw, ph), 0)
    md = ImageDraw.Draw(mask)
    md.rounded_rectangle((0, 0, pw - 1, ph - 1), radius=max(5, roundness), fill=255)

    shadow = Image.new("RGBA", canvas.size, (0, 0, 0, 0))
    sd = ImageDraw.Draw(shadow)
    sd.rounded_rectangle((l + 8, t + 12, r + 7, b + 11),
                         radius=max(5, roundness), fill=(0, 0, 0, 82))
    canvas.paste(shadow.filter(ImageFilter.GaussianBlur(17)), (0, 0),
                 shadow.filter(ImageFilter.GaussianBlur(17)).getchannel("A"))
    canvas.paste(target, (l, t), mask)
    ImageDraw.Draw(canvas).rounded_rectangle(
        (l, t, r-1, b-1), radius=max(5, roundness),
        outline=rim, width=max(8, int(min(pw, ph) * .019))
    )


def _ai_artwork(product_name, description, theme, photo, index, ratio, background):
    """Latar AI tetap terlihat, foto produk dan tipografi dibuat dominan."""
    w = 1000
    h = min(2400, max(580, int(w / ratio)))
    bg, accent, ink = _color_scheme(theme, index)
    art = ImageOps.fit(background.convert("RGB"), (w, h), method=Image.Resampling.LANCZOS)
    art = ImageEnhance.Color(art).enhance(.76)
    art = Image.blend(art, Image.new("RGB", (w, h), bg), .37)
    d = ImageDraw.Draw(art)

    def panel(rect, fill, radius=30):
        d.rounded_rectangle(tuple(map(int, rect)), radius=radius, fill=fill)

    # Bukan panel besar menyerupai formulir: biarkan ilustrasi AI tampil di tepi.
    if ratio > 1.25:  # Box horizontal: foto dominan di kiri
        panel((35, 48, w-35, h-42), bg, 35)
        panel((55, 68, int(w*.54), h-65), accent, 33)
        _put_photo(art, photo, (75, 86, int(w*.52), h-84), 30, bg)
        _title(d, product_name, (int(w*.57), int(h*.16), w-55, int(h*.60)), ink)
        d.line((int(w*.59), int(h*.65), w-75, int(h*.65)), fill=accent, width=12)
        _small_desc(d, description, (int(w*.58), int(h*.70), w-60, int(h*.88)), ink)
    elif ratio > .90:  # Box kubus: foto lebih besar
        panel((38, 42, w-38, h-36), bg, 35)
        panel((65, 67, w-65, int(h*.24)), accent, 25)
        _title(d, product_name, (82, 70, w-82, int(h*.235)), bg)
        _put_photo(art, photo, (112, int(h*.28), w-112, int(h*.82)), 38, accent)
        _small_desc(d, description, (85, int(h*.85), w-85, int(h*.94)), ink)
    elif index % 4 == 3:  # Box atap lipat
        panel((42, int(h*.065), w-42, int(h*.90)), bg, 32)
        d.polygon([(42,int(h*.09)),(w-42,int(h*.09)),(w-42,int(h*.25)),(42,int(h*.30))], fill=accent)
        _title(d, product_name, (75, int(h*.31), w-75, int(h*.46)), ink)
        _put_photo(art, photo, (95, int(h*.48), w-95, int(h*.82)), 40, accent)
        _small_desc(d, description, (85, int(h*.84), w-85, int(h*.905)), ink)
    else:  # Box tinggi dari foto referensi
        panel((48, int(h*.065), w-48, int(h*.915)), bg, 36)
        d.rectangle((48, int(h*.065), w-48, int(h*.105)), fill=accent)
        _title(d, product_name, (72, int(h*.12), w-72, int(h*.30)), ink)
        _put_photo(art, photo, (100, int(h*.34), w-100, int(h*.79)), 43, accent)
        _small_desc(d, description, (105, int(h*.83), w-105, int(h*.90)), ink)
    return art


def _artwork(product_name, description, theme, photo, index, ratio, ai_background=None, palette_offset=0):
    if ai_background is not None:
        return _ai_artwork(product_name, description, theme, photo, index, ratio, ai_background)

    # ratio = lebar : tinggi bidang depan; berbagai bentuk kotak punya rasio berbeda.
    w=1000
    h=int(w/ratio)
    bg,accent,ink=_color_scheme(theme,index + palette_offset)
    img=Image.new("RGB", (w,h), bg)
    d=ImageDraw.Draw(img)
    v=index%4
    if ratio > 1.25:  # wide landscape
        d.polygon([(0,0),(w,0),(int(w*.84),h),(0,h)],fill=bg)
        d.rectangle((0,0,w, int(h*.10)),fill=accent)
        d.rounded_rectangle((35,int(h*.18),int(w*.49),int(h*.92)),radius=25, fill=accent)
        _title(d,product_name,(int(w*.52), int(h*.19), w-30,int(h*.57)),ink)
        _small_desc(d,description,(int(w*.52),int(h*.66),w-30,int(h*.84)),ink)
        _put_photo(img,photo,(65,int(h*.23),int(w*.46),int(h*.86)),40,bg)
        d.ellipse((int(w*.91),int(h*.82),int(w*.97),int(h*.93)),fill=accent)
    elif ratio > .9:  # square box
        d.rectangle((0,0,w,int(h*.18)),fill=accent)
        _title(d,product_name,(40,int(h*.03),w-40,int(h*.17)),bg)
        _put_photo(img,photo,(int(w*.13),int(h*.25),int(w*.87),int(h*.82)),45,accent)
        _small_desc(d,description,(75,int(h*.86),w-75,int(h*.96)),ink)
    elif v == 3:  # gable / fun pack
        d.polygon([(0,0),(w,0),(w,int(h*.12)),(0,int(h*.30))],fill=accent)
        _title(d,product_name,(52,int(h*.30),w-52,int(h*.44)),ink)
        _put_photo(img,photo,(int(w*.12),int(h*.47),int(w*.88),int(h*.84)),52,accent)
        d.rectangle((0,int(h*.92),w,h),fill=accent)
        _small_desc(d,description,(60,int(h*.86),w-60,int(h*.92)),ink)
    else:  # tall box
        d.rectangle((0,0,w,int(h*.12)),fill=accent)
        d.text((w/2,int(h*.063)),"FRESHLY DESIGNED",font=_font(26,True),fill=bg,anchor="mm")
        _title(d,product_name,(45,int(h*.17),w-45,int(h*.36)),ink)
        _put_photo(img,photo,(int(w*.13),int(h*.40),int(w*.87),int(h*.83)),50,accent)
        d.rounded_rectangle((int(w*.12),int(h*.87),int(w*.88),int(h*.965)),radius=26,fill=accent)
        _small_desc(d,description,(int(w*.15),int(h*.88),int(w*.85),int(h*.95)),bg)
    return img


def _perspective_coefficients(destination, source):
    # Perspektif: cari koefisien mapping piksel output ke artwork sumber.
    m=[]; values=[]
    for (x,y),(u,v) in zip(destination,source):
        m.append([x,y,1,0,0,0,-u*x,-u*y]); values.append(u)
        m.append([0,0,0,x,y,1,-v*x,-v*y]); values.append(v)
    for i in range(8):
        pivot=max(range(i,8),key=lambda r: abs(m[r][i]))
        m[i],m[pivot]=m[pivot],m[i]
        values[i],values[pivot]=values[pivot],values[i]
        if abs(m[i][i]) < 1e-10:
            raise ValueError("Koordinat bidang kemasan tidak valid")
        for j in range(i+1,8):
            fac=m[j][i]/m[i][i]
            for k in range(i,8):
                m[j][k]-=fac*m[i][k]
            values[j]-=fac*values[i]
    sol=[0]*8
    for i in reversed(range(8)):
        sol[i]=(values[i]-sum(m[i][j]*sol[j] for j in range(i+1,8)))/m[i][i]
    return sol


def _mockup_polygon(index):
    # FRONT FACE: kiri-atas, kanan-atas, kanan-bawah, kiri-bawah.
    # Semua bentuk sengaja dibesarkan agar terlihat lebih jelas di website.
    shapes = [
        ([(345,300),(718,325),(718,992),(345,967)], (128,-77), "TALL BOX"),
        ([(206,445),(834,464),(834,902),(206,883)], (128,-91), "WIDE BOX"),
        ([(255,335),(815,367),(815,954),(255,922)], (127,-90), "CUBE BOX"),
        ([(328,464),(787,483),(787,1010),(328,990)], (135,-89), "GABLE BOX"),
    ]
    return shapes[index % 4]


def _render_box(canvas, index):
    """Mockup 3D terkontrol: studio shadow, shading, dan tekstur kertas."""
    face, (dx, dy), _ = _mockup_polygon(index)
    A, B, C, D = face
    W, H = canvas.size

    # Bayangan studio: lembut + bayangan kontak di bawah box.
    shadow = Image.new("RGBA", (W, H), (0,0,0,0))
    sd = ImageDraw.Draw(shadow)
    xs = [p[0] for p in face]
    ys = [p[1] for p in face]
    sd.ellipse((min(xs)-48, max(ys)-48, max(xs)+dx+120, max(ys)+57),
               fill=(38,30,22,88))
    canvas.alpha_composite(shadow.filter(ImageFilter.GaussianBlur(43)))
    contact = Image.new("RGBA", (W,H), (0,0,0,0))
    cd = ImageDraw.Draw(contact)
    cd.ellipse((min(xs),max(ys)-10,max(xs)+dx+45,max(ys)+19),
               fill=(42,33,24,60))
    canvas.alpha_composite(contact.filter(ImageFilter.GaussianBlur(15)))

    # Tiga permukaan: top terang, front natural, right side lebih gelap.
    top = [A, (A[0]+dx,A[1]+dy), (B[0]+dx,B[1]+dy), B]
    side = [B, (B[0]+dx,B[1]+dy), (C[0]+dx,C[1]+dy), C]
    d = ImageDraw.Draw(canvas)
    d.polygon(side, fill="#B69A78")
    d.polygon(top, fill="#E9D9BF")
    d.polygon(face, fill="#DBBD94")

    # Gradien pencahayaan meniru studio photo (tidak 3D fotorealistik).
    def shade_polygon(polygon, base, left_delta, right_delta):
        mask = Image.new("L", (W,H), 0)
        ImageDraw.Draw(mask).polygon(polygon, fill=255)
        r,g,b = tuple(int(base[i:i+2],16) for i in (1,3,5))
        strip = Image.new("RGB",(W,1))
        sp = strip.load()
        for x in range(W):
            delta = left_delta + (right_delta-left_delta)*(x/W)
            sp[x,0] = tuple(max(0,min(255,int(k+delta))) for k in (r,g,b))
        canvas.paste(strip.resize((W,H)),(0,0),mask)

    shade_polygon(side, "#B69A78", 10, -23)
    shade_polygon(top, "#E9D9BF", 14, -7)
    shade_polygon(face, "#DBBD94", 14, -15)

    d = ImageDraw.Draw(canvas)
    # Lipatan halus kertas / sudut cahaya, bukan outline tebal.
    d.line([A,B], fill="#FCEDD1", width=3)
    d.line([A,D], fill="#F2D8B0", width=3)
    d.line([B,(B[0]+dx,B[1]+dy)], fill="#A88A68", width=3)
    d.line([B,C], fill="#9D7F5B", width=3)
    d.line([(B[0]+dx,B[1]+dy),(C[0]+dx,C[1]+dy)], fill="#B69C78", width=2)
    d.line([D,C], fill="#A98A67", width=3)

    if index == 3:
        apex = (565,225)
        back_apex = (apex[0]+dx,apex[1]+dy)
        d.polygon([apex,back_apex,(B[0]+dx,B[1]+dy),B], fill="#B79A78")
        d.polygon([A,apex,B],fill="#EAD4B5")
        d.line([A,apex,B],fill="#9F8160",width=3)
        d.line([apex,back_apex],fill="#CFB696",width=3)
        # Lubang pegangan karton dan highlight untuk memberi kedalaman.
        d.ellipse((apex[0]-15,apex[1]+45,apex[0]+15,apex[1]+72),fill="#B69A79")
        d.arc((apex[0]-16,apex[1]+45,apex[0]+16,apex[1]+74),0,180,
              fill="#866E54",width=2)
    return face


def _photo_reference_surface(base_box_path, filename, normalized_corners):
    """Buka mockup foto dan tentukan 4 titik bidang yang akan dicetak artwork.

    normalized_corners: koordinat 0..1 pada GAMBAR ASLI, urutan TL, TR, BR, BL.
    Menggunakan contain agar seluruh kotak tetap terlihat (tidak dicrop).
    """
    if not base_box_path:
        return None
    reference_path = Path(base_box_path).parent / filename
    if not reference_path.is_file():
        return None

    with Image.open(reference_path) as source:
        reference = ImageOps.exif_transpose(source).convert("RGBA")

    scaled = ImageOps.contain(reference, (SIZE, SIZE), Image.Resampling.LANCZOS)
    offset_x = (SIZE - scaled.width) // 2
    offset_y = (SIZE - scaled.height) // 2
    canvas = Image.new("RGBA", (SIZE, SIZE), "#F5F4F0")
    canvas.alpha_composite(scaled, (offset_x, offset_y))
    face = [
        (offset_x + x * scaled.width, offset_y + y * scaled.height)
        for x, y in normalized_corners
    ]
    return canvas, face


def _render_horizontal_photo_mockup(base_box_path):
    """Foto box horizontal: artwork mengikuti bidang tutup bagian atas."""
    return _photo_reference_surface(
        base_box_path,
        "box_horizontal_blank.png",
        [
            (0.297, 0.095),  # kiri belakang
            (0.987, 0.268),  # kanan belakang
            (0.850, 0.610),  # kanan depan
            (0.102, 0.430),  # kiri depan
        ],
    )


def _render_cube_photo_mockup(base_box_path):
    """Foto kubus: artwork hanya pada bidang depan, bukan sisi kanan."""
    return _photo_reference_surface(
        base_box_path,
        "box_cube_blank.png",
        [
            (0.108, 0.245),  # kiri atas
            (0.595, 0.321),  # kanan atas
            (0.595, 0.920),  # kanan bawah
            (0.113, 0.814),  # kiri bawah
        ],
    )


def _render_gable_photo_mockup(base_box_path):
    """Foto gable handle box: artwork pada PANEL DEPAN, bukan atap/pegangan.

    Titik diperkirakan dari screenshot referensi 600x600. Untuk referensi
    dengan sudut kamera berbeda, nilai dapat disesuaikan setelah tes nyata.
    """
    return _photo_reference_surface(
        base_box_path,
        "box_gable_blank.png",
        [
            (0.307, 0.535),  # depan kiri atas, di bawah lipatan atap
            (0.859, 0.396),  # depan kanan atas
            (0.847, 0.770),  # depan kanan bawah
            (0.304, 0.936),  # depan kiri bawah
        ],
    )


def _compose(product_name, description, theme, photo, index,
             ai_background=None, base_box_path=None, palette_offset=0):
    W = SIZE
    H = SIZE

    # Pilih foto khusus per desain; kalau file referensi belum ada,
    # gunakan bentuk 3D terkontrol sebagai fallback.
    horizontal_reference = (
        _render_horizontal_photo_mockup(base_box_path)
        if index == 1 and base_box_path else None
    )
    cube_reference = (
        _render_cube_photo_mockup(base_box_path)
        if index == 2 and base_box_path else None
    )
    gable_reference = (
        _render_gable_photo_mockup(base_box_path)
        if index == 3 and base_box_path else None
    )

    if horizontal_reference is not None:
        canvas, face = horizontal_reference
    elif cube_reference is not None:
        canvas, face = cube_reference
    elif gable_reference is not None:
        canvas, face = gable_reference
    elif (index == 0 and ai_background is not None and base_box_path
          and Path(base_box_path).is_file()):
        # Pertahankan mockup box tinggi yang sudah berjalan.
        with Image.open(base_box_path) as reference:
            canvas = ImageOps.fit(
                reference.convert("RGBA"), (W, H),
                method=Image.Resampling.LANCZOS,
            )
        scale = W / 512.0
        face = [
            (144 * scale, 138 * scale),
            (287 * scale, 169 * scale),
            (287 * scale, 430 * scale),
            (148 * scale, 399 * scale),
        ]
    else:
        canvas = Image.new("RGBA", (W, H), "#F6F5F1")
        d = ImageDraw.Draw(canvas)
        d.rectangle((0, int(H * .80), W, H), fill="#F0EEE9")
        face = _render_box(canvas, index)
    A,B,C,D=face
    # small inset so a kraft border remains around front panel
    cx=sum(p[0] for p in face)/4
    cy=sum(p[1] for p in face)/4
    if horizontal_reference is not None:
        shrink = .965
    elif cube_reference is not None:
        shrink = .96
    elif gable_reference is not None:
        shrink = .90  # ruang kosong agar artwork tidak melewati lipatan depan
    else:
        shrink = .94 if index != 3 else .91
    inner=[(cx+(x-cx)*shrink,cy+(y-cy)*shrink) for x,y in face]
    front_w=(abs(B[0]-A[0])+abs(C[0]-D[0]))/2
    front_h=(abs(D[1]-A[1])+abs(C[1]-B[1]))/2
    art=_artwork(product_name,description,theme,photo,index,front_w/front_h,
                 ai_background=ai_background, palette_offset=palette_offset).convert("RGBA")
    src=[(0,0),(art.width-1,0),(art.width-1,art.height-1),(0,art.height-1)]
    coeff=_perspective_coefficients(inner,src)
    warped=art.transform((W,H),Image.Transform.PERSPECTIVE,coeff,resample=Image.Resampling.BICUBIC,
                          fillcolor=(0,0,0,0))
    mask=Image.new("L",(W,H),0)
    ImageDraw.Draw(mask).polygon(inner,fill=255)
    alpha=Image.composite(warped.getchannel("A"), Image.new("L",(W,H),0),mask)
    warped.putalpha(alpha)
    canvas=Image.alpha_composite(canvas,warped)
    return canvas.convert("RGB")


def generate_box_packaging_series(product_name, description, theme,
                                  product_image_path, base_box_path, output_dir, count=4,
                                  artwork_images=None, palette_offset=0):
    """Empat box dengan geometri terkontrol; artwork AI jika disediakan.

    Antarmuka tetap cocok dengan comfyui_service.py yang sudah berjalan.
    ComfyUI membuat artwork, sedangkan bentuk kotak tetap geometri/foto referensi.
    """
    if not product_image_path or not Path(product_image_path).is_file():
        raise FileNotFoundError("Foto produk tidak ditemukan; unggah foto produk kembali")
    out=Path(output_dir)
    out.mkdir(parents=True,exist_ok=True)
    with Image.open(product_image_path) as uploaded:
        photo=ImageOps.exif_transpose(uploaded).convert("RGB")
    # Variasi pertama dapat memakai mockup foto yang sudah stabil dari
    # label_service.py, jadi perubahan ini tidak membuang hasil yang disukai.
    try:
        from .label_service import generate_box_packaging_series as original_generator
    except ImportError:  # Saat modul dicoba sendiri di luar package Django
        original_generator = None

    if artwork_images is not None and len(artwork_images) < count:
        raise ValueError("Artwork ComfyUI kurang dari jumlah desain yang diminta")

    paths=[]
    for i in range(count):
        # Fallback lama tetap dipakai hanya jika artwork AI tidak dikirim.
        if artwork_images is None and i == 0 and original_generator is not None and not palette_offset and Path(base_box_path).is_file():
            existing = original_generator(
                product_name, description, theme,
                product_image_path, base_box_path, out, count=1
            )
            paths.extend(existing)
            continue
        ai_image = artwork_images[i] if artwork_images is not None else None
        img=_compose(product_name,description,theme,photo,i,
                     ai_background=ai_image,base_box_path=base_box_path, palette_offset=palette_offset)
        path=out/f"kemasan_{uuid4().hex}.png"
        img.save(path,format="PNG")
        paths.append(str(path))
    return paths
