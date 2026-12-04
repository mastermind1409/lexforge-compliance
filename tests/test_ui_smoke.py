"""Smoke tests verifying all 10 UI modules and app entry point import cleanly."""

import importlib


UI_MODULES = [
    "ui.theme",
    "ui.components.proof_card",
    "ui.pages.landing",
    "ui.pages.login",
    "ui.pages.dashboard",
    "ui.pages.product_form",
    "ui.pages.research",
    "ui.pages.conflict_matrix",
    "ui.pages.risk",
    "ui.pages.solutions",
    "ui.pages.simulator",
    "ui.pages.report",
    "app",
]


def test_all_ui_modules_import_cleanly() -> None:
    for mod_name in UI_MODULES:
        mod = importlib.import_module(mod_name)
        assert mod is not None


def test_fastapi_home_route() -> None:
    app_mod = importlib.import_module("app")
    assert app_mod.home() == {"message": "LexForge is running successfully!"}
