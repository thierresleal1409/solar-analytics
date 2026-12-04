from pathlib import Path

import pandas as pd
from sqlalchemy import text
from sqlalchemy.types import DateTime, Float, String

from database import get_engine


PROJECT_ROOT = Path(__file__).resolve().parents[1]

CSV_FILE = (
    PROJECT_ROOT
    / "data"
    / "processed"
    / "clima_horario.csv"
)


def load_climate_staging():
    if not CSV_FILE.exists():
        raise FileNotFoundError(
            f"Arquivo não encontrado: {CSV_FILE}"
        )

    print("Lendo o arquivo climático...")

    df_climate = pd.read_csv(
        CSV_FILE,
        parse_dates=["data_hora"],
    )

    if df_climate.empty:
        raise ValueError(
            "O arquivo clima_horario.csv está vazio."
        )

    expected_columns = {
        "id_usina",
        "nome_usina",
        "data_hora",
        "temperatura_c",
        "umidade_relativa_pct",
        "precipitacao_mm",
        "cobertura_nuvens_pct",
        "velocidade_vento_kmh",
        "radiacao_global_wm2",
        "radiacao_direta_wm2",
        "radiacao_difusa_wm2",
    }

    missing_columns = (
        expected_columns - set(df_climate.columns)
    )

    if missing_columns:
        raise ValueError(
            "Colunas ausentes: "
            + ", ".join(sorted(missing_columns))
        )

    engine = get_engine()

    print("Carregando os dados no PostgreSQL...")

    with engine.begin() as connection:
        df_climate.to_sql(
            name="clima_horario",
            con=connection,
            schema="staging",
            if_exists="replace",
            index=False,
            chunksize=4000,
            method="multi",
            dtype={
                "id_usina": String(10),
                "nome_usina": String(100),
                "data_hora": DateTime(),
                "temperatura_c": Float(),
                "umidade_relativa_pct": Float(),
                "precipitacao_mm": Float(),
                "cobertura_nuvens_pct": Float(),
                "velocidade_vento_kmh": Float(),
                "radiacao_global_wm2": Float(),
                "radiacao_direta_wm2": Float(),
                "radiacao_difusa_wm2": Float(),
            },
        )

        summary = connection.execute(
            text("""
                SELECT
                    COUNT(*) AS total_registros,
                    COUNT(DISTINCT id_usina) AS total_usinas,
                    MIN(data_hora) AS primeira_data,
                    MAX(data_hora) AS ultima_data
                FROM staging.clima_horario;
            """)
        ).one()

    print("Carga climática concluída!")
    print(f"Tabela: staging.clima_horario")
    print(f"Registros: {summary.total_registros:,}")
    print(f"Usinas: {summary.total_usinas}")
    print(f"Período: {summary.primeira_data}")
    print(f"Até: {summary.ultima_data}")


if __name__ == "__main__":
    load_climate_staging()