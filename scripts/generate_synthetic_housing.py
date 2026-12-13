import csv
import json
import random
from pathlib import Path


SEED = 42
ROW_COUNT = 2000
OUTPUT_DIR = Path(__file__).resolve().parents[1] / "data"


def generate() -> None:
    random.seed(SEED)
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    zones = ("centro", "norte", "sur", "este", "oeste")
    with (OUTPUT_DIR / "viviendas.csv").open(
        "w",
        encoding="utf-8",
        newline="",
    ) as csv_file:
        writer = csv.writer(
            csv_file,
            delimiter=";",
            lineterminator="\n",
        )
        writer.writerow(
            ["house_id", "superficie", "edad", "zona", "habitaciones", "precio"]
        )
        for house_id in range(1, ROW_COUNT + 1):
            surface = round(random.uniform(45.0, 180.0), 1)
            age = random.randint(0, 70)
            zone = random.choice(zones)
            rooms = random.randint(1, 6)
            price = round(
                35000
                + surface * 1200
                + rooms * 18000
                - age * 650
                + {"centro": 50000, "norte": 25000, "sur": -10000, "este": 15000, "oeste": 5000}[zone]
                + random.gauss(0, 18000),
                2,
            )
            surface_text = str(surface).replace(".", ",")
            price_text = str(price).replace(".", ",")
            writer.writerow(
                [
                    house_id,
                    surface_text,
                    age if random.random() > 0.02 else "",
                    zone,
                    rooms,
                    price_text,
                ]
            )

    dictionary = {
        "house_id": {"type": "integer", "unit": "identifier", "feature": False},
        "superficie": {"type": "decimal", "unit": "m2", "feature": True},
        "edad": {"type": "integer", "unit": "years", "feature": True, "missing": "allowed"},
        "zona": {"type": "categorical", "unit": "none", "feature": True},
        "habitaciones": {"type": "integer", "unit": "rooms", "feature": True},
        "precio": {"type": "decimal", "unit": "EUR", "target": True},
    }
    (OUTPUT_DIR / "diccionario.json").write_text(
        json.dumps(dictionary, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )


if __name__ == "__main__":
    generate()
    print(f"Generadas {ROW_COUNT} filas en {OUTPUT_DIR}")
