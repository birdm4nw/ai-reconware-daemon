"""
ReconWare — Hyperparameter Tuning (CustomCNN)
Uses Keras Tuner RandomSearch to find optimal hyperparameters.

Tuned hyperparameters:
  - Number of convolutional filters per block
  - Dense layer units
  - Dropout rate
  - Learning rate

Run: python ml/tuning.py --dataset ./maldeb-dataset --max-trials 10
"""
import argparse
import json
import os
import sys
from pathlib import Path

os.environ.setdefault("TF_CPP_MIN_LOG_LEVEL", "2")

import tensorflow as tf
tf.get_logger().setLevel("ERROR")

from tensorflow.keras import layers, models, optimizers, callbacks
import keras_tuner as kt

ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(ROOT))

from ml.dataset import get_datasets, IMG_SIZE

RESULTS_DIR = ROOT / "ml" / "results"
TUNING_DIR = ROOT / "ml" / "tuning_results"
RESULTS_DIR.mkdir(exist_ok=True)
TUNING_DIR.mkdir(exist_ok=True)


def build_tunable_cnn(hp):
    """CustomCNN with tunable hyperparameters."""
    model = models.Sequential(name="CustomCNN_Tuned")
    model.add(layers.Input(shape=(224, 224, 3)))

    # Tunable: number of filters per convolutional block
    for i, default_filters in enumerate([32, 64, 128, 256]):
        filters = hp.Choice(
            f"filters_block_{i+1}",
            values=[default_filters // 2, default_filters, default_filters * 2],
        )
        model.add(layers.Conv2D(filters, 3, activation="relu", padding="same"))
        model.add(layers.BatchNormalization())
        if i < 3:
            model.add(layers.MaxPooling2D(2))
        else:
            model.add(layers.GlobalAveragePooling2D())

    # Tunable: dense layer units
    dense_units = hp.Choice("dense_units", values=[128, 256, 512])
    model.add(layers.Dense(dense_units, activation="relu"))

    # Tunable: dropout rate
    dropout_rate = hp.Choice("dropout_rate", values=[0.3, 0.4, 0.5, 0.6])
    model.add(layers.Dropout(dropout_rate))

    model.add(layers.Dense(1, activation="sigmoid"))

    # Tunable: learning rate
    learning_rate = hp.Choice("learning_rate", values=[1e-2, 1e-3, 1e-4])

    model.compile(
        optimizer=optimizers.Adam(learning_rate),
        loss="binary_crossentropy",
        metrics=["accuracy"],
    )
    return model


def main():
    parser = argparse.ArgumentParser(description="Hyperparameter tuning for CustomCNN")
    parser.add_argument("--dataset", default="./maldeb-dataset")
    parser.add_argument("--max-trials", type=int, default=10,
                        help="Number of hyperparameter combinations to try")
    parser.add_argument("--epochs", type=int, default=15,
                        help="Max epochs per trial")
    args = parser.parse_args()

    print(f"GPU available: {tf.config.list_physical_devices('GPU')}")

    train_ds, val_ds, test_ds, split_info = get_datasets(args.dataset)
    print(f"Train: {split_info['train_size']} | Val: {split_info['val_size']} | Test: {split_info['test_size']}")

    # --- RandomSearch tuner ---
    tuner = kt.RandomSearch(
        hypermodel=build_tunable_cnn,
        objective="val_accuracy",
        max_trials=args.max_trials,
        executions_per_trial=1,
        directory=str(TUNING_DIR),
        project_name="custom_cnn_tuning",
        overwrite=True,
    )

    tuner.search_space_summary()

    tuner.search(
        train_ds,
        validation_data=val_ds,
        epochs=args.epochs,
        callbacks=[
            callbacks.EarlyStopping(
                monitor="val_loss", patience=4, restore_best_weights=True,
            ),
            callbacks.ReduceLROnPlateau(
                monitor="val_loss", factor=0.5, patience=2, min_lr=1e-6,
            ),
        ],
        verbose=1,
    )

    # --- Results ---
    print(f"\n{'='*60}")
    print("TUNING RESULTS")
    print('='*60)

    tuner.results_summary(num_trials=5)

    best_hp = tuner.get_best_hyperparameters(1)[0]
    best_values = best_hp.values
    print(f"\nBest hyperparameters found:")
    for k, v in best_values.items():
        print(f"  {k}: {v}")

    # Evaluate best model on test set
    best_model = tuner.get_best_models(1)[0]
    print(f"\nEvaluating best model on test set...")
    test_loss, test_acc = best_model.evaluate(test_ds, verbose=0)
    print(f"  Test accuracy:  {test_acc:.4f}")
    print(f"  Test loss:      {test_loss:.4f}")

    # Save results
    tuning_report = {
        "best_hyperparameters": best_values,
        "test_accuracy": round(float(test_acc), 4),
        "test_loss": round(float(test_loss), 4),
        "max_trials": args.max_trials,
        "epochs_per_trial": args.epochs,
        "all_trials": [],
    }

    for trial in tuner.oracle.get_best_trials(args.max_trials):
        tuning_report["all_trials"].append({
            "trial_id": trial.trial_id,
            "hyperparameters": trial.hyperparameters.values,
            "val_accuracy": round(float(trial.score), 4),
        })

    report_path = RESULTS_DIR / "tuning_report.json"
    with open(report_path, "w") as f:
        json.dump(tuning_report, f, indent=2)
    print(f"\nTuning report saved → {report_path}")


if __name__ == "__main__":
    main()
