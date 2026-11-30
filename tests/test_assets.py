import json
from pathlib import Path

from src.ui import existing_asset


def test_original_power_bi_file_exists_and_has_expected_package_signature():
    pbix = existing_asset("Sales Dashboard Analysis.pbix")

    assert pbix.is_file()
    assert pbix.read_bytes().startswith(b"PK")


def test_power_bi_preview_image_exists():
    screenshot = existing_asset("assets/customer_behavior_dashboard.png")

    assert screenshot.is_file()
    assert screenshot.read_bytes().startswith(b"\x89PNG\r\n\x1a\n")


def test_documentation_includes_interview_guide():
    project_root = Path(__file__).resolve().parents[1]

    assert (project_root / "README.md").is_file()
    assert (project_root / "INTERVIEW_GUIDE.md").is_file()


def test_kmeans_learning_notebook_is_valid_and_present():
    project_root = Path(__file__).resolve().parents[1]
    notebook = project_root / "Customer_Segmentation_KMeans.ipynb"

    content = json.loads(notebook.read_text(encoding="utf-8"))
    assert content["nbformat"] == 4
    assert any("centroids_scaled" in "".join(cell.get("source", [])) for cell in content["cells"])


def test_source_and_documentation_do_not_contain_old_known_credentials():
    project_root = Path(__file__).resolve().parents[1]
    excluded = {".env", ".env.example"}
    for path in [*project_root.glob("*.py"), *project_root.glob("src/*.py"), *project_root.glob("pages/*.py"),
                 project_root / "README.md", project_root / "INTERVIEW_GUIDE.md"]:
        assert path.name not in excluded
        text = path.read_text(encoding="utf-8")
        assert "password =" not in text.lower()
        assert "******" not in text
