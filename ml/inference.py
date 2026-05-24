"""
ReconWare — Inference Script (separate from training)
Loads saved models and runs prediction on a single image or binary file.

Usage:
  python ml/inference.py --input sample.exe
  python ml/inference.py --image sample.png
"""
import argparse
import json
import os
import sys
import numpy as np
from pathlib import Path

# Silence TF/Metal info logs (keep errors only)
os.environ.setdefault("TF_CPP_MIN_LOG_LEVEL", "2")

import tensorflow as tf
tf.get_logger().setLevel("ERROR")
import absl.logging
absl.logging.set_verbosity(absl.logging.ERROR)

from PIL import Image

ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(ROOT))

from ml.dataset import IMG_SIZE, binary_to_image

MODELS_DIR = ROOT / "ml" / "models"

MODEL_FILES = {
    "CustomCNN": "CustomCNN.keras",
    "ResNet50": "ResNet50.keras",
    "EfficientNetB0": "EfficientNetB0.keras",
}

# Fallback to .h5 if .keras not found (backward compat)
_H5_FALLBACK = {k: v.replace(".keras", ".h5") for k, v in MODEL_FILES.items()}

_loaded_models: dict = {}


def load_model(model_name: str) -> tf.keras.Model:
    """Lazy-loads and caches a model by name."""
    if model_name not in _loaded_models:
        model_path = MODELS_DIR / MODEL_FILES[model_name]
        # Fallback to .h5 if .keras not found
        if not model_path.exists():
            model_path = MODELS_DIR / _H5_FALLBACK[model_name]
        if not model_path.exists():
            raise FileNotFoundError(f"Model not found: {model_path}. Run ml/train.py first.")
        _loaded_models[model_name] = tf.keras.models.load_model(str(model_path))
        print(f"Loaded {model_name} from {model_path}")
    return _loaded_models[model_name]


def load_all_models() -> dict:
    return {name: load_model(name) for name in MODEL_FILES}


def preprocess_image(image_array: np.ndarray) -> np.ndarray:
    """Normalize uint8 (224,224,3) array to float32 batch tensor."""
    img = image_array.astype(np.float32) / 255.0
    return np.expand_dims(img, axis=0)


def predict_from_image_array(image_array: np.ndarray) -> dict:
    """
    Run all 3 models on a preprocessed image array.
    Returns dict with per-model scores and ensemble verdict.
    """
    models = load_all_models()
    tensor = preprocess_image(image_array)

    scores = {}
    for name, model in models.items():
        prob = float(model.predict(tensor, verbose=0)[0][0])
        scores[name] = round(prob, 4)

    ensemble_score = float(np.mean(list(scores.values())))
    verdict = "malicious" if ensemble_score >= 0.5 else "benign"
    confidence = ensemble_score if verdict == "malicious" else 1 - ensemble_score

    return {
        "verdict": verdict,
        "confidence": round(confidence, 4),
        "ensemble_score": round(ensemble_score, 4),
        "model_scores": {
            "CustomCNN": scores["CustomCNN"],
            "ResNet50": scores["ResNet50"],
            "EfficientNetB0": scores["EfficientNetB0"],
        },
    }


def predict_binary(binary_path: str) -> dict:
    """Convert a raw binary file to image and run inference."""
    image_array = binary_to_image(binary_path)
    result = predict_from_image_array(image_array)
    result["input_type"] = "binary"
    result["input_path"] = str(binary_path)
    return result


def predict_image(image_path: str) -> dict:
    """Load a PNG/image and run inference."""
    img = Image.open(image_path).convert("RGB")
    img = img.resize(IMG_SIZE)
    image_array = np.array(img)
    result = predict_from_image_array(image_array)
    result["input_type"] = "image"
    result["input_path"] = str(image_path)
    return result


def main():
    parser = argparse.ArgumentParser(description="ReconWare inference")
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--input", help="Path to binary file (will be converted to image)")
    group.add_argument("--image", help="Path to PNG image file")
    args = parser.parse_args()

    if args.input:
        result = predict_binary(args.input)
    else:
        result = predict_image(args.image)

    print(json.dumps(result, indent=2))
    verdict = result["verdict"].upper()
    conf = result["confidence"] * 100
    print(f"\n>>> VERDICT: {verdict} ({conf:.1f}% confidence)")


if __name__ == "__main__":
    main()
