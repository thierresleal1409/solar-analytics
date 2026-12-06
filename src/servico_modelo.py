from __future__ import annotations

from pathlib import Path
from typing import Any

import joblib
import numpy as np
import pandas as pd


RAIZ_PROJETO = Path(__file__).resolve().parents[1]

CAMINHO_MODELO_PADRAO = (
    RAIZ_PROJETO
    / "modelos"
    / "modelo_previsao_geracao.joblib"
)

LIMIAR_ANOMALIA_PADRAO = 4.76

VARIAVEIS_MODELO_PADRAO = [
    "irradiacao_diaria_kwh_m2",
    "temperatura_media_c",
    "latitude",
    "longitude",
    "inclinacao_graus",
    "dia_ano_seno",
    "dia_ano_cosseno",
    "orientacao",
]


def carregar_pacote_modelo(
    caminho_modelo: str | Path | None = None,
) -> dict[str, Any]:
    """Carrega e valida o pacote do modelo de produção."""

    caminho = Path(
        caminho_modelo or CAMINHO_MODELO_PADRAO
    ).resolve()

    if not caminho.exists():
        raise FileNotFoundError(
            f"Modelo não encontrado: {caminho}"
        )

    pacote = joblib.load(caminho)

    if not isinstance(pacote, dict):
        raise TypeError(
            "O arquivo do modelo não contém um pacote válido."
        )

    if "modelo" not in pacote:
        raise KeyError(
            "O pacote carregado não possui a chave 'modelo'."
        )

    return pacote


def obter_limiar_anomalia(
    pacote_modelo: dict[str, Any],
) -> float:
    """Obtém o limite percentual usado nos alertas."""

    return float(
        pacote_modelo.get(
            "limiar_anomalia_pct",
            pacote_modelo.get(
                "limiar_anomalia_percentual",
                LIMIAR_ANOMALIA_PADRAO,
            ),
        )
    )


