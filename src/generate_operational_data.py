from pathlib import Path

import numpy as np
import pandas as pd


PROJECT_ROOT = Path(__file__).resolve().parents[1]

USINAS_FILE = PROJECT_ROOT / "data" / "raw" / "usinas.csv"
CLIMATE_FILE = (
    PROJECT_ROOT
    / "data"
    / "processed"
    / "clima_horario.csv"
)

OUTPUT_FOLDER = PROJECT_ROOT / "data" / "raw" / "operacional"
GENERATION_FILE = OUTPUT_FOLDER / "geracao_horaria.csv"
EVENTS_FILE = OUTPUT_FOLDER / "eventos_operacionais.csv"

RANDOM_SEED = 42

EVENT_TEMPLATES = [
    {
        "tipo": "Manutenção preventiva",
        "componente": "Módulos e inversores",
        "planejado": "Sim",
        "duracao_min": 2,
        "duracao_max": 6,
        "disponibilidade_min": 0.65,
        "disponibilidade_max": 0.90,
        "custo_min": 1000,
        "custo_max": 5000,
        "peso": 0.25,
    },
    {
        "tipo": "Falha de inversor",
        "componente": "Inversor",
        "planejado": "Não",
        "duracao_min": 6,
        "duracao_max": 36,
        "disponibilidade_min": 0.20,
        "disponibilidade_max": 0.65,
        "custo_min": 4000,
        "custo_max": 20000,
        "peso": 0.20,
    },
    {
        "tipo": "Falha em string",
        "componente": "String fotovoltaica",
        "planejado": "Não",
        "duracao_min": 8,
        "duracao_max": 72,
        "disponibilidade_min": 0.70,
        "disponibilidade_max": 0.90,
        "custo_min": 1500,
        "custo_max": 8000,
        "peso": 0.15,
    },
    {
        "tipo": "Sujidade excessiva",
        "componente": "Módulos",
        "planejado": "Não",
        "duracao_min": 24,
        "duracao_max": 120,
        "disponibilidade_min": 0.75,
        "disponibilidade_max": 0.90,
        "custo_min": 1000,
        "custo_max": 6000,
        "peso": 0.15,
    },
    {
        "tipo": "Restrição de rede",
        "componente": "Conexão com a rede",
        "planejado": "Não",
        "duracao_min": 2,
        "duracao_max": 18,
        "disponibilidade_min": 0.00,
        "disponibilidade_max": 0.60,
        "custo_min": 0,
        "custo_max": 1000,
        "peso": 0.10,
    },
    {
        "tipo": "Manutenção corretiva",
        "componente": "Sistema elétrico",
        "planejado": "Não",
        "duracao_min": 4,
        "duracao_max": 24,
        "disponibilidade_min": 0.10,
        "disponibilidade_max": 0.60,
        "custo_min": 3000,
        "custo_max": 15000,
        "peso": 0.15,
    },
]


def classify_severity(availability_factor):
    if availability_factor <= 0.30:
        return "Crítica"
    if availability_factor <= 0.65:
        return "Alta"
    if availability_factor <= 0.85:
        return "Média"
    return "Baixa"


def generate_events(df_plants, rng):
    events = []
    event_counter = 1

    period_start = pd.Timestamp("2025-01-01 00:00:00")
    period_end = pd.Timestamp("2025-12-31 23:00:00")

    weights = [
        template["peso"]
        for template in EVENT_TEMPLATES
    ]

    for _, plant in df_plants.iterrows():
        connection_date = pd.Timestamp(
            plant["data_conexao"]
        ).normalize()

        operational_start = max(
            period_start,
            connection_date,
        )

        if operational_start > period_end:
            continue

        active_days = (
            period_end.normalize()
            - operational_start.normalize()
        ).days + 1

        annual_event_count = int(
            rng.integers(4, 8)
        )

        event_count = max(
            1,
            round(
                annual_event_count
                * active_days
                / 365
            ),
        )

        for _ in range(event_count):
            template_index = int(
                rng.choice(
                    len(EVENT_TEMPLATES),
                    p=weights,
                )
            )

            template = EVENT_TEMPLATES[
                template_index
            ]

            random_day = int(
                rng.integers(0, active_days)
            )

            if template["planejado"] == "Sim":
                event_hour = int(
                    rng.integers(8, 16)
                )
            else:
                event_hour = int(
                    rng.integers(0, 24)
                )

            event_start = (
                operational_start.normalize()
                + pd.Timedelta(days=random_day)
                + pd.Timedelta(hours=event_hour)
            )

            if event_start > period_end:
                event_start = period_end

            duration_hours = int(
                rng.integers(
                    template["duracao_min"],
                    template["duracao_max"] + 1,
                )
            )

            event_end = min(
                event_start
                + pd.Timedelta(
                    hours=duration_hours
                ),
                period_end + pd.Timedelta(hours=1),
            )

            availability_factor = round(
                float(
                    rng.uniform(
                        template[
                            "disponibilidade_min"
                        ],
                        template[
                            "disponibilidade_max"
                        ],
                    )
                ),
                4,
            )

            maintenance_cost = round(
                float(
                    rng.uniform(
                        template["custo_min"],
                        template["custo_max"],
                    )
                ),
                2,
            )

            events.append(
                {
                    "id_evento": (
                        f"EVT{event_counter:04d}"
                    ),
                    "id_usina": plant["id_usina"],
                    "inicio_evento": event_start,
                    "fim_evento": event_end,
                    "duracao_horas": duration_hours,
                    "tipo_evento": template["tipo"],
                    "componente": template[
                        "componente"
                    ],
                    "planejado": template[
                        "planejado"
                    ],
                    "severidade": classify_severity(
                        availability_factor
                    ),
                    "fator_disponibilidade": (
                        availability_factor
                    ),
                    "custo_manutencao_brl": (
                        maintenance_cost
                    ),
                    "status_evento": "Concluído",
                    "dado_simulado": True,
                }
            )

            event_counter += 1

    return pd.DataFrame(events)


