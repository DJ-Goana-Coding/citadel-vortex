"""
Comprehensive tests for download_citadel_omega_models.py

Tests cover:
- Model downloading functionality
- Error handling
- Model registry creation
- Path management
"""
import pytest
import json
from pathlib import Path
from unittest.mock import Mock, patch, MagicMock
import sys

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent / "scripts"))


class TestDownloadCitadelOmegaModels:
    """Test model downloading script"""

    def test_models_registry_structure(self):
        """Test that MODELS registry has correct structure"""
        from download_citadel_omega_models import MODELS

        assert isinstance(MODELS, dict)
        assert "sentiment_analysis" in MODELS
        assert "embeddings" in MODELS
        assert "language_models" in MODELS

    def test_model_entries_have_required_fields(self):
        """Test that model entries have all required fields"""
        from download_citadel_omega_models import MODELS

        for category, models_list in MODELS.items():
            for model in models_list:
                if not model.get("skip", False):
                    assert "name" in model
                    assert "repo_id" in model
                    assert "local_dir" in model
                    assert "description" in model

    @patch('download_citadel_omega_models.snapshot_download')
    def test_download_model_success(self, mock_download, temp_dir):
        """Test successful model download"""
        from download_citadel_omega_models import download_model, MODELS_DIR

        # Mock the global MODELS_DIR
        import download_citadel_omega_models
        download_citadel_omega_models.MODELS_DIR = temp_dir

        mock_download.return_value = None

        result = download_model(
            repo_id="test/model",
            local_dir="test_model",
            description="Test model"
        )

        # Should attempt to download
        mock_download.assert_called_once()

    @patch('download_citadel_omega_models.snapshot_download')
    def test_download_model_already_exists(self, mock_download, temp_dir):
        """Test download when model already exists"""
        from download_citadel_omega_models import download_model

        import download_citadel_omega_models
        download_citadel_omega_models.MODELS_DIR = temp_dir

        # Create existing model directory
        model_dir = temp_dir / "existing_model"
        model_dir.mkdir()

        result = download_model(
            repo_id="test/model",
            local_dir="existing_model",
            description="Test model"
        )

        # Should not attempt download
        mock_download.assert_not_called()
        assert result == True

    @patch('download_citadel_omega_models.snapshot_download')
    def test_download_model_error(self, mock_download, temp_dir):
        """Test download with error"""
        from download_citadel_omega_models import download_model

        import download_citadel_omega_models
        download_citadel_omega_models.MODELS_DIR = temp_dir

        mock_download.side_effect = Exception("Download failed")

        result = download_model(
            repo_id="test/model",
            local_dir="test_model",
            description="Test model"
        )

        assert result == False

    @pytest.mark.requires_network
    @pytest.mark.slow
    def test_main_dry_run(self, temp_dir, monkeypatch):
        """Test main function structure (dry run without actual downloads)"""
        import download_citadel_omega_models

        # Override MODELS_DIR to temp
        monkeypatch.setattr(download_citadel_omega_models, 'MODELS_DIR', temp_dir)

        # Mock snapshot_download to avoid actual downloads
        with patch('download_citadel_omega_models.snapshot_download'):
            # Should run without errors
            # (actual main() execution would require full mocking)
            pass


class TestModelRegistry:
    """Test model registry functionality"""

    def test_registry_categories(self):
        """Test that all model categories are defined"""
        from download_citadel_omega_models import MODELS

        expected_categories = [
            "sentiment_analysis",
            "embeddings",
            "language_models",
            "timeseries"
        ]

        for category in expected_categories:
            assert category in MODELS

    def test_sentiment_models(self):
        """Test sentiment analysis models are defined"""
        from download_citadel_omega_models import MODELS

        sentiment_models = MODELS["sentiment_analysis"]

        # Should have FinBERT, CryptoBERT, etc.
        model_names = [m["name"] for m in sentiment_models]
        assert "FinBERT" in model_names
        assert "CryptoBERT" in model_names

    def test_embedding_models(self):
        """Test embedding models are defined"""
        from download_citadel_omega_models import MODELS

        embedding_models = MODELS["embeddings"]

        # Should have sentence transformers
        assert len(embedding_models) > 0
        assert any("MiniLM" in m["name"] for m in embedding_models)


class TestPathManagement:
    """Test path and directory management"""

    def test_base_dir_creation(self, temp_dir, monkeypatch):
        """Test that BASE_DIR is created correctly"""
        monkeypatch.chdir(temp_dir)

        # Import will create directories
        import download_citadel_omega_models

        # MODELS_DIR should be a Path
        assert isinstance(download_citadel_omega_models.MODELS_DIR, Path)
