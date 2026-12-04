import json
from pathlib import Path

import pandas as pd


PROJECT_ROOT = Path(__file__).resolve().parents[1]

RAW_CLIMATE_FOLDER = PROJECT_ROOT / "data" / "raw" / "clima"
OUTPUT_FILE = (
    PROJECT_ROOT
    / "data"
    / "processed"
    / "clima_horario.csv"
)

COLUMN_NAMES = {
    "time": "data_hora",
    "temperature_2m": "temperatura_c",
    "relative_humidity_2m": "umidade_relativa_pct",
    "precipitation": "precipitacao_mm",
    "cloud_cover": "cobertura_nuvens_pct",
    "wind_speed_10m": "velocidade_vento_kmh",
    "shortwave_radiation": "radiacao_global_wm2",
    "direct_radiation": "radiacao_direta_wm2",
    "diffuse_radiation": "radiacao_difusa_wm2",
}


def transform_climate_data():
    json_files = sorted(
        RAW_CLIMATE_FOLDER.glob("UFV*.json")
    )

    if not json_files:
        raise FileNotFoundError(
            "Nenhum arquivo climático foi encontrado."
        )

    dataframes = []

    for json_file in json_files:
        raw_package = json.loads(
            json_file.read_text(encoding="utf-8")
        )

        plant_id = raw_package["id_usina"]
        plant_name = raw_package["nome_usina"]
        hourly_data = raw_package["dados_api"]["hourly"]

        df_plant = pd.DataFrame(hourly_data)

        df_plant.insert(0, "id_usina", plant_id)
        df_plant.insert(1, "nome_usina", plant_name)

        dataframes.append(df_plant)

        print(
            f"{plant_id}: "
            f"{len(df_plant):,} registros processados."
        )

    df_climate = pd.concat(
        dataframes,
        ignore_index=True,
    )

    df_climate = df_climate.rename(
        columns=COLUMN_NAMES
    )

    df_climate["data_hora"] = pd.to_datetime(
        df_climate["data_hora"],
        errors="coerce",
    )

    duplicate_count = df_climate.duplicated(
        subset=["id_usina", "data_hora"]
    ).sum()

    df_climate = df_climate.drop_duplicates(
        subset=["id_usina", "data_hora"]
    )

    df_climate = df_climate.sort_values(
        by=["id_usina", "data_hora"]
    ).reset_index(drop=True)

    null_count = int(
        df_climate.isna().sum().sum()
    )

    OUTPUT_FILE.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    df_climate.to_csv(
        OUTPUT_FILE,
        index=False,
        encoding="utf-8-sig",
    )

    print()
    print("Transformação climática concluída!")
    print(f"Arquivos processados: {len(json_files)}")
    print(f"Registros finais: {len(df_climate):,}")
    print(f"Duplicidades removidas: {duplicate_count:,}")
    print(f"Valores ausentes: {null_count:,}")
    print(f"Arquivo criado: {OUTPUT_FILE}")


if __name__ == "__main__":
    transform_climate_data()