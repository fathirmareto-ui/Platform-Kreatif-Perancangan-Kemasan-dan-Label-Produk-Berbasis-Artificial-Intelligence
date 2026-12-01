import json
import time
import uuid
import urllib.request
import urllib.parse
from pathlib import Path
import mimetypes
from io import BytesIO

from PIL import Image

from django.conf import settings
from .label_service import add_product_label
from .box_shape_variations import generate_box_packaging_series


COMFYUI_URL = "http://127.0.0.1:8188"

# Folder referensi kemasan
REFERENCE_DIR = Path(settings.MEDIA_ROOT) / "reference_packaging"


# =========================
# KONFIGURASI JENIS KEMASAN
# =========================
PACKAGING_CONFIGS = {
    "standing_pouch": {
        "reference": "standing_pouch_blank.png",
        "shape_prompt": (
            "one single upright resealable stand-up pouch, front-facing, "
            "symmetrical, fully visible from top to bottom, centered"
        ),
        "negative": "box, bottle, jar, can, multiple packages, collage",
        "width": 512,
        "height": 768,
        "denoise": 0.45,
    },
    "box_tall": {
        "reference": "box_tall_blank.png",
        "shape_prompt": (
            "one single tall rectangular cardboard box, upright, front-facing, "
            "fully visible, centered"
        ),
        "negative": "pouch, bottle, jar, can, multiple boxes, collage",
        "width": 512,
        "height": 768,
        "denoise": 0.65,
    },
    "lunch_box": {
        "reference": "lunch_box_blank.png",
        "shape_prompt": (
            "one single closed paper food box / lunch box, clean structure, "
            "three-quarter view, fully visible, centered"
        ),
        "negative": "pouch, bottle, jar, can, multiple boxes, open box, collage",
        "width": 768,
        "height": 512,
        "denoise": 0.45,
    },
    "plastic_bottle": {
        "reference": "plastic_bottle_blank.png",
        "shape_prompt": (
            "one single plastic bottle with cap, upright, front-facing, "
            "fully visible, centered"
        ),
        "negative": "box, pouch, jar, can, multiple bottles, collage",
        "width": 512,
        "height": 768,
        "denoise": 0.45,
    },
    "sachet": {
        "reference": "sachet_blank.png",
        "shape_prompt": (
            "one single sachet package, flat sealed packet, front-facing, "
            "fully visible, centered"
        ),
        "negative": "box, bottle, jar, can, multiple sachets, collage",
        "width": 512,
        "height": 768,
        "denoise": 0.45,
    },
    "jar": {
        "reference": "jar_blank.png",
        "shape_prompt": (
            "one single glass jar with lid, upright, front-facing, "
            "fully visible, centered"
        ),
        "negative": "box, pouch, bottle, can, multiple jars, collage",
        "width": 512,
        "height": 768,
        "denoise": 0.45,
    },
    "tin_can": {
        "reference": "tin_can_blank.png",
        "shape_prompt": (
            "one single metal tin can, upright, front-facing, "
            "fully visible, centered"
        ),
        "negative": "box, pouch, bottle, jar, multiple cans, collage",
        "width": 512,
        "height": 768,
        "denoise": 0.45,
    },
    "aluminum_can": {
        "reference": "aluminum_can_blank.png",
        "shape_prompt": (
            "one single aluminum beverage can, upright, front-facing, "
            "fully visible, centered"
        ),
        "negative": "box, pouch, bottle, jar, multiple cans, collage",
        "width": 512,
        "height": 768,
        "denoise": 0.45,
    },
}


# =========================
# ALIAS NILAI DARI FORM
# =========================
PACKAGING_ALIASES = {
    "standing_pouch": "standing_pouch",
    "pouch": "standing_pouch",
    "doypack": "standing_pouch",

    "box_tall": "box_tall",
    "box": "box_tall",
    "kotak": "box_tall",
    "kotak_tinggi": "box_tall",

    "lunch_box": "lunch_box",
    "food_box": "lunch_box",
    "paper_lunch_box": "lunch_box",
    "box_makanan": "lunch_box",

    "bottle": "plastic_bottle",
    "box_ai": "box_tall",
    "plastic_bottle": "plastic_bottle",
    "botol": "plastic_bottle",
    "botol_plastik": "plastic_bottle",

    "sachet": "sachet",
    "saset": "sachet",

    "jar": "jar",
    "toples": "jar",

    "tin_can": "tin_can",
    "kaleng": "tin_can",

    "aluminum_can": "aluminum_can",
    "can": "aluminum_can",
    "kaleng_minuman": "aluminum_can",
}


