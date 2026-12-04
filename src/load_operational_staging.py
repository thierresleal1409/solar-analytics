from pathlib import Path

import pandas as pd
from sqlalchemy import text

from database import get_engine


PROJECT_ROOT = Path(__file__).resolve().parents[1]

GENERATION_FILE = (
    PROJECT_ROOT
    / "data"
    / "raw"
    / "operacional"
    / "geracao_horaria.csv"
)

EVENTS_FILE = (
    PROJECT_ROOT
    / "data"
    / "raw"
    / "operacional"
    / "eventos_operacionais.csv"
)


def load_operational_staging():
    if not GENERATION_FILE.exists():
        raise FileNotFoundError(
            f"Arquivo não encontrado: "
            f"{GENERATION_FILE}"
        )

    if not EVENTS_FILE.exists():
        raise FileNotFoundError(
            f"Arquivo não encontrado: "
            f"{EVENTS_FILE}"
        )

    print("Lendo a base de geração...")

    df_generation = pd.read_csv(
        GENERATION_FILE,
        parse_dates=["data_hora"],
    )

    print("Lendo a base de eventos...")

    df_events = pd.read_csv(
        EVENTS_FILE,
        parse_dates=[
            "inicio_evento",
            "fim_evento",
        ],
    )

    if df_generation.empty:
        raise ValueError(
            "A base de geração está vazia."
        )

    if df_events.empty:
        raise ValueError(
            "A base de eventos está vazia."
        )

    df_generation["id_evento"] = (
        df_generation["id_evento"].where(
            df_generation[
                "id_evento"
            ].notna(),
            None,
        )
    )

    engine = get_engine()

    print(
        "Carregando a geração no PostgreSQL..."
    )

    with engine.begin() as connection:
        df_generation.to_sql(
            name="geracao_horaria",
            con=connection,
            schema="staging",
            if_exists="replace",
            index=False,
            chunksize=3000,
            method="multi",
        )

        print(
            "Carregando os eventos "
            "operacionais..."
        )

        df_events.to_sql(
            name="eventos_operacionais",
            con=connection,
            schema="staging",
            if_exists="replace",
            index=False,
            method="multi",
        )

        summary = connection.execute(
            text("""
                SELECT
                    (
                        SELECT COUNT(*)
                        FROM staging.geracao_horaria
                    ) AS registros_geracao,
                    (
                        SELECT COUNT(*)
                        FROM staging.eventos_operacionais
                    ) AS registros_eventos,
                    (
                        SELECT SUM(
                            energia_perdida_kwh
                        )
                        FROM staging.geracao_horaria
                    ) AS energia_perdida;
            """)
        ).one()

    print()
    print(
        "Carga operacional concluída!"
    )
    print(
        "Tabela: staging.geracao_horaria"
    )
    print(
        f"Registros: "
        f"{summary.registros_geracao:,}"
    )
    print(
        "Tabela: "
        "staging.eventos_operacionais"
    )
    print(
        f"Eventos: "
        f"{summary.registros_eventos:,}"
    )
    print(
        "Energia perdida: "
        f"{summary.energia_perdida:,.2f} kWh"
    )


if __name__ == "__main__":
    load_operational_staging()