def generate_operational_data():
    if not USINAS_FILE.exists():
        raise FileNotFoundError(
            f"Base de usinas não encontrada: "
            f"{USINAS_FILE}"
        )

    if not CLIMATE_FILE.exists():
        raise FileNotFoundError(
            f"Base climática não encontrada: "
            f"{CLIMATE_FILE}"
        )

    print("Lendo as bases de usinas e clima...")

    df_plants = pd.read_csv(
        USINAS_FILE,
        parse_dates=["data_conexao"],
    )

    df_climate = pd.read_csv(
        CLIMATE_FILE,
        parse_dates=["data_hora"],
    )

    rng = np.random.default_rng(
        RANDOM_SEED
    )

    plant_parameters = []

    reference_date = pd.Timestamp(
        "2025-12-31"
    )

    for _, plant in df_plants.iterrows():
        years_in_operation = max(
            0,
            (
                reference_date
                - plant["data_conexao"]
            ).days / 365.25,
        )

        annual_degradation_rate = float(
            rng.uniform(0.004, 0.007)
        )

        degradation_factor = max(
            0.92,
            1
            - annual_degradation_rate
            * years_in_operation,
        )

        plant_parameters.append(
            {
                "id_usina": plant["id_usina"],
                "performance_ratio_base": round(
                    float(
                        rng.uniform(
                            0.78,
                            0.86,
                        )
                    ),
                    4,
                ),
                "fator_degradacao": round(
                    degradation_factor,
                    4,
                ),
                "tarifa_kwh_brl": round(
                    float(
                        rng.uniform(
                            0.68,
                            0.95,
                        )
                    ),
                    4,
                ),
            }
        )

    df_parameters = pd.DataFrame(
        plant_parameters
    )

    plant_columns = [
        "id_usina",
        "potencia_instalada_kwp",
        "potencia_inversores_kw",
        "data_conexao",
    ]

    df_operational = df_climate.merge(
        df_plants[plant_columns],
        on="id_usina",
        how="left",
        validate="many_to_one",
    )

    df_operational = df_operational.merge(
        df_parameters,
        on="id_usina",
        how="left",
        validate="many_to_one",
    )

    if (
        df_operational[
            "potencia_instalada_kwp"
        ].isna().any()
    ):
        raise ValueError(
            "Existem registros climáticos "
            "sem usina correspondente."
        )

    print(
        "Calculando a geração esperada..."
    )

    radiation = df_operational[
        "radiacao_global_wm2"
    ].clip(lower=0)

    df_operational[
        "temperatura_celula_estimada_c"
    ] = (
        df_operational["temperatura_c"]
        + ((45 - 20) / 800) * radiation
    )

    df_operational[
        "fator_temperatura"
    ] = (
        1
        - 0.004
        * (
            df_operational[
                "temperatura_celula_estimada_c"
            ]
            - 25
        )
    ).clip(
        lower=0.75,
        upper=1.05,
    )

    expected_generation = (
        df_operational[
            "potencia_instalada_kwp"
        ]
        * (radiation / 1000)
        * df_operational[
            "fator_temperatura"
        ]
        * df_operational[
            "performance_ratio_base"
        ]
        * df_operational[
            "fator_degradacao"
        ]
    )

    expected_generation = np.minimum(
        expected_generation,
        df_operational[
            "potencia_inversores_kw"
        ],
    )

    operational_mask = (
        df_operational["data_hora"]
        >= df_operational["data_conexao"]
    )

    df_operational[
        "geracao_esperada_kwh"
    ] = np.where(
        operational_mask,
        expected_generation,
        0,
    )

    df_operational[
        "fator_eficiencia_operacional"
    ] = np.clip(
        rng.normal(
            loc=0.985,
            scale=0.012,
            size=len(df_operational),
        ),
        0.94,
        1.02,
    )

    df_operational[
        "fator_disponibilidade"
    ] = np.where(
        operational_mask,
        1.0,
        0.0,
    )

    df_operational[
        "status_operacional"
    ] = np.where(
        operational_mask,
        "Normal",
        "Pré-operação",
    )

    df_operational["id_evento"] = ""

    print(
        "Gerando falhas e manutenções..."
    )

    df_events = generate_events(
        df_plants,
        rng,
    )

    for event in df_events.itertuples(
        index=False
    ):
        event_mask = (
            (
                df_operational["id_usina"]
                == event.id_usina
            )
            & (
                df_operational["data_hora"]
                >= event.inicio_evento
            )
            & (
                df_operational["data_hora"]
                < event.fim_evento
            )
        )

        more_severe_mask = (
            event_mask
            & (
                df_operational[
                    "fator_disponibilidade"
                ]
                > event.fator_disponibilidade
            )
        )

        df_operational.loc[
            more_severe_mask,
            "fator_disponibilidade",
        ] = event.fator_disponibilidade

        df_operational.loc[
            more_severe_mask,
            "status_operacional",
        ] = event.tipo_evento

        df_operational.loc[
            more_severe_mask,
            "id_evento",
        ] = event.id_evento

    real_generation = (
        df_operational[
            "geracao_esperada_kwh"
        ]
        * df_operational[
            "fator_eficiencia_operacional"
        ]
        * df_operational[
            "fator_disponibilidade"
        ]
    )

    df_operational[
        "geracao_real_kwh"
    ] = np.minimum(
        real_generation,
        df_operational[
            "potencia_inversores_kw"
        ],
    )

    df_operational[
        "energia_perdida_kwh"
    ] = (
        df_operational[
            "geracao_esperada_kwh"
        ]
        - df_operational[
            "geracao_real_kwh"
        ]
    ).clip(lower=0)

    df_operational[
        "disponibilidade_pct"
    ] = (
        df_operational[
            "fator_disponibilidade"
        ]
        * 100
    )

    denominator = (
        df_operational[
            "potencia_instalada_kwp"
        ]
        * (radiation / 1000)
    )

    df_operational[
        "performance_ratio_real"
    ] = (
        df_operational[
            "geracao_real_kwh"
        ]
        .div(
            denominator.where(
                denominator > 0
            )
        )
        .clip(
            lower=0,
            upper=1.2,
        )
    )

    df_operational[
        "receita_esperada_brl"
    ] = (
        df_operational[
            "geracao_esperada_kwh"
        ]
        * df_operational[
            "tarifa_kwh_brl"
        ]
    )

    df_operational[
        "receita_real_brl"
    ] = (
        df_operational[
            "geracao_real_kwh"
        ]
        * df_operational[
            "tarifa_kwh_brl"
        ]
    )

    df_operational[
        "receita_perdida_brl"
    ] = (
        df_operational[
            "energia_perdida_kwh"
        ]
        * df_operational[
            "tarifa_kwh_brl"
        ]
    )

    df_operational[
        "dado_simulado"
    ] = True

    output_columns = [
        "id_usina",
        "data_hora",
        "id_evento",
        "geracao_esperada_kwh",
        "geracao_real_kwh",
        "energia_perdida_kwh",
        "disponibilidade_pct",
        "performance_ratio_real",
        "temperatura_celula_estimada_c",
        "fator_temperatura",
        "fator_eficiencia_operacional",
        "tarifa_kwh_brl",
        "receita_esperada_brl",
        "receita_real_brl",
        "receita_perdida_brl",
        "status_operacional",
        "dado_simulado",
    ]

    df_generation = df_operational[
        output_columns
    ].copy()

    numeric_columns = [
        column
        for column in output_columns
        if column not in {
            "id_usina",
            "data_hora",
            "id_evento",
            "status_operacional",
            "dado_simulado",
        }
    ]

    df_generation[numeric_columns] = (
        df_generation[numeric_columns]
        .round(4)
    )

    OUTPUT_FOLDER.mkdir(
        parents=True,
        exist_ok=True,
    )

    df_generation.to_csv(
        GENERATION_FILE,
        index=False,
        encoding="utf-8-sig",
    )

    df_events.to_csv(
        EVENTS_FILE,
        index=False,
        encoding="utf-8-sig",
    )

    print()
    print(
        "Dados operacionais criados!"
    )
    print(
        f"Registros de geração: "
        f"{len(df_generation):,}"
    )
    print(
        f"Eventos operacionais: "
        f"{len(df_events):,}"
    )
    print(
        "Geração esperada: "
        f"{df_generation['geracao_esperada_kwh'].sum():,.2f} kWh"
    )
    print(
        "Geração realizada: "
        f"{df_generation['geracao_real_kwh'].sum():,.2f} kWh"
    )
    print(
        "Energia perdida: "
        f"{df_generation['energia_perdida_kwh'].sum():,.2f} kWh"
    )
    print(
        f"Arquivo de geração: {GENERATION_FILE}"
    )
    print(
        f"Arquivo de eventos: {EVENTS_FILE}"
    )


if __name__ == "__main__":
    generate_operational_data()