def get_packaging_config(packaging_type):
    value = str(packaging_type or "").strip().lower().replace("-", "_").replace(" ", "_")
    normalized = PACKAGING_ALIASES.get(value, value)
    if normalized not in PACKAGING_CONFIGS:
        raise ValueError("Jenis kemasan tidak valid.")
    return PACKAGING_CONFIGS[normalized]


def upload_image_to_comfyui(local_path):
    """
    Upload gambar referensi ke ComfyUI agar bisa dipakai oleh node LoadImage.
    """
    if not local_path.exists():
        raise FileNotFoundError(f"File referensi tidak ditemukan: {local_path}")

    boundary = f"----WebKitFormBoundary{uuid.uuid4().hex}"
    mime_type = mimetypes.guess_type(local_path.name)[0] or "application/octet-stream"

    with open(local_path, "rb") as f:
        file_data = f.read()

    body = []
    body.append(f"--{boundary}\r\n".encode())
    body.append(
        f'Content-Disposition: form-data; name="image"; filename="{local_path.name}"\r\n'.encode()
    )
    body.append(f"Content-Type: {mime_type}\r\n\r\n".encode())
    body.append(file_data)
    body.append(b"\r\n")

    body.append(f"--{boundary}\r\n".encode())
    body.append(b'Content-Disposition: form-data; name="type"\r\n\r\n')
    body.append(b"input\r\n")

    body.append(f"--{boundary}\r\n".encode())
    body.append(b'Content-Disposition: form-data; name="overwrite"\r\n\r\n')
    body.append(b"true\r\n")

    body.append(f"--{boundary}--\r\n".encode())

    data = b"".join(body)

    request = urllib.request.Request(
        f"{COMFYUI_URL}/upload/image",
        data=data,
        headers={"Content-Type": f"multipart/form-data; boundary={boundary}"},
        method="POST",
    )

    with urllib.request.urlopen(request, timeout=60) as response:
        result = json.loads(response.read().decode("utf-8"))

    # result biasanya berisi "name"
    return result.get("name", local_path.name)


def submit_workflow(workflow):
    payload = json.dumps({
        "prompt": workflow,
        "client_id": str(uuid.uuid4())
    }).encode("utf-8")

    request = urllib.request.Request(
        f"{COMFYUI_URL}/prompt",
        data=payload,
        headers={"Content-Type": "application/json"},
        method="POST"
    )

    with urllib.request.urlopen(request, timeout=60) as response:
        result = json.loads(response.read().decode("utf-8"))

    return result["prompt_id"]


def wait_for_history(prompt_id, max_attempts=120, sleep_seconds=2):
    history = None

    for _ in range(max_attempts):
        time.sleep(sleep_seconds)

        with urllib.request.urlopen(
            f"{COMFYUI_URL}/history/{prompt_id}",
            timeout=60
        ) as response:
            data = json.loads(response.read().decode("utf-8"))

        if prompt_id in data:
            history = data[prompt_id]
            break

    if history is None:
        raise TimeoutError("Proses AI terlalu lama.")

    return history


def download_comfyui_image(image_info):
    query = urllib.parse.urlencode({
        "filename": image_info["filename"],
        "subfolder": image_info.get("subfolder", ""),
        "type": image_info.get("type", "output")
    })

    with urllib.request.urlopen(
        f"{COMFYUI_URL}/view?{query}",
        timeout=60
    ) as response:
        return response.read()


def build_prompt(product_name, description, theme, shape_prompt):
    return (
        f"Professional commercial packaging design for {product_name}. "
        f"Product description: {description}. "
        f"Design theme: {theme}. "
        f"Packaging shape: {shape_prompt}. "

        "Generate exactly one package only. "
        "Keep the packaging structure consistent with the reference image if available. "
        "Front-facing or slightly angled product mockup, but still clean and clear. "
        "Entire package must be fully visible from top to bottom. "
        "Do not create multiple packages. "

        "The packaging artwork must clearly represent the actual product. "
        "Use realistic product illustration or visual element matching the product description. "
        "Create attractive branding, elegant coordinated colors, and clean layout. "
        "Leave a clean front area suitable for product identity. "
        "Create colorful professional printed packaging artwork. "
        "Include a prominent illustration of the actual product "
        "described by the user, printed on the front panel. "
        "Use creative colors, patterns, typography and branding. "
        "The packaging must look like a finished retail product, "
        "not a plain cardboard box. "
        "Make the design visually attractive and eye-catching. "
        "Apply a colorful printed packaging design directly onto the front surface. "
        "Include a clearly visible realistic illustration of the product. "
        "Use the product description to create appropriate packaging artwork. "
        "Make the front panel visually attractive with strong branding. "
        "The product artwork must be part of the packaging print, not floating outside. "

        "High-quality realistic commercial packaging mockup. "
        "Professional studio product photography. "
        "Soft lighting. Clean neutral background. Sharp focus. "
        "No people, no hands, no unrelated objects."
    )


