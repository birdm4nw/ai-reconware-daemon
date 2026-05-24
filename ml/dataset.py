"""
Data loading, splitting, and augmentation for MalDeb dataset.
Binary files are visualized as grayscale PNG images (byte-to-pixel technique).
Split: 70% train / 15% validation / 15% test — stratified.
"""
import os
import numpy as np
from pathlib import Path
from sklearn.model_selection import train_test_split
import tensorflow as tf
from tensorflow.keras.preprocessing.image import ImageDataGenerator

IMG_SIZE = (224, 224)
BATCH_SIZE = 32
SEED = 42

CLASS_NAMES = ["Benign", "Malicious"]
CLASS_MAP = {"Benign": 0, "Malicious": 1}


def collect_paths_and_labels(dataset_dir: str) -> tuple[list, list]:
    """Return parallel lists of image paths and integer labels."""
    paths, labels = [], []
    dataset_dir = Path(dataset_dir)
    for class_name, label in CLASS_MAP.items():
        class_dir = dataset_dir / class_name
        for img_path in class_dir.glob("*.png"):
            paths.append(str(img_path))
            labels.append(label)
    return paths, labels


def split_dataset(paths: list, labels: list) -> dict:
    """Stratified 70-15-15 split."""
    X_train, X_temp, y_train, y_temp = train_test_split(
        paths, labels, test_size=0.30, stratify=labels, random_state=SEED
    )
    X_val, X_test, y_val, y_test = train_test_split(
        X_temp, y_temp, test_size=0.50, stratify=y_temp, random_state=SEED
    )
    return {
        "train": (X_train, y_train),
        "val": (X_val, y_val),
        "test": (X_test, y_test),
    }


def _load_image(path: str, label: int):
    img = tf.io.read_file(path)
    img = tf.image.decode_png(img, channels=3)
    img = tf.image.resize(img, IMG_SIZE)
    img = tf.cast(img, tf.float32) / 255.0
    return img, label


def _augment(img, label):
    img = tf.image.random_flip_left_right(img)
    img = tf.image.random_flip_up_down(img)
    img = tf.image.random_brightness(img, 0.1)
    img = tf.clip_by_value(img, 0.0, 1.0)
    return img, label


def build_tf_dataset(paths: list, labels: list, training: bool = False) -> tf.data.Dataset:
    ds = tf.data.Dataset.from_tensor_slices((paths, labels))
    ds = ds.map(_load_image, num_parallel_calls=tf.data.AUTOTUNE)
    if training:
        ds = ds.map(_augment, num_parallel_calls=tf.data.AUTOTUNE)
        ds = ds.shuffle(buffer_size=2048, seed=SEED)
    ds = ds.batch(BATCH_SIZE).prefetch(tf.data.AUTOTUNE)
    return ds


def get_datasets(dataset_dir: str) -> tuple[tf.data.Dataset, tf.data.Dataset, tf.data.Dataset, dict]:
    """
    Returns (train_ds, val_ds, test_ds, split_info).
    split_info contains sizes and class distribution.
    """
    paths, labels = collect_paths_and_labels(dataset_dir)
    splits = split_dataset(paths, labels)

    train_ds = build_tf_dataset(*splits["train"], training=True)
    val_ds = build_tf_dataset(*splits["val"], training=False)
    test_ds = build_tf_dataset(*splits["test"], training=False)

    split_info = {
        "train_size": len(splits["train"][0]),
        "val_size": len(splits["val"][0]),
        "test_size": len(splits["test"][0]),
        "train_benign": splits["train"][1].count(0),
        "train_malicious": splits["train"][1].count(1),
        "val_benign": splits["val"][1].count(0),
        "val_malicious": splits["val"][1].count(1),
        "test_benign": splits["test"][1].count(0),
        "test_malicious": splits["test"][1].count(1),
    }
    return train_ds, val_ds, test_ds, split_info


def binary_to_image(binary_path: str, output_path: str = None) -> np.ndarray:
    """
    Convert a raw binary file to a grayscale PNG (byte-to-pixel technique).
    Each byte becomes a pixel value. Image is square-padded.
    Returns numpy array of shape (224, 224, 3).
    """
    with open(binary_path, "rb") as f:
        byte_data = np.frombuffer(f.read(), dtype=np.uint8)

    size = int(np.ceil(np.sqrt(len(byte_data))))
    padded = np.zeros(size * size, dtype=np.uint8)
    padded[: len(byte_data)] = byte_data
    img_gray = padded.reshape(size, size)

    img_rgb = np.stack([img_gray, img_gray, img_gray], axis=-1)
    img_resized = tf.image.resize(img_rgb[np.newaxis], IMG_SIZE).numpy()[0].astype(np.uint8)

    if output_path:
        from PIL import Image
        Image.fromarray(img_resized).save(output_path)

    return img_resized
