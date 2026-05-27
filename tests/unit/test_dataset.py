"""Unit tests for ml/dataset.py — data splitting and binary-to-image conversion."""
import os
import tempfile
import numpy as np
import pytest

pytestmark = pytest.mark.unit


class TestSplitDataset:
    """split_dataset: stratified 70/15/15 split."""

    def test_split_proportions(self):
        from ml.dataset import split_dataset

        paths = [f"img_{i}.png" for i in range(1000)]
        labels = [0] * 500 + [1] * 500
        splits = split_dataset(paths, labels)

        assert len(splits["train"][0]) == 700
        assert len(splits["val"][0]) == 150
        assert len(splits["test"][0]) == 150

    def test_stratification(self):
        from ml.dataset import split_dataset

        paths = [f"img_{i}.png" for i in range(1000)]
        labels = [0] * 500 + [1] * 500
        splits = split_dataset(paths, labels)

        # Each split should have roughly equal class distribution
        train_labels = splits["train"][1]
        train_ratio = sum(train_labels) / len(train_labels)
        assert 0.45 <= train_ratio <= 0.55

    def test_no_data_leakage(self):
        from ml.dataset import split_dataset

        paths = [f"img_{i}.png" for i in range(200)]
        labels = [0] * 100 + [1] * 100
        splits = split_dataset(paths, labels)

        train_set = set(splits["train"][0])
        val_set = set(splits["val"][0])
        test_set = set(splits["test"][0])

        assert train_set.isdisjoint(val_set), "Train/val overlap detected"
        assert train_set.isdisjoint(test_set), "Train/test overlap detected"
        assert val_set.isdisjoint(test_set), "Val/test overlap detected"

    def test_all_data_accounted_for(self):
        from ml.dataset import split_dataset

        paths = [f"img_{i}.png" for i in range(100)]
        labels = [0] * 50 + [1] * 50
        splits = split_dataset(paths, labels)

        total = (len(splits["train"][0]) +
                 len(splits["val"][0]) +
                 len(splits["test"][0]))
        assert total == 100


class TestBinaryToImage:
    """binary_to_image: converts raw binary file to (224,224,3) uint8 array."""

    def test_output_shape(self):
        from ml.dataset import binary_to_image

        with tempfile.NamedTemporaryFile(suffix=".bin", delete=False) as f:
            f.write(b"MZ" + os.urandom(1024))
            f.flush()
            result = binary_to_image(f.name)
        os.unlink(f.name)

        assert result.shape == (224, 224, 3)

    def test_output_dtype(self):
        from ml.dataset import binary_to_image

        with tempfile.NamedTemporaryFile(suffix=".bin", delete=False) as f:
            f.write(os.urandom(512))
            f.flush()
            result = binary_to_image(f.name)
        os.unlink(f.name)

        assert result.dtype == np.uint8

    def test_saves_png_when_output_path_given(self):
        from ml.dataset import binary_to_image

        with tempfile.NamedTemporaryFile(suffix=".bin", delete=False) as f:
            f.write(os.urandom(256))
            bin_path = f.name

        with tempfile.NamedTemporaryFile(suffix=".png", delete=False) as out:
            out_path = out.name

        try:
            binary_to_image(bin_path, output_path=out_path)
            assert os.path.exists(out_path)
            assert os.path.getsize(out_path) > 0
        finally:
            os.unlink(bin_path)
            os.unlink(out_path)

    def test_pixel_values_in_range(self):
        from ml.dataset import binary_to_image

        with tempfile.NamedTemporaryFile(suffix=".bin", delete=False) as f:
            f.write(os.urandom(2048))
            f.flush()
            result = binary_to_image(f.name)
        os.unlink(f.name)

        assert result.min() >= 0
        assert result.max() <= 255

    def test_small_file(self):
        from ml.dataset import binary_to_image

        with tempfile.NamedTemporaryFile(suffix=".bin", delete=False) as f:
            f.write(b"\x41\x42")  # 2 bytes
            f.flush()
            result = binary_to_image(f.name)
        os.unlink(f.name)

        assert result.shape == (224, 224, 3)
