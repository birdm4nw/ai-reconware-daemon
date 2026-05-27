"""Unit tests for ml/inference.py — preprocessing and ensemble prediction."""
import numpy as np
import pytest
from unittest.mock import patch, MagicMock

pytestmark = pytest.mark.unit


class TestPreprocessImage:
    """preprocess_image: normalize uint8 array to float32 batch tensor."""

    def test_output_shape(self):
        from ml.inference import preprocess_image
        img = np.random.randint(0, 255, (224, 224, 3), dtype=np.uint8)
        result = preprocess_image(img)
        assert result.shape == (1, 224, 224, 3)

    def test_output_dtype(self):
        from ml.inference import preprocess_image
        img = np.random.randint(0, 255, (224, 224, 3), dtype=np.uint8)
        result = preprocess_image(img)
        assert result.dtype == np.float32

    def test_normalization_range(self):
        from ml.inference import preprocess_image
        img = np.full((224, 224, 3), 255, dtype=np.uint8)
        result = preprocess_image(img)
        assert result.max() <= 1.0
        assert result.min() >= 0.0

    def test_zero_image(self):
        from ml.inference import preprocess_image
        img = np.zeros((224, 224, 3), dtype=np.uint8)
        result = preprocess_image(img)
        assert result.max() == 0.0


class TestPredictFromImageArray:
    """predict_from_image_array: mocked 3-model ensemble prediction."""

    @patch("ml.inference.load_all_models")
    def test_malicious_verdict(self, mock_load):
        from ml.inference import predict_from_image_array

        # All models predict high malicious probability
        mock_models = {}
        for name in ["CustomCNN", "ResNet50", "EfficientNetB0"]:
            m = MagicMock()
            m.predict.return_value = np.array([[0.95]])
            mock_models[name] = m
        mock_load.return_value = mock_models

        img = np.random.randint(0, 255, (224, 224, 3), dtype=np.uint8)
        result = predict_from_image_array(img)

        assert result["verdict"] == "malicious"
        assert result["confidence"] > 0.9
        assert result["ensemble_score"] >= 0.5
        assert "model_scores" in result
        assert set(result["model_scores"].keys()) == {"CustomCNN", "ResNet50", "EfficientNetB0"}

    @patch("ml.inference.load_all_models")
    def test_benign_verdict(self, mock_load):
        from ml.inference import predict_from_image_array

        mock_models = {}
        for name in ["CustomCNN", "ResNet50", "EfficientNetB0"]:
            m = MagicMock()
            m.predict.return_value = np.array([[0.1]])
            mock_models[name] = m
        mock_load.return_value = mock_models

        img = np.random.randint(0, 255, (224, 224, 3), dtype=np.uint8)
        result = predict_from_image_array(img)

        assert result["verdict"] == "benign"
        assert result["confidence"] > 0.8

    @patch("ml.inference.load_all_models")
    def test_ensemble_averaging(self, mock_load):
        from ml.inference import predict_from_image_array

        scores = {"CustomCNN": 0.8, "ResNet50": 0.6, "EfficientNetB0": 0.7}
        mock_models = {}
        for name, score in scores.items():
            m = MagicMock()
            m.predict.return_value = np.array([[score]])
            mock_models[name] = m
        mock_load.return_value = mock_models

        img = np.random.randint(0, 255, (224, 224, 3), dtype=np.uint8)
        result = predict_from_image_array(img)

        expected_ensemble = round(np.mean([0.8, 0.6, 0.7]), 4)
        assert result["ensemble_score"] == expected_ensemble

    @patch("ml.inference.load_all_models")
    def test_boundary_score_at_0_5(self, mock_load):
        from ml.inference import predict_from_image_array

        mock_models = {}
        for name in ["CustomCNN", "ResNet50", "EfficientNetB0"]:
            m = MagicMock()
            m.predict.return_value = np.array([[0.5]])
            mock_models[name] = m
        mock_load.return_value = mock_models

        img = np.random.randint(0, 255, (224, 224, 3), dtype=np.uint8)
        result = predict_from_image_array(img)

        # ensemble = 0.5 => malicious (>= 0.5)
        assert result["verdict"] == "malicious"
        assert result["confidence"] == 0.5

    @patch("ml.inference.load_all_models")
    def test_result_structure(self, mock_load):
        from ml.inference import predict_from_image_array

        mock_models = {}
        for name in ["CustomCNN", "ResNet50", "EfficientNetB0"]:
            m = MagicMock()
            m.predict.return_value = np.array([[0.3]])
            mock_models[name] = m
        mock_load.return_value = mock_models

        img = np.random.randint(0, 255, (224, 224, 3), dtype=np.uint8)
        result = predict_from_image_array(img)

        required_keys = {"verdict", "confidence", "ensemble_score", "model_scores"}
        assert required_keys == set(result.keys())
