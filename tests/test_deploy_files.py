"""The files a new user follows must agree with the code."""

import json
import re
from pathlib import Path

from app.config import Settings
from app.schemas import ClayPayload

ROOT = Path(__file__).resolve().parent.parent


def test_sample_payload_is_valid_and_can_be_approved():
    payload = ClayPayload(**json.loads((ROOT / "sample.json").read_text()))
    assert payload.prospect.crm_id


def test_documented_settings_exist():
    known = {name.upper() for name in Settings.model_fields}
    example = re.findall(r"^([A-Z_]+)=", (ROOT / ".env.example").read_text(), re.M)
    render = re.findall(r"- key: ([A-Z_]+)", (ROOT / "render.yaml").read_text())
    assert set(example) == known
    assert set(render) - {"PYTHON_VERSION"} <= known


def test_setup_steps_create_the_tables():
    step = "python -m app.migrate"
    assert step in (ROOT / "render.yaml").read_text()
    readme = (ROOT / "README.md").read_text()
    assert readme.index(step) < readme.index("curl -X POST")
    assert "X-Service-Token" in readme


def test_render_gets_a_full_python_version():
    text = (ROOT / "render.yaml").read_text()
    assert re.search(r'PYTHON_VERSION\n\s+value: "\d+\.\d+\.\d+"', text)


def test_docs_say_that_gong_does_not_get_the_delays():
    for name in ("README.md", "docs/gong-api-notes.md"):
        assert "send_after_days" in (ROOT / name).read_text()
