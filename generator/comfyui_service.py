import json
import time
import uuid
import urllib.request
import urllib.parse
from pathlib import Path
import mimetypes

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
    normalized = PACKAGING_ALIASES.get(packaging_type, packaging_type)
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


def generate_packaging(
    product_name,
    description,
    theme,
    packaging_type,
    product_image_path=None
):

    selected = get_packaging_config(packaging_type)
    
def generate_packaging(
    product_name,
    description,
    theme,
    packaging_type,
    product_image_path=None
):
        # MODE KHUSUS BOX:
    # untuk box kita tidak pakai ComfyUI dulu,
    # supaya hasil lebih rapi, lebih cepat, dan tetap 4 desain.
    if packaging_type == "box":
        output_dir = Path(settings.MEDIA_ROOT) / "generated"
        reference_dir = Path(settings.MEDIA_ROOT) / "reference_packaging"
        base_box_path = reference_dir / "box_tall_blank.png"

        generated_files = generate_box_packaging_series(
            product_name=product_name,
            description=description,
            theme=theme,
            product_image_path=product_image_path,
            base_box_path=base_box_path,
            output_dir=output_dir,
            count=4
        )

        return {
            "prompt_id": f"box-{uuid.uuid4().hex[:8]}",
            "images": [
                f"{settings.MEDIA_URL}generated/{Path(file_path).name}"
                for file_path in generated_files
            ]
        }
        
    # 1. Mengambil konfigurasi kemasan
    selected = get_packaging_config(packaging_type)

    # 2. Baca workflow dasar
    workflow_path = Path(settings.BASE_DIR) / "KreatifAI_API.json"
    with open(workflow_path, "r", encoding="utf-8") as file:
        base_workflow = json.load(file)


    # 2. Baca workflow dasar
    workflow_path = Path(settings.BASE_DIR) / "KreatifAI_API.json"
    with open(workflow_path, "r", encoding="utf-8") as file:
        base_workflow = json.load(file)

    # 3. Siapkan prompt
    prompt = build_prompt(
        product_name=product_name,
        description=description,
        theme=theme,
        shape_prompt=selected["shape_prompt"],
    )

    negative_prompt = build_negative_prompt(selected.get("negative", ""))
    
    # Khusus Box: AI membuat artwork, bukan bentuk kotaknya.
    if selected["reference"] == "box_tall_blank.png":
        prompt = (
            f"Beautiful flat 2D packaging label artwork for {product_name}. "
            f"Product information: {description}. "
            f"Visual style: {theme}. "
            "Eye-catching premium retail packaging graphic design. "
            "Large colorful product illustration matching the description. "
            "Appetizing product imagery, attractive colors and patterns. "
            "One complete flat artwork composition. "
            "Professional illustration and decorative details. "
            "No packaging mockup, no cardboard box, no 3D objects. "
            "No lettering or words; product name will be added separately."
        )

        negative_prompt = (
            "3d box, cardboard mockup, bottle, pouch, "
            "multiple packages, product photography scene, "
            "collage, split layout, blank artwork, "
            "unreadable text, letters, watermark, blurry"
        )


    # 4. Cek reference image
    reference_path = REFERENCE_DIR / selected["reference"]
    use_reference = (
    reference_path.exists()
    and selected["reference"] != "box_tall_blank.png"
)

    uploaded_reference_name = None
    if use_reference:
        uploaded_reference_name = upload_image_to_comfyui(reference_path)

    # 5. Folder output
    output_dir = Path(settings.MEDIA_ROOT) / "generated"
    output_dir.mkdir(parents=True, exist_ok=True)

    generated_images = []
    last_prompt_id = None

    # 6. Generate 4 variasi satu per satu (lebih stabil)
    for _ in range(4):
        workflow = json.loads(json.dumps(base_workflow))  # deep copy

        # Isi prompt
        workflow["3"]["inputs"]["text"] = prompt
        workflow["5"]["inputs"]["text"] = negative_prompt

        # Atur sampler
        workflow["4"]["inputs"]["seed"] = uuid.uuid4().int % (2**63)
        workflow["4"]["inputs"]["steps"] = 30
        workflow["4"]["inputs"]["cfg"] = 7
        workflow["4"]["inputs"]["sampler_name"] = "dpmpp_2m"
        workflow["4"]["inputs"]["scheduler"] = "karras"

        # Generate satu per satu
        workflow["8"]["inputs"]["batch_size"] = 1
        workflow["8"]["inputs"]["width"] = selected["width"]
        workflow["8"]["inputs"]["height"] = selected["height"]

        # Pakai reference image kalau ada
        if use_reference and uploaded_reference_name:
            workflow["10"]["inputs"]["image"] = uploaded_reference_name
            workflow["4"]["inputs"]["latent_image"] = ["11", 0]
            workflow["4"]["inputs"]["denoise"] = selected["denoise"]
        else:
            # fallback text-to-image
            workflow["4"]["inputs"]["latent_image"] = ["8", 0]
            workflow["4"]["inputs"]["denoise"] = 1.0

        # Submit ke ComfyUI
        prompt_id = submit_workflow(workflow)
        last_prompt_id = prompt_id

        # Tunggu selesai
        history = wait_for_history(prompt_id)

        # Ambil hasil
        outputs = history.get("outputs", {})
        images = outputs.get("9", {}).get("images", [])

        if not images:
            continue

        image_info = images[0]
        image_data = download_comfyui_image(image_info)

        output_name = f"kemasan_{uuid.uuid4().hex}.png"
        output_path = output_dir / output_name

        with open(output_path, "wb") as file:
            file.write(image_data)

        # Tambahkan label teks produk (opsional sesuai fungsi kamu)
        
        
        if selected["reference"] == "box_tall_blank.png":
            add_product_label(
                output_path,
                product_name,
                reference_path=reference_path,
                product_image_path=product_image_path
            )
        else:
            add_product_label(output_path, product_name)



        generated_images.append(f"{settings.MEDIA_URL}generated/{output_name}")

    if not generated_images:
        raise RuntimeError(
            "ComfyUI tidak menghasilkan gambar. "
            "Periksa workflow, reference image, dan log ComfyUI."
        )

    return {
        "prompt_id": last_prompt_id,
        "images": generated_images
    }