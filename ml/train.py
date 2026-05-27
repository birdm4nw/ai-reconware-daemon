"""
ReconWare — Model Training Script
Trains 3 models on MalDeb dataset and saves them to ml/models/.

Models:
  1. CustomCNN    — built from scratch
  2. ResNet50     — transfer learning (ImageNet)
  3. EfficientNetB0 — transfer learning (ImageNet)

Run: python ml/train.py --dataset ./maldeb-dataset --epochs 20
"""
import argparse
import json
import os
import sys
import numpy as np
from pathlib import Path

import tensorflow as tf
from tensorflow.keras import layers, models, optimizers, callbacks
from tensorflow.keras.applications import ResNet50, EfficientNetB0
import keras_tuner as kt

ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(ROOT))

from ml.dataset import get_datasets, IMG_SIZE
from ml.metrics import (
    compute_metrics, save_metrics,
    plot_confusion_matrix, plot_training_history,
    print_classification_report,
)

MODELS_DIR = ROOT / "ml" / "models"
RESULTS_DIR = ROOT / "ml" / "results"
MODELS_DIR.mkdir(exist_ok=True)
RESULTS_DIR.mkdir(exist_ok=True)


# ---------------------------------------------------------------------------
# Model definitions
# ---------------------------------------------------------------------------

def build_custom_cnn(input_shape=(224, 224, 3)) -> tf.keras.Model:
    model = models.Sequential([
        layers.Input(shape=input_shape),
        layers.Conv2D(32, 3, activation="relu", padding="same"),
        layers.BatchNormalization(),
        layers.MaxPooling2D(2),

        layers.Conv2D(64, 3, activation="relu", padding="same"),
        layers.BatchNormalization(),
        layers.MaxPooling2D(2),

        layers.Conv2D(128, 3, activation="relu", padding="same"),
        layers.BatchNormalization(),
        layers.MaxPooling2D(2),

        layers.Conv2D(256, 3, activation="relu", padding="same"),
        layers.BatchNormalization(),
        layers.GlobalAveragePooling2D(),

        layers.Dense(256, activation="relu"),
        layers.Dropout(0.5),
        layers.Dense(1, activation="sigmoid"),
    ], name="CustomCNN")
    return model


def build_resnet50(input_shape=(224, 224, 3)) -> tf.keras.Model:
    base = ResNet50(weights="imagenet", include_top=False, input_shape=input_shape)
    base.trainable = False  # freeze for initial training
    model = models.Sequential([
        base,
        layers.GlobalAveragePooling2D(),
        layers.Dense(256, activation="relu"),
        layers.Dropout(0.4),
        layers.Dense(1, activation="sigmoid"),
    ], name="ResNet50")
    return model


def build_efficientnet(input_shape=(224, 224, 3)) -> tf.keras.Model:
    base = EfficientNetB0(weights="imagenet", include_top=False, input_shape=input_shape)
    base.trainable = False
    model = models.Sequential([
        # EfficientNet expects [0, 255] and applies its own normalization;
        # our pipeline outputs [0, 1], so we rescale back before the base.
        layers.Rescaling(255.0, input_shape=input_shape),
        base,
        layers.GlobalAveragePooling2D(),
        layers.Dense(256, activation="relu"),
        layers.Dropout(0.5),
        layers.Dense(1, activation="sigmoid"),
    ], name="EfficientNetB0")
    return model


# ---------------------------------------------------------------------------
# Hyperparameter tuning (CustomCNN)
# ---------------------------------------------------------------------------