def build_negative_prompt(extra_negative=""):
    base_negative = (
        "multiple packages, duplicate objects, collage, split screen, multiple panels, "
        "opened packaging, broken packaging, distorted packaging, deformed shape, "
        "cropped package, blurry, low quality, watermark, gibberish text, unreadable typography, "
        "messy composition, extra objects, extra food outside packaging"
    )

    if extra_negative:
        return base_negative + ", " + extra_negative
    return base_negative



BOX_VARIANT_DIRECTIONS = (
    "navy and gold, elegant organic lines, layered caramel-colored illustrations",
    "warm cream and orange, bold geometric curves, contemporary printed shapes",
    "forest green and bronze, artisanal hand drawn botanical linework",
    "purple and sunshine yellow, playful bright abstract geometric art",
)


def _load_workflow():
    workflow_path = Path(settings.BASE_DIR) / "KreatifAI_API.json"
    if not workflow_path.is_file():
        raise FileNotFoundError(f"Workflow ComfyUI tidak ditemukan: {workflow_path}")
    with workflow_path.open("r", encoding="utf-8") as file:
        workflow = json.load(file)

    required = ("2", "3", "4", "5", "7", "8", "9")
    missing = [node for node in required if node not in workflow]
    if missing:
        raise ValueError(
            "Workflow KreatifAI_API.json tidak cocok. Node hilang: "
            + ", ".join(missing)
        )
    return workflow


def _render_comfyui_image(workflow, prompt, negative, width=512, height=512, steps=20):
    # Selalu satu gambar untuk penggunaan VRAM lebih ringan.
    data = json.loads(json.dumps(workflow))
    data["3"]["inputs"]["text"] = prompt
    data["5"]["inputs"]["text"] = negative
    data["4"]["inputs"].update({
        "seed": uuid.uuid4().int % (2**63),
        "steps": steps,
        "cfg": 6.5,
        "sampler_name": "dpmpp_2m",
        "scheduler": "karras",
        "denoise": 1.0,
        "latent_image": ["8", 0],
    })
    data["8"]["inputs"].update({
        "width": width, "height": height, "batch_size": 1,
    })
    # Tidak gunakan LoadImage lama. Node tersebut berisi images.webp
    # dan tidak diperlukan untuk text-to-image artwork.
    data.pop("10", None)
    data.pop("11", None)
    # Buang checkpoint duplikat yang tidak terpakai bila ada.
    data.pop("1", None)

    prompt_id = submit_workflow(data)
    history = wait_for_history(prompt_id, max_attempts=120, sleep_seconds=2)
    status = history.get("status", {})
    if status.get("status_str") == "error":
        raise RuntimeError(f"ComfyUI gagal memproses prompt {prompt_id}. Periksa log ComfyUI.")
    images = history.get("outputs", {}).get("9", {}).get("images", [])
    if not images:
        raise RuntimeError(
            f"ComfyUI tidak mengeluarkan gambar untuk prompt {prompt_id}. "
            "Periksa hasil node SaveImage (9) dan log ComfyUI."
        )
    raw = download_comfyui_image(images[0])
    with Image.open(BytesIO(raw)) as source:
        rendered = source.convert("RGB")
    return rendered, prompt_id


def _generate_box_ai(product_name, description, theme, product_image_path):
    """Empat artwork AI, ditempelkan ke empat bentuk kotak yang tetap utuh."""
    if not product_image_path or not Path(product_image_path).is_file():
        raise FileNotFoundError("Foto produk tidak ditemukan. Silakan upload ulang.")

    base = _load_workflow()
    backgrounds = []
    prompt_ids = []

    # Penting: hasil AI adalah pola/grafis latar, bukan kotak 3D,
    # sehingga bentuk kemasan tidak ikut terdistorsi.
    for variant, direction in enumerate(BOX_VARIANT_DIRECTIONS, start=1):
        prompt = (
            f"Professional illustrated retail packaging artwork for {product_name}. "
            f"The actual product is: {description}. "
            f"Design theme: {theme}. "
            f"Color palette and visual direction: {direction}. "

            "Create beautiful commercial food or product packaging artwork "
            "that clearly represents the actual product described above. "
            "Feature recognizable illustrations of the real product, "
            "with accurate appearance, texture, color, and shape. "

            "The product illustration must be the main decorative element, "
            "not random abstract shapes. "

            "Attractive professional graphic composition, harmonious colors, "
            "premium retail illustration, visually balanced decoration. "
            "Flat 2D packaging artwork, not a 3D mockup. "
            "No text, no letters, no logos, no watermark."
        )

        negative = (
            "box, cardboard carton, bottle, jar, pouch, multiple packages, photography, "
            "room, studio, realistic 3D mockup, split screen, collage, watermark, "
            "text, typography, words, numbers, letters, brand names, gibberish"
        )
        try:
            artwork, prompt_id = _render_comfyui_image(
                base, prompt, negative, width=512, height=512, steps=20
            )
        except (OSError, TimeoutError) as error:
            raise RuntimeError(
                f"Artwork AI {variant}/4 gagal. Pastikan ComfyUI Desktop aktif "
                f"di {COMFYUI_URL}. Detail: {error}"
            ) from error
        backgrounds.append(artwork)
        prompt_ids.append(prompt_id)

    output_dir = Path(settings.MEDIA_ROOT) / "generated"
    base_box = REFERENCE_DIR / "box_tall_blank.png"
    generated_files = generate_box_packaging_series(
        product_name=product_name,
        description=description,
        theme=theme,
        product_image_path=product_image_path,
        base_box_path=base_box,
        output_dir=output_dir,
        count=4,
        artwork_images=backgrounds,
    )
    return {
        "prompt_id": prompt_ids[-1],
        "prompt_ids": prompt_ids,
        "generation_mode": "ComfyUI artwork + mockup terkontrol",
        "images": [
            f"{settings.MEDIA_URL}generated/{Path(path).name}"
            for path in generated_files
        ],
    }


