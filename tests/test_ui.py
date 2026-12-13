from fastapi.testclient import TestClient

import app.main as main_module
from app.i18n.catalog import CATALOGS, get_algorithm_copy, get_parameter_copy
from app.ml.registry import ALGORITHM_CATALOG


client = TestClient(main_module.app)


def test_ui_renders_spanish_ltr_by_default() -> None:
    response = client.get("/ui/")

    assert response.status_code == 200
    assert 'lang="es"' in response.text
    assert 'dir="ltr"' in response.text
    assert "Importar datos" in response.text
    assert "DummyRegressor" in response.text
    assert "MLPRegressor" in response.text
    # Ensure no inline <script> blocks violate CSP script-src 'self'
    assert "<script>" not in response.text


def test_ui_renders_arabic_rtl_and_cookie() -> None:
    response = client.post("/ui/locale", data={"locale": "ar"}, follow_redirects=False)

    assert response.status_code == 303
    assert response.cookies.get("locale") == "ar"

    client.cookies.set("locale", "ar")
    localized = client.get("/ui/")
    assert 'lang="ar"' in localized.text
    assert 'dir="rtl"' in localized.text


def test_ui_renders_japanese() -> None:
    client.cookies.clear()
    client.cookies.set("locale", "ja")
    localized = client.get("/ui/")

    assert localized.status_code == 200
    assert 'lang="ja"' in localized.text
    assert 'aria-label="メインセクション"' in localized.text
    assert "400 行" in localized.text
    assert "説明変数を使わず" in localized.text
    assert "Predice una constante" not in localized.text
    assert "学習データの目的変数" in localized.text
    assert "安全なAI" in localized.text


def test_locale_catalogs_have_the_same_translation_keys() -> None:
    expected = set(CATALOGS["es"])
    assert set(CATALOGS["en"]) == expected
    assert set(CATALOGS["ar"]) == expected
    assert set(CATALOGS["ja"]) == expected


def test_model_explanations_and_parameter_help_are_localized() -> None:
    for locale in ("en", "ar", "ja"):
        for algorithm in ALGORITHM_CATALOG:
            assert get_algorithm_copy(locale, algorithm["id"])
            for parameter in algorithm["parameters"]:
                assert get_parameter_copy(locale, parameter["name"])


def test_display_preferences_and_converter_are_localized() -> None:
    client.cookies.clear()
    response = client.get("/ui/")

    assert response.status_code == 200
    assert "Oscuro" in response.text
    assert "Apto para daltonismo" in response.text
    assert "Conversor de unidades y divisas" in response.text
    assert "Magnitud" in response.text

    client.cookies.set("locale", "en")
    localized = client.get("/ui/")
    assert "Dark" in localized.text
    assert "Color-vision friendly" in localized.text
    assert "Unit and currency converter" in localized.text
    assert 'aria-label="Main sections"' in localized.text
    assert "Predicts the training-target mean or median" in localized.text
    assert "Choose the training-target mean or median" in localized.text
    assert "Development · 5-fold CV" in localized.text
    assert "Polynomial + Ridge (degree 2–4)" in localized.text


def test_model_catalog_is_split_into_accessible_family_tabs() -> None:
    client.cookies.clear()
    response = client.get("/ui/")

    assert response.status_code == 200
    assert 'role="tablist" aria-label="Familia"' in response.text
    for family in ("linear", "trees", "scaled", "extensions"):
        assert f'data-algo-family-tab="{family}"' in response.text
        assert f'data-algo-family-panel="{family}"' in response.text
    assert 'data-algo-info="polynomial_ridge"' in response.text
    assert 'data-algo-info="log_target_ridge"' in response.text


def test_static_css_and_js_are_served() -> None:
    css = client.get("/static/app.css")
    js = client.get("/static/app.js")
    conversion_js = client.get("/static/conversions.js")
    assert css.status_code == 200
    assert ":root" in css.text
    assert js.status_code == 200
    assert "syncAuthenticationStatus" in js.text
    assert conversion_js.status_code == 200
    assert "collectImportConversions" in conversion_js.text