def preparar_entrada_modelo(
    dados: pd.DataFrame,
    variaveis_modelo: list[str],
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Valida os dados e cria as variáveis sazonais."""

    dados_tratados = dados.copy()

    colunas_obrigatorias = [
        "data",
        "latitude",
        "longitude",
        "potencia_instalada_kwp",
        "inclinacao_graus",
        "orientacao",
        "irradiacao_diaria_kwh_m2",
        "temperatura_media_c",
    ]

    colunas_ausentes = [
        coluna
        for coluna in colunas_obrigatorias
        if coluna not in dados_tratados.columns
    ]

    if colunas_ausentes:
        raise ValueError(
            "Colunas obrigatórias ausentes: "
            + ", ".join(colunas_ausentes)
        )

    dados_tratados["data"] = pd.to_datetime(
        dados_tratados["data"],
        errors="coerce",
    )

    if dados_tratados["data"].isna().any():
        raise ValueError(
            "Existem datas ausentes ou inválidas."
        )

    colunas_numericas = [
        "latitude",
        "longitude",
        "potencia_instalada_kwp",
        "inclinacao_graus",
        "irradiacao_diaria_kwh_m2",
        "temperatura_media_c",
    ]

    for coluna in colunas_numericas:
        dados_tratados[coluna] = pd.to_numeric(
            dados_tratados[coluna],
            errors="coerce",
        )

    colunas_numericas_invalidas = [
        coluna
        for coluna in colunas_numericas
        if dados_tratados[coluna].isna().any()
    ]

    if colunas_numericas_invalidas:
        raise ValueError(
            "Existem valores ausentes ou inválidos em: "
            + ", ".join(colunas_numericas_invalidas)
        )

    if (
        dados_tratados["potencia_instalada_kwp"] <= 0
    ).any():
        raise ValueError(
            "A potência instalada deve ser maior que zero."
        )

    if (
        dados_tratados["irradiacao_diaria_kwh_m2"] < 0
    ).any():
        raise ValueError(
            "A irradiação solar não pode ser negativa."
        )

    dados_tratados["orientacao"] = (
        dados_tratados["orientacao"]
        .astype("string")
        .str.strip()
        .str.title()
    )

    if dados_tratados["orientacao"].isna().any():
        raise ValueError(
            "Existem orientações ausentes."
        )

    dia_ano = (
        dados_tratados["data"]
        .dt.strftime("%j")
        .astype(int)
    )

    dados_tratados["dia_ano_seno"] = np.sin(
        2 * np.pi * dia_ano / 365.25
    )

    dados_tratados["dia_ano_cosseno"] = np.cos(
        2 * np.pi * dia_ano / 365.25
    )

    variaveis_ausentes = [
        coluna
        for coluna in variaveis_modelo
        if coluna not in dados_tratados.columns
    ]

    if variaveis_ausentes:
        raise ValueError(
            "Não foi possível preparar as variáveis: "
            + ", ".join(variaveis_ausentes)
        )

    entrada_modelo = dados_tratados[
        variaveis_modelo
    ].copy()

    return dados_tratados, entrada_modelo


def prever_arranjos(
    dados_arranjos: pd.DataFrame,
    pacote_modelo: dict[str, Any] | None = None,
) -> pd.DataFrame:
    """Calcula a geração esperada de vários arranjos."""

    pacote = (
        pacote_modelo
        if pacote_modelo is not None
        else carregar_pacote_modelo()
    )

    variaveis_modelo = list(
        pacote.get(
            "variaveis_entrada",
            VARIAVEIS_MODELO_PADRAO,
        )
    )

    dados_tratados, entrada_modelo = (
        preparar_entrada_modelo(
            dados_arranjos,
            variaveis_modelo,
        )
    )

    previsao_normalizada = pacote[
        "modelo"
    ].predict(entrada_modelo)

    dados_tratados[
        "geracao_esperada_kwh_kwp"
    ] = np.maximum(
        previsao_normalizada,
        0,
    )

    dados_tratados["geracao_esperada_kwh"] = (
        dados_tratados[
            "geracao_esperada_kwh_kwp"
        ]
        * dados_tratados["potencia_instalada_kwp"]
    )

    if "geracao_real_kwh" not in dados_tratados:
        dados_tratados["geracao_real_kwh"] = np.nan
    else:
        dados_tratados["geracao_real_kwh"] = (
            pd.to_numeric(
                dados_tratados["geracao_real_kwh"],
                errors="coerce",
            )
        )

    dados_tratados["desvio_kwh"] = (
        dados_tratados["geracao_real_kwh"]
        - dados_tratados["geracao_esperada_kwh"]
    )

    dados_tratados["desvio_percentual"] = (
        dados_tratados["desvio_kwh"]
        .div(dados_tratados["geracao_esperada_kwh"])
        .mul(100)
        .where(
            dados_tratados["geracao_esperada_kwh"] > 0
        )
    )

    dados_tratados["deficit_percentual"] = (
        -dados_tratados["desvio_percentual"]
    ).clip(lower=0)

    limiar = obter_limiar_anomalia(pacote)

    sem_medicao = dados_tratados[
        "geracao_real_kwh"
    ].isna()

    possivel_anomalia = (
        ~sem_medicao
        & (
            dados_tratados["deficit_percentual"]
            > limiar
        )
    )

    dados_tratados["status_modelo"] = np.select(
        [
            sem_medicao,
            possivel_anomalia,
        ],
        [
            "Sem medição real",
            "Possível anomalia",
        ],
        default="Dentro do esperado",
    )

    dados_tratados["versao_modelo"] = pacote.get(
        "versao",
        "1.0.0",
    )

    dados_tratados["limiar_anomalia_pct"] = limiar

    return dados_tratados


def resumir_resultados_por_usina(
    dados_previstos: pd.DataFrame,
    limiar_percentual: float,
) -> pd.DataFrame:
    """Consolida os arranjos por usina e data."""

    colunas_obrigatorias = [
        "id_usina",
        "id_arranjo",
        "data",
        "potencia_instalada_kwp",
        "geracao_esperada_kwh",
        "geracao_real_kwh",
        "status_modelo",
    ]

    colunas_ausentes = [
        coluna
        for coluna in colunas_obrigatorias
        if coluna not in dados_previstos.columns
    ]

    if colunas_ausentes:
        raise ValueError(
            "Não foi possível consolidar os resultados. "
            "Colunas ausentes: "
            + ", ".join(colunas_ausentes)
        )

    resumo = (
        dados_previstos.groupby(
            ["id_usina", "data"],
            as_index=False,
        )
        .agg(
            quantidade_arranjos=(
                "id_arranjo",
                "nunique",
            ),
            potencia_total_kwp=(
                "potencia_instalada_kwp",
                "sum",
            ),
            geracao_esperada_kwh=(
                "geracao_esperada_kwh",
                "sum",
            ),
            geracao_real_kwh=(
                "geracao_real_kwh",
                lambda valores: valores.sum(
                    min_count=1
                ),
            ),
            arranjos_com_alerta=(
                "status_modelo",
                lambda valores: (
                    valores == "Possível anomalia"
                ).sum(),
            ),
        )
    )

    resumo["desvio_kwh"] = (
        resumo["geracao_real_kwh"]
        - resumo["geracao_esperada_kwh"]
    )

    resumo["desvio_percentual"] = (
        resumo["desvio_kwh"]
        .div(resumo["geracao_esperada_kwh"])
        .mul(100)
        .where(resumo["geracao_esperada_kwh"] > 0)
    )

    resumo["deficit_percentual"] = (
        -resumo["desvio_percentual"]
    ).clip(lower=0)

    sem_medicao = resumo["geracao_real_kwh"].isna()

    anomalia_total = (
        ~sem_medicao
        & (
            resumo["deficit_percentual"]
            > limiar_percentual
        )
    )

    alerta_em_arranjo = (
        ~sem_medicao
        & ~anomalia_total
        & (resumo["arranjos_com_alerta"] > 0)
    )

    resumo["status_usina"] = np.select(
        [
            sem_medicao,
            anomalia_total,
            alerta_em_arranjo,
        ],
        [
            "Sem medição real",
            "Possível anomalia",
            "Verificar arranjo",
        ],
        default="Dentro do esperado",
    )

    return resumo


def prever_individual(
    *,
    data: str,
    latitude: float,
    longitude: float,
    potencia_instalada_kwp: float,
    inclinacao_graus: float,
    orientacao: str,
    irradiacao_diaria_kwh_m2: float,
    temperatura_media_c: float,
    geracao_real_kwh: float | None = None,
    pacote_modelo: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Realiza uma previsão individual."""

    entrada = pd.DataFrame(
        [
            {
                "data": data,
                "latitude": latitude,
                "longitude": longitude,
                "potencia_instalada_kwp": (
                    potencia_instalada_kwp
                ),
                "inclinacao_graus": inclinacao_graus,
                "orientacao": orientacao,
                "irradiacao_diaria_kwh_m2": (
                    irradiacao_diaria_kwh_m2
                ),
                "temperatura_media_c": (
                    temperatura_media_c
                ),
                "geracao_real_kwh": geracao_real_kwh,
            }
        ]
    )

    resultado = prever_arranjos(
        entrada,
        pacote_modelo=pacote_modelo,
    )

    return resultado.iloc[0].to_dict()