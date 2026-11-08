"""KreatifAI | eksperimen empat bentuk kotak berbeda.

Mode ini menggambar mockup 3D terkontrol dan mencetak artwork pada bagian
muka kotak. Ia BELUM memakai ComfyUI/AI generatif untuk mencipta bentuk.

Kompatibel sebagai pengganti generate_box_packaging_series pada
comfyui_service.py, tanpa mengganti label_service.py lama.
"""

from pathlib import Path
from uuid import uuid4

from PIL import Image, ImageDraw, ImageFont, ImageOps, ImageFilter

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
    l,t,r,b = (int(v) for v in rect)
    pw,ph = r-l,b-t
    target = ImageOps.fit(photo, (pw,ph), method=Image.Resampling.LANCZOS)
    mask = Image.new("L", (pw,ph), 0)
    md = ImageDraw.Draw(mask)
    md.rounded_rectangle((0,0,pw-1,ph-1), radius=max(5,roundness), fill=255)
    canvas.paste(target, (l,t), mask)
    ImageDraw.Draw(canvas).rounded_rectangle((l,t,r-1,b-1), radius=max(5,roundness),
                                             outline=rim, width=max(8, int(min(pw,ph)*.028)))


def _artwork(product_name, description, theme, photo, index, ratio):
    # ratio = lebar : tinggi bidang depan; berbagai bentuk kotak punya rasio berbeda.
    w=1000
    h=int(w/ratio)
    bg,accent,ink=_color_scheme(theme,index)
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
    # FRONT FACE (TL TR BR BL), perspective depth vector, and optional roof.
    shapes=[
        ([(345,300),(718,325),(718,992),(345,967)], (128,-77),"TALL BOX"),
        ([(250,473),(812,492),(812,850),(250,831)], (128,-98),"WIDE BOX"),
        ([(300,396),(801,416),(801,924),(300,904)], (115,-92),"CUBE BOX"),
        ([(365,428),(760,450),(760,974),(365,952)], (122,-88),"GABLE BOX"),
    ]
    return shapes[index%4]


def _render_box(canvas, index):
    face, (dx,dy), name = _mockup_polygon(index)
    d=ImageDraw.Draw(canvas)
    W,H=canvas.size
    # soft shadow behind feet
    shadow=Image.new("RGBA",(W,H),(0,0,0,0))
    sd=ImageDraw.Draw(shadow)
    xs=[p[0] for p in face];ys=[p[1] for p in face]
    sd.ellipse((min(xs)-50,max(ys)-65,max(xs)+dx+90,max(ys)+45),fill=(50,45,40,90))
    shadow=shadow.filter(ImageFilter.GaussianBlur(39))
    canvas.alpha_composite(shadow)
    d=ImageDraw.Draw(canvas)
    A,B,C,D=face
    top=[A,(A[0]+dx,A[1]+dy),(B[0]+dx,B[1]+dy),B]
    side=[B,(B[0]+dx,B[1]+dy),(C[0]+dx,C[1]+dy),C]
    d.polygon(side, fill="#B99A73")
    d.polygon(top, fill="#E8D6BB")
    d.polygon(face, fill="#D9BC96")
    d.line([B,(B[0]+dx,B[1]+dy)],fill="#A48361",width=3)
    d.line([B,C],fill="#B8956D",width=3)
    if index==3:
        apex=(570,248)
        # gable roof front triangle and side roof, with a crease
        back_apex=(apex[0]+dx,apex[1]+dy)
        d.polygon([apex,back_apex,(B[0]+dx,B[1]+dy),B], fill="#C8A984")
        d.polygon([A,apex,B],fill="#ECD9BC")
        d.line([A,apex,B],fill="#A98964",width=4)
        # handle/closing tab
        d.ellipse((apex[0]-15,apex[1]+45,apex[0]+15,apex[1]+75),fill="#A88761")
    return face


def _compose(product_name,description,theme,photo,index):
    W=SIZE; H=SIZE
    canvas=Image.new("RGBA",(W,H),"#F6F5F1")
    d=ImageDraw.Draw(canvas)
    d.rectangle((0,int(H*.80),W,H),fill="#F0EEE9")
    face=_render_box(canvas,index)
    A,B,C,D=face
    # small inset so a kraft border remains around front panel
    cx=sum(p[0] for p in face)/4
    cy=sum(p[1] for p in face)/4
    shrink=.94 if index!=3 else .91
    inner=[(cx+(x-cx)*shrink,cy+(y-cy)*shrink) for x,y in face]
    front_w=(abs(B[0]-A[0])+abs(C[0]-D[0]))/2
    front_h=(abs(D[1]-A[1])+abs(C[1]-B[1]))/2
    art=_artwork(product_name,description,theme,photo,index,front_w/front_h).convert("RGBA")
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
                                  product_image_path, base_box_path, output_dir, count=4):
    """4 pilihan kotak berlainan BENTUK, bukan hasil AI generatif.

    Antarmuka parameter identik dengan fungsi versi sebelumnya agar pemanggilan
    di comfyui_service.py tidak perlu diubah. base_box_path tetap diterima
    untuk kompatibilitas, tetapi bentuk dihasilkan oleh geometri lokal.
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

    paths=[]
    for i in range(count):
        if i == 0 and original_generator is not None:
            existing = original_generator(
                product_name, description, theme,
                product_image_path, base_box_path, out, count=1
            )
            paths.extend(existing)
            continue
        img=_compose(product_name,description,theme,photo,i)
        path=out/f"kemasan_{uuid4().hex}.png"
        img.save(path,format="PNG")
        paths.append(str(path))
    return paths
