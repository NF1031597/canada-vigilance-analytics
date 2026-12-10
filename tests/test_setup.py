"""Smoke tests for the initial project setup."""

import importlib
from pathlib import Path

import pytest


@pytest.mark.parametrize(
    "module_name",
    [
        "pandas",
        "numpy",
        "streamlit",
        "plotly",
        "pytest",
    ],
)
def test_required_dependencies_are_available(module_name):
    """Verify that each required dependency can be imported."""
    assert importlib.import_module(module_name) is not None


def test_application_entry_point():
    """Verify that the Streamlit entry point exists and has valid syntax."""
    app_path = Path(__file__).resolve().parents[1] / "app.py"

    assert app_path.is_file()

    source = app_path.read_text(encoding="utf-8")
    compile(source, str(app_path), "exec")