def build_tunable_cnn(hp):
    """CustomCNN with tunable hyperparameters for Keras Tuner."""
    model = models.Sequential(name="CustomCNN_Tuned")
    model.add(layers.Input(shape=(224, 224, 3)))

    for i, default in enumerate([32, 64, 128, 256]):
        filters = hp.Choice(f"filters_b{i+1}", [default // 2, default, default * 2])
        model.add(layers.Conv2D(filters, 3, activation="relu", padding="same"))
        model.add(layers.BatchNormalization())
        model.add(layers.MaxPooling2D(2) if i < 3 else layers.GlobalAveragePooling2D())

    model.add(layers.Dense(hp.Choice("dense_units", [128, 256, 512]), activation="relu"))
    model.add(layers.Dropout(hp.Choice("dropout", [0.3, 0.4, 0.5, 0.6])))
    model.add(layers.Dense(1, activation="sigmoid"))

    model.compile(
        optimizer=optimizers.Adam(hp.Choice("lr", [1e-2, 1e-3, 1e-4])),
        loss="binary_crossentropy",
        metrics=["accuracy"],
    )
    return model


def run_tuning(train_ds, val_ds, test_ds, max_trials=10, epochs=15):
    """Run RandomSearch and return best hyperparameters."""
    tuner = kt.RandomSearch(
        build_tunable_cnn,
        objective="val_accuracy",
        max_trials=max_trials,
        executions_per_trial=1,
        directory=str(RESULTS_DIR / "tuning"),
        project_name="custom_cnn",
        overwrite=True,
    )

    tuner.search(
        train_ds, validation_data=val_ds, epochs=epochs,
        callbacks=[
            callbacks.EarlyStopping(monitor="val_loss", patience=4, restore_best_weights=True),
        ],
        verbose=1,
    )

    best_hp = tuner.get_best_hyperparameters(1)[0].values
    best_model = tuner.get_best_models(1)[0]
    _, test_acc = best_model.evaluate(test_ds, verbose=0)

    print(f"\n{'='*60}")
    print("TUNING RESULTS — Best hyperparameters:")
    for k, v in best_hp.items():
        print(f"  {k}: {v}")
    print(f"  test_accuracy: {test_acc:.4f}")

    report = {"best_hyperparameters": best_hp, "test_accuracy": round(test_acc, 4)}
    with open(RESULTS_DIR / "tuning_report.json", "w") as f:
        json.dump(report, f, indent=2)
    print(f"Tuning report saved → {RESULTS_DIR / 'tuning_report.json'}")

    return best_hp


# ---------------------------------------------------------------------------
# Training loop
# ---------------------------------------------------------------------------

def get_callbacks(model_name: str) -> list:
    return [
        callbacks.EarlyStopping(
            monitor="val_loss", patience=5, restore_best_weights=True, verbose=1
        ),
        callbacks.ReduceLROnPlateau(
            monitor="val_loss", factor=0.5, patience=3, min_lr=1e-6, verbose=1
        ),
        callbacks.ModelCheckpoint(
            filepath=str(MODELS_DIR / f"{model_name}_best.keras"),
            monitor="val_accuracy",
            save_best_only=True,
            verbose=1,
        ),
    ]


def train_model(
    model: tf.keras.Model,
    train_ds: tf.data.Dataset,
    val_ds: tf.data.Dataset,
    epochs: int,
    fine_tune_epochs: int = 5,
) -> tf.keras.callbacks.History:
    model.compile(
        optimizer=optimizers.Adam(1e-3),
        loss="binary_crossentropy",
        metrics=["accuracy"],
    )
    print(f"\n{'='*60}")
    print(f"Training {model.name} — Phase 1 (frozen base)")
    print('='*60)
    history = model.fit(
        train_ds,
        validation_data=val_ds,
        epochs=epochs,
        callbacks=get_callbacks(model.name),
        verbose=1,
    )

    # Fine-tune: unfreeze top layers for transfer learning models
    if model.name in ("ResNet50", "EfficientNetB0"):
        print(f"\nFine-tuning {model.name} — Phase 2 (unfreezing top layers)")
        # Find the base model (skip Rescaling / non-model layers)
        base = None
        for layer in model.layers:
            if hasattr(layer, 'layers') and len(layer.layers) > 1:
                base = layer
                break
        if base is None:
            print("  WARNING: could not locate base model for fine-tuning, skipping.")
            return history
        base.trainable = True
        # Only unfreeze top 20 layers
        for layer in base.layers[:-20]:
            layer.trainable = False

        model.compile(
            optimizer=optimizers.Adam(1e-5),
            loss="binary_crossentropy",
            metrics=["accuracy"],
        )
        ft_history = model.fit(
            train_ds,
            validation_data=val_ds,
            epochs=fine_tune_epochs,
            callbacks=get_callbacks(model.name),
            verbose=1,
        )
        # Merge histories
        for k in history.history:
            history.history[k].extend(ft_history.history.get(k, []))

    return history


def evaluate_model(
    model: tf.keras.Model,
    test_ds: tf.data.Dataset,
) -> tuple[np.ndarray, np.ndarray]:
    """Returns (y_true, y_pred_proba)."""
    y_true, y_pred = [], []
    for images, labels in test_ds:
        preds = model.predict(images, verbose=0).flatten()
        y_pred.extend(preds)
        y_true.extend(labels.numpy())
    return np.array(y_true), np.array(y_pred)


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(description="Train ReconWare malware classification models")
    parser.add_argument("--dataset", default="./maldeb-dataset", help="Path to MalDeb dataset")
    parser.add_argument("--epochs", type=int, default=20, help="Max training epochs")
    parser.add_argument("--fine-tune-epochs", type=int, default=5, help="Fine-tuning epochs")
    parser.add_argument("--models", nargs="+", default=["cnn", "resnet50", "efficientnet"],
                        choices=["cnn", "resnet50", "efficientnet"])
    parser.add_argument("--tune", action="store_true",
                        help="Run hyperparameter tuning on CustomCNN before training")
    parser.add_argument("--tune-trials", type=int, default=10,
                        help="Number of tuning trials (default: 10)")
    args = parser.parse_args()

    print(f"GPU available: {tf.config.list_physical_devices('GPU')}")
    print(f"Loading dataset from: {args.dataset}")

    train_ds, val_ds, test_ds, split_info = get_datasets(args.dataset)
    print(f"\nDataset split:")
    print(f"  Train:      {split_info['train_size']:,} ({split_info['train_benign']:,} benign / {split_info['train_malicious']:,} malicious)")
    print(f"  Validation: {split_info['val_size']:,} ({split_info['val_benign']:,} / {split_info['val_malicious']:,})")
    print(f"  Test:       {split_info['test_size']:,} ({split_info['test_benign']:,} / {split_info['test_malicious']:,})")

    model_builders = {
        "cnn": build_custom_cnn,
        "resnet50": build_resnet50,
        "efficientnet": build_efficientnet,
    }

    # Optional: hyperparameter tuning for CustomCNN
    if args.tune:
        print(f"\n{'='*60}")
        print(f"HYPERPARAMETER TUNING — {args.tune_trials} trials")
        print('='*60)
        run_tuning(train_ds, val_ds, test_ds, max_trials=args.tune_trials, epochs=args.epochs)

    all_metrics = {}

    for model_key in args.models:
        model = model_builders[model_key]()
        model.summary()

        history = train_model(model, train_ds, val_ds, args.epochs, args.fine_tune_epochs)

        # Save final model (native .keras format)
        save_path = MODELS_DIR / f"{model.name}.keras"
        model.save(str(save_path))
        print(f"Model saved → {save_path}")

        # Evaluate on test set
        y_true, y_pred = evaluate_model(model, test_ds)
        metrics = compute_metrics(y_true, y_pred)
        all_metrics[model.name] = metrics

        print_classification_report(y_true, y_pred, model.name)
        save_metrics(metrics, str(RESULTS_DIR / f"{model.name}_metrics.json"))
        plot_confusion_matrix(y_true, y_pred, model.name,
                              str(RESULTS_DIR / f"{model.name}_confusion.png"))
        plot_training_history(history, model.name,
                              str(RESULTS_DIR / f"{model.name}_history.png"))

    # Save split info
    with open(RESULTS_DIR / "split_info.json", "w") as f:
        json.dump(split_info, f, indent=2)

    # Summary comparison
    print(f"\n{'='*60}")
    print("Model Comparison Summary")
    print('='*60)
    print(f"{'Model':<20} {'Accuracy':>10} {'Precision':>10} {'Recall':>10} {'F1':>8} {'AUC-ROC':>8}")
    for name, m in all_metrics.items():
        print(f"{name:<20} {m['accuracy']:>10.4f} {m['precision']:>10.4f} "
              f"{m['recall']:>10.4f} {m['f1']:>8.4f} {m['auc_roc']:>8.4f}")

    with open(RESULTS_DIR / "all_metrics.json", "w") as f:
        json.dump(all_metrics, f, indent=2)
    print(f"\nAll metrics saved → {RESULTS_DIR / 'all_metrics.json'}")


if __name__ == "__main__":
    main()
