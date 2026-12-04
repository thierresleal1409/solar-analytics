from pathlib import Path

import pandas as pd
from sqlalchemy import text

from database import get_engine


PROJECT_ROOT = Path(__file__).resolve().parents[1]
CSV_FILE = PROJECT_ROOT / "data" / "raw" / "usinas.csv"


def load_usinas():
    if not CSV_FILE.exists():
        raise FileNotFoundError(
            f"Arquivo não encontrado: {CSV_FILE}"
        )

    df_usinas = pd.read_csv(CSV_FILE)

    if df_usinas.empty:
        raise ValueError("O arquivo usinas.csv está vazio.")

    engine = get_engine()

    with engine.begin() as connection:
        df_usinas.to_sql(
            name="usinas",
            con=connection,
            schema="raw",
            if_exists="replace",
            index=False,
            method="multi",
        )

        quantidade_registros = connection.execute(
            text("SELECT COUNT(*) FROM raw.usinas;")
        ).scalar_one()

    print("Carga concluída com sucesso!")
    print("Tabela: raw.usinas")
    print(f"Registros carregados: {quantidade_registros}")


if __name__ == "__main__":
    load_usinas()