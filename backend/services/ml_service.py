"""
ML Service — loads trained models and runs inference.
Wraps ml/inference.py logic for use inside Flask app.
"""
import hashlib
import io
import os
import sys
import tempfile
import numpy as np
from pathlib import Path
from PIL import Image

ROOT = Path(__file__).parent.parent.parent
sys.path.insert(0, str(ROOT))

from ml.inference import predict_from_image_array, load_all_models
from ml.dataset import binary_to_image, IMG_SIZE

_models_loaded = False

VISUALIZATIONS_DIR = ROOT / "uploads" / "visualizations"
VISUALIZATIONS_DIR.mkdir(parents=True, exist_ok=True)


def ensure_models_loaded():
    global _models_loaded
    if not _models_loaded:
        load_all_models()
        _models_loaded = True


def analyze_binary_bytes(file_bytes: bytes, sha256: str = None) -> dict:
    """
    Run ML inference on raw binary bytes.
    Converts bytes → grayscale image → inference.
    Saves the visualization PNG alongside.
    Returns structured result dict.
    """
    ensure_models_loaded()

    if not sha256:
        sha256 = hashlib.sha256(file_bytes).hexdigest()

    with tempfile.NamedTemporaryFile(suffix=".bin", delete=False) as tmp:
        tmp.write(file_bytes)
        tmp_path = tmp.name

    try:
        # Convert and save visualization
        viz_path = VISUALIZATIONS_DIR / f"{sha256}.png"
        image_array = binary_to_image(tmp_path, output_path=str(viz_path))
        result = predict_from_image_array(image_array)
    finally:
        os.unlink(tmp_path)

    result["visualization_path"] = f"/uploads/visualizations/{sha256}.png"
    return result


def analyze_image_bytes(image_bytes: bytes) -> dict:
    """
    Diagnostic helper — run ML inference on a pre-rendered PNG/JPEG.
    Skips the binary → image conversion step entirely; the image is fed straight
    to the 3-model ensemble after resizing to 224×224.

    Use this to validate the models against the original MalDeb dataset images
    (which are already grayscale 256×256 PNGs) — i.e. an in-distribution check.

    Returns the same dict shape as analyze_binary_bytes (minus visualization_path).
    """
    ensure_models_loaded()

    img = Image.open(io.BytesIO(image_bytes)).convert("RGB")
    img = img.resize(IMG_SIZE)
    image_array = np.array(img, dtype=np.uint8)
    return predict_from_image_array(image_array)
