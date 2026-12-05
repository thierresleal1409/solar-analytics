from __future__ import annotations

from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd


ORIENTACOES_ACEITAS = {
    "Norte",
    "Nordeste",
    "Noroeste",
}

COLUNAS_ESSENCIAIS = [
    "id_usina",
    "id_arranjo",
    "data",
    "inclinacao_graus",
    "orientacao",
]

COLUNAS_OPCIONAIS = [
    "endereco",
    "latitude",
    "longitude",
    "potencia_instalada_kwp",
    "quantidade_modulos",
    "potencia_modulo_wp",
    "geracao_real_kwh",
]

COLUNAS_ENTRADA = [
    "id_usina",
    "id_arranjo",
    "data",
    "endereco",
    "latitude",
    "longitude",
    "potencia_instalada_kwp",
    "quantidade_modulos",
    "potencia_modulo_wp",
    "inclinacao_graus",
    "orientacao",
    "geracao_real_kwh",
]


class ErroValidacaoPlanilha(ValueError):
    """Erro de preenchimento da planilha de arranjos."""


def carregar_planilha_arranjos(
    arquivo: str | Path | Any,
) -> pd.DataFrame:
    """Carrega a aba Dados de um arquivo Excel."""

    if hasattr(arquivo, "seek"):
        arquivo.seek(0)

    try:
        dados = pd.read_excel(
            arquivo,
            sheet_name="Dados",
        )
    except ValueError as erro:
        raise ErroValidacaoPlanilha(
            "Não foi possível localizar a aba 'Dados'."
        ) from erro
    except Exception as erro:
        raise ErroValidacaoPlanilha(
            "Não foi possível abrir o arquivo Excel."
        ) from erro

    dados.columns = (
        dados.columns
        .astype(str)
        .str.strip()
        .str.lower()
    )

    colunas_duplicadas = dados.columns[
        dados.columns.duplicated()
    ].tolist()

    if colunas_duplicadas:
        raise ErroValidacaoPlanilha(
            "Existem colunas duplicadas: "
            + ", ".join(colunas_duplicadas)
        )

    return dados


