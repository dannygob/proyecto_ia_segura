from __future__ import annotations

import json
import math
import re
import threading
import time
from typing import Any
from urllib.error import URLError
from urllib.request import urlopen

import pandas as pd


class ConversionError(ValueError):
    pass


class CurrencyRateError(RuntimeError):
    pass


def _unit(
    code: str,
    system: str,
    factor: float,
    offset: float = 0.0,
) -> dict[str, Any]:
    return {
        "code": code,
        "system": system,
        "factor": factor,
        "offset": offset,
    }


UNIT_CATALOG: dict[str, dict[str, Any]] = {
    "length": {
        "base_unit": "m",
        "targets": {"metric": "m", "imperial": "ft"},
        "units": [
            _unit("m", "metric", 1.0),
            _unit("km", "metric", 1000.0),
            _unit("cm", "metric", 0.01),
            _unit("mm", "metric", 0.001),
            _unit("ft", "imperial", 0.3048),
            _unit("in", "imperial", 0.0254),
            _unit("yd", "imperial", 0.9144),
            _unit("mi", "imperial", 1609.344),
        ],
    },
    "area": {
        "base_unit": "m2",
        "targets": {"metric": "m2", "imperial": "ft2"},
        "units": [
            _unit("m2", "metric", 1.0),
            _unit("km2", "metric", 1_000_000.0),
            _unit("ha", "metric", 10_000.0),
            _unit("ft2", "imperial", 0.09290304),
            _unit("in2", "imperial", 0.00064516),
            _unit("yd2", "imperial", 0.83612736),
            _unit("acre", "imperial", 4046.8564224),
            _unit("mi2", "imperial", 2_589_988.110336),
        ],
    },
    "volume": {
        "base_unit": "m3",
        "targets": {"metric": "m3", "imperial": "ft3"},
        "units": [
            _unit("m3", "metric", 1.0),
            _unit("L", "metric", 0.001),
            _unit("mL", "metric", 0.000001),
            _unit("ft3", "imperial", 0.028316846592),
            _unit("in3", "imperial", 0.000016387064),
            _unit("gal_us", "imperial", 0.003785411784),
            _unit("gal_imp", "imperial", 0.00454609),
        ],
    },
    "mass": {
        "base_unit": "kg",
        "targets": {"metric": "kg", "imperial": "lb"},
        "units": [
            _unit("kg", "metric", 1.0),
            _unit("g", "metric", 0.001),
            _unit("mg", "metric", 0.000001),
            _unit("t", "metric", 1000.0),
            _unit("lb", "imperial", 0.45359237),
            _unit("oz", "imperial", 0.028349523125),
            _unit("st", "imperial", 6.35029318),
        ],
    },
    "temperature": {
        "base_unit": "C",
        "targets": {"metric": "C", "imperial": "F"},
        "units": [
            _unit("C", "metric", 1.0),
            _unit("F", "imperial", 5.0 / 9.0, -160.0 / 9.0),
            _unit("K", "metric", 1.0, -273.15),
        ],
    },
    "speed": {
        "base_unit": "m/s",
        "targets": {"metric": "km/h", "imperial": "mph"},
        "units": [
            _unit("m/s", "metric", 1.0),
            _unit("km/h", "metric", 1.0 / 3.6),
            _unit("mph", "imperial", 0.44704),
            _unit("ft/s", "imperial", 0.3048),
            _unit("kn", "both", 0.5144444444444445),
        ],
    },
    "force": {
        "base_unit": "N",
        "targets": {"metric": "N", "imperial": "lbf"},
        "units": [
            _unit("N", "metric", 1.0),
            _unit("kN", "metric", 1000.0),
            _unit("lbf", "imperial", 4.4482216152605),
        ],
    },
    "pressure": {
        "base_unit": "Pa",
        "targets": {"metric": "kPa", "imperial": "psi"},
        "units": [
            _unit("Pa", "metric", 1.0),
            _unit("kPa", "metric", 1000.0),
            _unit("bar", "metric", 100_000.0),
            _unit("atm", "metric", 101_325.0),
            _unit("psi", "imperial", 6894.757293168),
        ],
    },
    "energy": {
        "base_unit": "J",
        "targets": {"metric": "kWh", "imperial": "BTU"},
        "units": [
            _unit("J", "metric", 1.0),
            _unit("kJ", "metric", 1000.0),
            _unit("Wh", "metric", 3600.0),
            _unit("kWh", "metric", 3_600_000.0),
            _unit("cal", "metric", 4.184),
            _unit("kcal", "metric", 4184.0),
            _unit("BTU", "imperial", 1055.05585262),
        ],
    },
    "power": {
        "base_unit": "W",
        "targets": {"metric": "kW", "imperial": "hp"},
        "units": [
            _unit("W", "metric", 1.0),
            _unit("kW", "metric", 1000.0),
            _unit("hp", "imperial", 745.6998715823),
        ],
    },
    "time": {
        "base_unit": "s",
        "targets": {"metric": "s", "imperial": "h"},
        "units": [
            _unit("s", "both", 1.0),
            _unit("min", "both", 60.0),
            _unit("h", "both", 3600.0),
            _unit("d", "both", 86_400.0),
            _unit("wk", "both", 604_800.0),
        ],
    },
}