def generate_packaging(product_name, description, theme, packaging_type,
                       product_image_path=None, palette_offset=0):
    """Entry point yang tetap cocok dengan pemanggilan views.py lama."""
    if packaging_type == "box":
        paths = generate_box_packaging_series(
            product_name, description, theme, product_image_path,
            REFERENCE_DIR / "box_tall_blank.png", Path(settings.MEDIA_ROOT) / "generated",
            palette_offset=palette_offset,
        )
        return {"images": [f"{settings.MEDIA_URL}generated/{Path(p).name}" for p in paths]}
    normalized = str(packaging_type or "").strip().lower().replace("-", "_").replace(" ", "_")
    normalized = PACKAGING_ALIASES.get(normalized, normalized)
    selected = get_packaging_config(normalized)

    # Mode Box: benar-benar meminta 4 artwork ke ComfyUI.
    if normalized == "box_tall":
        return _generate_box_ai(product_name, description, theme, product_image_path)

    # Kemasan lain tetap memakai alur semula (4 gambar berurutan).
    base_workflow = _load_workflow()
    prompt = build_prompt(product_name, description, theme, selected["shape_prompt"])
    negative = build_negative_prompt(selected.get("negative", ""))
    reference_path = REFERENCE_DIR / selected["reference"]
    uploaded_reference_name = (
        upload_image_to_comfyui(reference_path) if reference_path.is_file() else
        upload_image_to_comfyui(Path(product_image_path)) if product_image_path else None
    )
    output_dir = Path(settings.MEDIA_ROOT) / "generated"
    output_dir.mkdir(parents=True, exist_ok=True)
    generated = []
    last_prompt_id = None

    for index in range(4):
        workflow = json.loads(json.dumps(base_workflow))
        workflow["3"]["inputs"]["text"] = prompt
        workflow["5"]["inputs"]["text"] = negative
        workflow["4"]["inputs"].update({
            "seed": uuid.uuid4().int % (2**63), "steps": 20, "cfg": 7,
            "sampler_name": "dpmpp_2m", "scheduler": "karras",
        })
        workflow["8"]["inputs"].update({
            "batch_size": 1, "width": selected["width"], "height": selected["height"],
        })
        if uploaded_reference_name:
            workflow["10"]["inputs"]["image"] = uploaded_reference_name
            workflow["4"]["inputs"]["latent_image"] = ["11", 0]
            workflow["4"]["inputs"]["denoise"] = selected["denoise"]
        else:
            workflow["4"]["inputs"]["latent_image"] = ["8", 0]
            workflow["4"]["inputs"]["denoise"] = 1.0
            workflow.pop("10", None)
            workflow.pop("11", None)

        prompt_id = submit_workflow(workflow)
        last_prompt_id = prompt_id
        history = wait_for_history(prompt_id)
        images = history.get("outputs", {}).get("9", {}).get("images", [])
        if not images:
            raise RuntimeError(f"Gagal menghasilkan desain {index + 1}/4 pada ComfyUI.")
        image_data = download_comfyui_image(images[0])
        output_name = f"kemasan_{uuid.uuid4().hex}.png"
        output_path = output_dir / output_name
        with output_path.open("wb") as file:
            file.write(image_data)
        add_product_label(output_path, product_name)
        generated.append(f"{settings.MEDIA_URL}generated/{output_name}")

    return {"prompt_id": last_prompt_id, "images": generated,
            "generation_mode": "ComfyUI mockup"}
