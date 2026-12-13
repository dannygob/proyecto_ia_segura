from app.domain.dataset import CsvContract
from app.services.csv_importer import CsvImportError, build_import, save_dataset_file


CONTRACT = CsvContract(
    target_column="precio",
    separator=";",
    decimal=",",
)


def test_valid_csv_returns_preview_and_excludes_house_id() -> None:
    content = (
        b"house_id;superficie;zona;precio\n"
        b"1;80,5;centro;210000,00\n"
        b"2;65,0;norte;160000,00\n"
    )

    imported, frame = build_import(
        content,
        CONTRACT,
        {"precio": {"unit": "EUR"}},
        "viviendas.csv",
    )

    assert len(frame) == 2
    assert imported.row_count == 2
    assert imported.excluded_columns == ("house_id",)
    assert "house_id" not in imported.feature_columns
    assert len(imported.sha256) == 64


def test_import_can_normalize_units_and_currency_without_losing_source_units() -> None:
    content = (
        b"superficie;precio\n"
        b"800;100000\n"
    )
    imported, frame = build_import(
        content,
        CsvContract(target_column="precio", separator=";", decimal="."),
        {"precio": {"unit": "USD"}},
        "homes.csv",
        conversions={
            "superficie": {
                "type": "unit",
                "category": "area",
                "from_unit": "ft2",
                "to_unit": "m2",
            },
            "precio": {
                "type": "currency",
                "from_unit": "USD",
                "to_unit": "EUR",
                "manual_rate": 0.9,
            },
        },
    )

    assert frame["superficie"].iloc[0] == 800 * 0.09290304
    assert frame["precio"].iloc[0] == 90000
    assert imported.dictionary["precio"]["unit"] == "EUR"
    assert imported.unit_conversions["precio"]["from_unit"] == "USD"
    assert imported.unit_conversions["precio"]["rate"] == 0.9


def test_saves_original_and_normalized_csv_separately(tmp_path) -> None:
    source = b"distance\n1\n"
    normalized = b"distance\n1.609344\n"
    training_path = save_dataset_file(
        tmp_path,
        "owner",
        "dataset-id",
        source,
        normalized_content=normalized,
    )

    assert training_path.name == "normalized.csv"
    assert (training_path.parent / "source.csv").read_bytes() == source
    assert training_path.read_bytes() == normalized


def test_empty_csv_is_rejected() -> None:
    try:
        build_import(b"", CONTRACT, None, "empty.csv")
        raise AssertionError("Se esperaba CsvImportError")
    except CsvImportError:
        pass


def test_duplicate_header_is_rejected() -> None:
    content = (
        b"house_id;precio;precio\n"
        b"1;100000,00;110000,00\n"
    )

    try:
        build_import(content, CONTRACT, None, "duplicate.csv")
        raise AssertionError("Se esperaba CsvImportError")
    except CsvImportError as exc:
        assert "duplicados" in str(exc)


def test_missing_target_is_rejected() -> None:
    content = b"house_id;superficie\n1;80,5\n"

    try:
        build_import(content, CONTRACT, None, "missing-target.csv")
        raise AssertionError("Se esperaba CsvImportError")
    except CsvImportError as exc:
        assert "objetivo" in str(exc)


def test_negative_surface_is_rejected() -> None:
    content = (
        b"house_id;superficie;precio\n"
        b"1;-12,0;90000,00\n"
    )

    try:
        build_import(content, CONTRACT, None, "negative.csv")
        raise AssertionError("Se esperaba CsvImportError")
    except CsvImportError as exc:
        assert "superficie" in str(exc)


def test_invalid_utf8_is_rejected() -> None:
    content = b"house_id;precio\n1;\xff\xfe\n"

    try:
        build_import(content, CONTRACT, None, "invalid.csv")
        raise AssertionError("Se esperaba CsvImportError")
    except CsvImportError as exc:
        assert "UTF-8" in str(exc)
