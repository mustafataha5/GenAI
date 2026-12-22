"""Check that the template contains the controls used by JavaScript."""
import re
from pathlib import Path


def test_interface(client):
    page = client.get("/")
    assert page.status_code == 200
    assert "Customer feedback (JSON)" in page.text
    ids = re.findall(r'\bid="([^"]+)"', page.text)
    assert len(ids) == len(set(ids))
    script = (Path(client.application.static_folder) / "script.js").read_text()
    required = set(re.findall(r'getElementById\("([^"]+)"\)', script))
    assert required <= set(ids)


def test_static_assets(client):
    assert client.get("/static/style.css").status_code == 200
    assert client.get("/static/script.js").status_code == 200
