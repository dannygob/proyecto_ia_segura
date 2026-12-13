import pandas as pd
import pytest
from fastapi.testclient import TestClient

import app.main as main_module
from app.services.conversions import (
    ConversionError,
    apply_column_conversions,
    convert_currency,
    convert_unit,
)

client = TestClient(main_module.app)


def test_converts_metric_and_imperial_units() -> None:
    assert convert_unit(1, "length", "mi", "km") == pytest.approx(1.609344)
    assert convert_unit(32, "temperature", "F", "C") == pytest.approx(0)
    assert convert_unit(1, "pressure", "atm", "kPa") == pytest.approx(101.325)


def test_rejects_cross_dimension_and_non_finite_unit_values() -> None:
    with pytest.raises(ConversionError, match="Unidad"):
        convert_unit(1, "length", "m", "kg")
    with pytest.raises(ConversionError, match="finito"):
        convert_unit(float("inf"), "length", "m", "ft")


def test_converts_currency_using_manual_or_dated_provider_rates() -> None:
    manual_value, manual_info = convert_currency(10, "EUR", "USD", manual_rate=1.1)
    assert manual_value == pytest.approx(11)
    assert manual_info["source"] == "Tasa introducida manualmente"

    api_value, api_info = convert_currency(
        10,
        "EUR",
        "USD",
        rates={
            "base": "EUR",
            "rates": {"USD": 1.08},
            "updated_at": "2026-12-13",
            "source": "test provider",
        },
    )
    assert api_value == pytest.approx(10.8)
    assert api_info["updated_at"] == "2026-12-13"


def test_applies_column_conversions_and_preserves_nulls() -> None:
    source = pd.DataFrame({"distance": [1.0, None]})
    converted, metadata = apply_column_conversions(
        source,
        {
            "distance": {
                "type": "unit",
                "category": "length",
                "from_unit": "mi",
                "to_unit": "km",
            }
        },
    )

    assert converted["distance"].iloc[0] == pytest.approx(1.609344)
    assert pd.isna(converted["distance"].iloc[1])
    assert metadata["distance"]["from_unit"] == "mi"


def test_rejects_unknown_column_conversion() -> None:
    with pytest.raises(ConversionError, match="no existe"):
        apply_column_conversions(
            pd.DataFrame({"distance": [1.0]}),
            {
                "missing": {
                    "type": "unit",
                    "category": "length",
                    "from_unit": "m",
                    "to_unit": "ft",
                }
            },
        )


def test_conversion_catalog_and_currency_rates_api(monkeypatch) -> None:
    units = client.get("/api/conversions/units")
    assert units.status_code == 200
    assert "temperature" in units.json()["dimensions"]

    monkeypatch.setattr(
        "app.routes.conversions.get_currency_rates",
        lambda base: {
            "base": base,
            "rates": {"EUR": 1.0, "USD": 1.08},
            "updated_at": "2026-12-13",
            "source": "test provider",
        },
    )
    rates = client.get("/api/conversions/currencies/EUR")
    assert rates.status_code == 200
    assert rates.json()["rates"]["USD"] == 1.08


def test_currency_rates_endpoint_rejects_invalid_iso_code() -> None:
    response = client.get("/api/conversions/currencies/EURO")
    assert response.status_code == 422