_RATE_CACHE: dict[str, tuple[float, dict[str, Any]]] = {}
_RATE_CACHE_LOCK = threading.Lock()
_RATE_CACHE_SECONDS = 3600
_CURRENCY_CODE = re.compile(r"^[A-Z]{3}$")
_RATE_API = "https://open.er-api.com/v6/latest/"


def get_unit_catalog() -> dict[str, dict[str, Any]]:
    return UNIT_CATALOG


def convert_unit(value: float, category: str, from_unit: str, to_unit: str) -> float:
    if isinstance(value, bool) or not math.isfinite(float(value)):
        raise ConversionError("El valor debe ser un número finito.")
    definition = UNIT_CATALOG.get(category)
    if definition is None:
        raise ConversionError(f"Dimensión física no admitida: {category}.")
    units = {unit["code"]: unit for unit in definition["units"]}
    source = units.get(from_unit)
    target = units.get(to_unit)
    if source is None or target is None:
        raise ConversionError("Unidad no válida para la dimensión seleccionada.")
    base_value = float(value) * source["factor"] + source["offset"]
    result = (base_value - target["offset"]) / target["factor"]
    if not math.isfinite(result):
        raise ConversionError("La conversión produjo un resultado no finito.")
    return result


def _fetch_currency_rates(base: str) -> dict[str, Any]:
    try:
        with urlopen(f"{_RATE_API}{base}", timeout=5) as response:
            payload = json.loads(response.read().decode("utf-8"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError, URLError) as exc:
        raise CurrencyRateError("No se pudieron consultar las cotizaciones de divisas.") from exc

    if (
        not isinstance(payload, dict)
        or payload.get("result") != "success"
        or payload.get("base_code") != base
        or not isinstance(payload.get("rates"), dict)
    ):
        raise CurrencyRateError("El proveedor devolvió una respuesta de cotizaciones no válida.")
    return {
        "base": base,
        "rates": payload["rates"],
        "updated_at": payload.get("time_last_update_utc"),
        "source": "ExchangeRate-API (open.er-api.com)",
    }


def get_currency_rates(base: str) -> dict[str, Any]:
    code = base.strip().upper()
    if not _CURRENCY_CODE.fullmatch(code):
        raise ConversionError("La divisa debe ser un código ISO 4217 de tres letras.")

    now = time.monotonic()
    with _RATE_CACHE_LOCK:
        cached = _RATE_CACHE.get(code)
        if cached is not None and now - cached[0] < _RATE_CACHE_SECONDS:
            return cached[1].copy()

    rates = _fetch_currency_rates(code)
    with _RATE_CACHE_LOCK:
        _RATE_CACHE[code] = (time.monotonic(), rates)
    return rates.copy()


def convert_currency(
    value: float,
    from_code: str,
    to_code: str,
    rates: dict[str, Any] | None = None,
    manual_rate: float | None = None,
) -> tuple[float, dict[str, Any]]:
    if isinstance(value, bool) or not math.isfinite(float(value)):
        raise ConversionError("El importe debe ser un número finito.")
    source = from_code.strip().upper()
    target = to_code.strip().upper()
    if not _CURRENCY_CODE.fullmatch(source) or not _CURRENCY_CODE.fullmatch(target):
        raise ConversionError("Las divisas deben ser códigos ISO 4217 de tres letras.")
    if source == target:
        return float(value), {
            "base": source,
            "rate": 1.0,
            "updated_at": None,
            "source": "Sin conversión: misma divisa",
        }

    if manual_rate is not None:
        if (
            isinstance(manual_rate, bool)
            or not isinstance(manual_rate, (int, float))
            or not math.isfinite(manual_rate)
            or manual_rate <= 0
        ):
            raise ConversionError("La tasa manual debe ser un número finito mayor que cero.")
        return float(value) * float(manual_rate), {
            "base": source,
            "rate": float(manual_rate),
            "updated_at": None,
            "source": "Tasa introducida manualmente",
        }

    quote = rates or get_currency_rates(source)
    if quote.get("base") != source:
        raise ConversionError("La cotización no corresponde a la divisa de origen.")
    rate = quote.get("rates", {}).get(target)
    if isinstance(rate, bool) or not isinstance(rate, (int, float)) or not math.isfinite(rate) or rate <= 0:
        raise ConversionError(f"No hay cotización disponible para {target}.")
    return float(value) * float(rate), {
        "base": source,
        "rate": float(rate),
        "updated_at": quote.get("updated_at"),
        "source": quote.get("source"),
    }


def apply_column_conversions(
    frame: pd.DataFrame,
    conversions: dict[str, Any] | None,
    *,
    internal_only: bool = False,
) -> tuple[pd.DataFrame, dict[str, dict[str, Any]]]:
    if not conversions:
        return frame.copy(), {}
    if not isinstance(conversions, dict):
        raise ConversionError("La configuración de conversiones debe ser un objeto JSON.")

    converted = frame.copy()
    metadata: dict[str, dict[str, Any]] = {}
    for column, config in conversions.items():
        if column not in converted.columns:
            raise ConversionError(f"La columna indicada no existe: {column}.")
        if not isinstance(config, dict):
            raise ConversionError(f"Configuración no válida para la columna {column}.")
        if not pd.api.types.is_numeric_dtype(converted[column]):
            raise ConversionError(f"La columna {column} debe contener valores numéricos.")

        kind = config.get("type")
        source = config.get("from_unit")
        target = config.get("to_unit")
        if not isinstance(source, str) or not isinstance(target, str):
            raise ConversionError(f"Faltan unidades válidas para la columna {column}.")
        values = converted[column]
        if kind == "unit":
            category = config.get("category")
            converted[column] = values.map(
                lambda value: value
                if pd.isna(value)
                else convert_unit(float(value), category, source, target)
            )
            metadata[column] = {
                "type": "unit",
                "category": category,
                "from_unit": source,
                "to_unit": target,
            }
            if internal_only:
                metadata[column]["internal_use_only"] = True
        elif kind == "currency":
            rate_info: dict[str, Any] | None = None
            manual_rate = config.get("manual_rate")

            def convert_value(value: Any) -> Any:
                nonlocal rate_info
                if pd.isna(value):
                    return value
                result, rate_info = convert_currency(
                    float(value),
                    source,
                    target,
                    manual_rate=manual_rate,
                )
                return result

            converted[column] = values.map(convert_value)
            metadata[column] = {
                "type": "currency",
                "from_unit": source.upper(),
                "to_unit": target.upper(),
                **(rate_info or {}),
            }
            if internal_only:
                metadata[column]["internal_use_only"] = True
        else:
            raise ConversionError(f"Tipo de conversión no admitido para {column}.")

    return converted, metadata

def _detect_category_from_unit(unit_code: str) -> str | None:
    """Map a unit code to a dimension category when the user hasn't supplied one."""
    for cat, definition in UNIT_CATALOG.items():
        if unit_code in [u["code"] for u in definition["units"]]:
            return cat
    return None