def validar_dados_arranjos(
    dados: pd.DataFrame,
) -> tuple[pd.DataFrame, dict[str, int]]:
    """Valida e padroniza os registros dos arranjos."""

    dados = dados.copy()

    colunas_ausentes = [
        coluna
        for coluna in COLUNAS_ESSENCIAIS
        if coluna not in dados.columns
    ]

    if colunas_ausentes:
        raise ErroValidacaoPlanilha(
            "Colunas obrigatórias ausentes: "
            + ", ".join(colunas_ausentes)
        )

    for coluna in COLUNAS_OPCIONAIS:
        if coluna not in dados.columns:
            dados[coluna] = np.nan

    dados["_linha_excel"] = dados.index + 2

    dados = dados.loc[
        ~dados[COLUNAS_ENTRADA]
        .isna()
        .all(axis=1)
    ].copy()

    if dados.empty:
        raise ErroValidacaoPlanilha(
            "A planilha não possui registros."
        )

    dados = dados[
        ["_linha_excel", *COLUNAS_ENTRADA]
    ].rename(
        columns={
            "_linha_excel": "linha_excel",
        }
    )

    erros: list[str] = []

    def registrar_erro(
        condicao: pd.Series,
        mensagem: str,
    ) -> None:
        condicao = condicao.fillna(False)

        linhas = (
            dados.loc[
                condicao,
                "linha_excel",
            ]
            .astype(int)
            .astype(str)
            .tolist()
        )

        if linhas:
            erros.append(
                f"{mensagem} Linhas: "
                + ", ".join(linhas)
                + "."
            )

    # Padronização dos textos
    for coluna in [
        "id_usina",
        "id_arranjo",
        "endereco",
        "orientacao",
    ]:
        dados[coluna] = (
            dados[coluna]
            .astype("string")
            .str.strip()
        )

        dados.loc[
            dados[coluna].isin(
                ["", "None", "nan"]
            ),
            coluna,
        ] = pd.NA

    dados["orientacao"] = (
        dados["orientacao"].str.title()
    )

    # Validação e conversão da data
    data_original = dados["data"].copy()

    data_preenchida = (
        data_original.notna()
        & data_original
        .astype("string")
        .str.strip()
        .ne("")
    )

    dados["data"] = pd.to_datetime(
        dados["data"],
        errors="coerce",
        dayfirst=True,
    ).dt.normalize()

    registrar_erro(
        ~data_preenchida | dados["data"].isna(),
        "A data está ausente ou inválida.",
    )

    # Conversão das colunas numéricas
    colunas_numericas = [
        "latitude",
        "longitude",
        "potencia_instalada_kwp",
        "quantidade_modulos",
        "potencia_modulo_wp",
        "inclinacao_graus",
        "geracao_real_kwh",
    ]

    for coluna in colunas_numericas:
        valores_originais = dados[coluna].copy()

        valores_preenchidos = (
            valores_originais.notna()
            & valores_originais
            .astype("string")
            .str.strip()
            .ne("")
        )

        dados[coluna] = pd.to_numeric(
            dados[coluna],
            errors="coerce",
        )

        registrar_erro(
            valores_preenchidos
            & dados[coluna].isna(),
            f"A coluna '{coluna}' possui valor não numérico.",
        )

    # Identificadores
    registrar_erro(
        dados["id_usina"].isna(),
        "O identificador da usina não foi informado.",
    )

    registrar_erro(
        dados["id_arranjo"].isna(),
        "O identificador do arranjo não foi informado.",
    )

    # Localização
    coordenadas_incompletas = (
        dados["latitude"].notna()
        ^ dados["longitude"].notna()
    )

    registrar_erro(
        coordenadas_incompletas,
        "Latitude e longitude devem ser informadas juntas.",
    )

    possui_coordenadas = (
        dados["latitude"].notna()
        & dados["longitude"].notna()
    )

    possui_endereco = dados["endereco"].notna()

    registrar_erro(
        ~possui_coordenadas & ~possui_endereco,
        "Informe o endereço ou as coordenadas.",
    )

    registrar_erro(
        dados["latitude"].notna()
        & ~dados["latitude"].between(-90, 90),
        "A latitude deve estar entre -90 e 90.",
    )

    registrar_erro(
        dados["longitude"].notna()
        & ~dados["longitude"].between(-180, 180),
        "A longitude deve estar entre -180 e 180.",
    )

    # Potência
    potencia_informada = (
        dados["potencia_instalada_kwp"].copy()
    )

    potencia_calculada = (
        dados["quantidade_modulos"]
        * dados["potencia_modulo_wp"]
        / 1000
    )

    preencher_potencia = (
        potencia_informada.isna()
        & potencia_calculada.notna()
    )

    dados.loc[
        preencher_potencia,
        "potencia_instalada_kwp",
    ] = potencia_calculada[preencher_potencia]

    registrar_erro(
        dados["potencia_instalada_kwp"].isna()
        | (dados["potencia_instalada_kwp"] <= 0),
        (
            "Informe uma potência instalada positiva "
            "ou a quantidade e potência dos módulos."
        ),
    )

    registrar_erro(
        dados["quantidade_modulos"].notna()
        & (dados["quantidade_modulos"] <= 0),
        "A quantidade de módulos deve ser positiva.",
    )

    registrar_erro(
        dados["quantidade_modulos"].notna()
        & (
            dados["quantidade_modulos"]
            % 1
            != 0
        ),
        "A quantidade de módulos deve ser inteira.",
    )

    registrar_erro(
        dados["potencia_modulo_wp"].notna()
        & (dados["potencia_modulo_wp"] <= 0),
        "A potência do módulo deve ser positiva.",
    )

    possui_duas_formas_de_potencia = (
        potencia_informada.notna()
        & potencia_calculada.notna()
    )

    potencia_inconsistente = (
        possui_duas_formas_de_potencia
        & ~np.isclose(
            potencia_informada,
            potencia_calculada,
            rtol=0.01,
            atol=0.01,
        )
    )

    registrar_erro(
        potencia_inconsistente,
        (
            "A potência instalada difere em mais de 1% "
            "do cálculo pelos módulos."
        ),
    )

    # Características técnicas
    registrar_erro(
        dados["inclinacao_graus"].isna()
        | ~dados["inclinacao_graus"].between(0, 90),
        "A inclinação deve estar entre 0 e 90 graus.",
    )

    registrar_erro(
        dados["orientacao"].isna(),
        "A orientação não foi informada.",
    )

    registrar_erro(
        dados["orientacao"].notna()
        & ~dados["orientacao"].isin(
            ORIENTACOES_ACEITAS
        ),
        (
            "A orientação não é reconhecida pelo "
            "modelo. Valores aceitos: Norte, "
            "Nordeste e Noroeste."
        ),
    )

    # Medição real opcional
    registrar_erro(
        dados["geracao_real_kwh"].notna()
        & (dados["geracao_real_kwh"] < 0),
        "A geração real não pode ser negativa.",
    )

    # Duplicidades
    chaves_completas = (
        dados[
            [
                "id_usina",
                "id_arranjo",
                "data",
            ]
        ]
        .notna()
        .all(axis=1)
    )

    registros_duplicados = (
        chaves_completas
        & dados.duplicated(
            subset=[
                "id_usina",
                "id_arranjo",
                "data",
            ],
            keep=False,
        )
    )

    registrar_erro(
        registros_duplicados,
        (
            "Existe mais de um registro para a mesma "
            "usina, arranjo e data."
        ),
    )

    if erros:
        raise ErroValidacaoPlanilha(
            "A planilha possui erros:\n\n- "
            + "\n- ".join(erros)
        )

    resumo = {
        "registros_validos": len(dados),
        "potencias_calculadas": int(
            preencher_potencia.sum()
        ),
        "registros_com_coordenadas": int(
            possui_coordenadas.sum()
        ),
        "enderecos_para_geocodificacao": int(
            (
                ~possui_coordenadas
                & possui_endereco
            ).sum()
        ),
        "registros_com_geracao_real": int(
            dados["geracao_real_kwh"]
            .notna()
            .sum()
        ),
    }

    return dados.reset_index(drop=True), resumo


def carregar_e_validar_planilha_arranjos(
    arquivo: str | Path | Any,
) -> tuple[pd.DataFrame, dict[str, int]]:
    """Carrega, valida e devolve a planilha padronizada."""

    dados = carregar_planilha_arranjos(arquivo)

    return validar_dados_arranjos(dados)