import json
import time
from pathlib import Path

import pandas as pd
import requests


PROJECT_ROOT = Path(__file__).resolve().parents[1]

USINAS_FILE = PROJECT_ROOT / "data" / "raw" / "usinas.csv"
CLIMA_FOLDER = PROJECT_ROOT / "data" / "raw" / "clima"

API_URL = "https://archive-api.open-meteo.com/v1/archive"

START_DATE = "2025-01-01"
END_DATE = "2025-12-31"

HOURLY_VARIABLES = [
    "temperature_2m",
    "relative_humidity_2m",
    "precipitation",
    "cloud_cover",
    "wind_speed_10m",
    "shortwave_radiation",
    "direct_radiation",
    "diffuse_radiation",
]


def extract_climate_data():
    if not USINAS_FILE.exists():
        raise FileNotFoundError(
            f"Base de usinas não encontrada: {USINAS_FILE}"
        )

    CLIMA_FOLDER.mkdir(
        parents=True,
        exist_ok=True,
    )

    df_usinas = pd.read_csv(USINAS_FILE)

    successful_extractions = 0

    with requests.Session() as session:
        for _, usina in df_usinas.iterrows():
            plant_id = usina["id_usina"]
            plant_name = usina["nome_usina"]

            output_file = CLIMA_FOLDER / f"{plant_id}.json"

            if output_file.exists():
                print(
                    f"{plant_id}: arquivo já existente. "
                    "Extração ignorada."
                )
                continue

            parameters = {
                "latitude": float(usina["latitude"]),
                "longitude": float(usina["longitude"]),
                "start_date": START_DATE,
                "end_date": END_DATE,
                "hourly": ",".join(HOURLY_VARIABLES),
                "timezone": "America/Sao_Paulo",
            }

            print(f"Extraindo clima de {plant_id} - {plant_name}...")

            try:
                response = session.get(
                    API_URL,
                    params=parameters,
                    timeout=60,
                )
                response.raise_for_status()

                api_data = response.json()

                if "hourly" not in api_data:
                    raise ValueError(
                        "A resposta da API não contém dados horários."
                    )

                raw_package = {
                    "id_usina": plant_id,
                    "nome_usina": plant_name,
                    "fonte": API_URL,
                    "data_inicio": START_DATE,
                    "data_fim": END_DATE,
                    "dados_api": api_data,
                }

                output_file.write_text(
                    json.dumps(
                        raw_package,
                        ensure_ascii=False,
                        indent=2,
                    ),
                    encoding="utf-8",
                )

                successful_extractions += 1
                print(f"{plant_id}: extração concluída.")

            except (requests.RequestException, ValueError) as error:
                print(f"{plant_id}: erro na extração.")
                print(error)

            time.sleep(0.3)

    print()
    print("Extração climática finalizada!")
    print(
        "Novos arquivos criados: "
        f"{successful_extractions}"
    )
    print(f"Pasta: {CLIMA_FOLDER}")


if __name__ == "__main__":
    extract_climate_data()