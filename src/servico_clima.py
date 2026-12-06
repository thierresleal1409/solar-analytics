from __future__ import annotations

from datetime import timedelta
from typing import Any

import pandas as pd
import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry


URL_API_HISTORICA = (
    "https://archive-api.open-meteo.com/v1/archive"
)

URL_API_PREVISAO = (
    "https://api.open-meteo.com/v1/forecast"
)

FUSO_HORARIO_REFERENCIA = "America/Sao_Paulo"
TIMEOUT_REQUISICAO = 30
HORIZONTE_MAXIMO_PREVISAO_DIAS = 16


class ErroConsultaClimatica(RuntimeError):
    """Erro relacionado à consulta de dados climáticos."""


def criar_sessao_http() -> requests.Session:
    """Cria uma sessão com tentativas automáticas."""

    estrategia_repeticao = Retry(
        total=3,
        connect=3,
        read=3,
        status=3,
        backoff_factor=0.5,
        status_forcelist=[
            429,
            500,
            502,
            503,
            504,
        ],
        allowed_methods=frozenset(["GET"]),
        raise_on_status=False,
    )

    adaptador = HTTPAdapter(
        max_retries=estrategia_repeticao
    )

    sessao = requests.Session()

    sessao.mount(
        "https://",
        adaptador,
    )

    sessao.headers.update(
        {
            "User-Agent": (
                "solar-analytics/1.0 "
                "(previsao de geracao solar)"
            )
        }
    )

    return sessao


def validar_coordenadas(
    latitude: float,
    longitude: float,
) -> tuple[float, float]:
    """Valida e converte as coordenadas informadas."""

    try:
        latitude_convertida = float(latitude)
        longitude_convertida = float(longitude)
    except (TypeError, ValueError) as erro:
        raise ValueError(
            "Latitude e longitude devem ser numéricas."
        ) from erro

    if not -90 <= latitude_convertida <= 90:
        raise ValueError(
            "A latitude deve estar entre -90 e 90."
        )

    if not -180 <= longitude_convertida <= 180:
        raise ValueError(
            "A longitude deve estar entre -180 e 180."
        )

    return latitude_convertida, longitude_convertida


def selecionar_api_climatica(
    data_solicitada,
) -> tuple[str, str]:
    """Seleciona a API histórica ou de previsão."""

    data_convertida = pd.to_datetime(
        data_solicitada,
        errors="coerce",
    )

    if pd.isna(data_convertida):
        raise ValueError(
            "A data informada é inválida."
        )

    data_convertida = data_convertida.date()

    hoje = pd.Timestamp.now(
        tz=FUSO_HORARIO_REFERENCIA
    ).date()

    limite_historico = hoje - timedelta(days=5)
    limite_previsao = hoje + timedelta(
        days=HORIZONTE_MAXIMO_PREVISAO_DIAS
    )

    if data_convertida > limite_previsao:
        raise ValueError(
            "A data está além do horizonte máximo "
            f"de {HORIZONTE_MAXIMO_PREVISAO_DIAS} "
            "dias da previsão climática."
        )

    if data_convertida <= limite_historico:
        return (
            URL_API_HISTORICA,
            "Open-Meteo — histórico",
        )

    return (
        URL_API_PREVISAO,
        "Open-Meteo — previsão",
    )


def consultar_clima_open_meteo(
    *,
    data,
    latitude: float,
    longitude: float,
    sessao: requests.Session | None = None,
) -> dict[str, Any]:
    """Consulta temperatura e irradiação solar diária."""

    data_convertida = pd.to_datetime(
        data,
        errors="coerce",
    )

    if pd.isna(data_convertida):
        raise ValueError(
            "A data informada é inválida."
        )

    data_convertida = data_convertida.date()

    latitude, longitude = validar_coordenadas(
        latitude,
        longitude,
    )

    url_api, fonte_clima = selecionar_api_climatica(
        data_convertida
    )

    data_texto = data_convertida.isoformat()

    parametros = {
        "latitude": latitude,
        "longitude": longitude,
        "start_date": data_texto,
        "end_date": data_texto,
        "daily": (
            "temperature_2m_mean,"
            "shortwave_radiation_sum"
        ),
        "timezone": "auto",
    }

    sessao_local = sessao is None
    cliente = sessao or criar_sessao_http()

    try:
        resposta = cliente.get(
            url_api,
            params=parametros,
            timeout=TIMEOUT_REQUISICAO,
        )

        resposta.raise_for_status()

        conteudo = resposta.json()

    except requests.RequestException as erro:
        raise ErroConsultaClimatica(
            "Não foi possível consultar a Open-Meteo."
        ) from erro

    except ValueError as erro:
        raise ErroConsultaClimatica(
            "A Open-Meteo retornou uma resposta inválida."
        ) from erro

    finally:
        if sessao_local:
            cliente.close()

    dados_diarios = conteudo.get("daily", {})
    datas_retornadas = dados_diarios.get(
        "time",
        [],
    )

    if data_texto not in datas_retornadas:
        raise ErroConsultaClimatica(
            "A API não retornou dados para "
            f"{data_texto}, latitude {latitude} "
            f"e longitude {longitude}."
        )

    indice_data = datas_retornadas.index(
        data_texto
    )

    try:
        temperatura_media = dados_diarios[
            "temperature_2m_mean"
        ][indice_data]

        irradiacao_mj_m2 = dados_diarios[
            "shortwave_radiation_sum"
        ][indice_data]

    except (KeyError, IndexError) as erro:
        raise ErroConsultaClimatica(
            "A resposta não contém as variáveis "
            "climáticas esperadas."
        ) from erro

    if (
        temperatura_media is None
        or irradiacao_mj_m2 is None
    ):
        raise ErroConsultaClimatica(
            "A API retornou valores climáticos ausentes."
        )

    # Conversão de MJ/m² para kWh/m²
    irradiacao_kwh_m2 = (
        float(irradiacao_mj_m2) / 3.6
    )

    return {
        "temperatura_media_c": float(
            temperatura_media
        ),
        "irradiacao_diaria_kwh_m2": (
            irradiacao_kwh_m2
        ),
        "fonte_clima": fonte_clima,
    }


def enriquecer_arranjos_com_clima(
    dados_arranjos: pd.DataFrame,
) -> pd.DataFrame:
    """Adiciona os dados climáticos aos arranjos."""

    colunas_obrigatorias = [
        "data",
        "latitude",
        "longitude",
    ]

    colunas_ausentes = [
        coluna
        for coluna in colunas_obrigatorias
        if coluna not in dados_arranjos.columns
    ]

    if colunas_ausentes:
        raise ValueError(
            "Colunas necessárias para consulta "
            "climática ausentes: "
            + ", ".join(colunas_ausentes)
        )

    dados_enriquecidos = dados_arranjos.copy()

    dados_enriquecidos["data"] = pd.to_datetime(
        dados_enriquecidos["data"],
        errors="coerce",
    ).dt.normalize()

    dados_enriquecidos["latitude"] = (
        pd.to_numeric(
            dados_enriquecidos["latitude"],
            errors="coerce",
        )
    )

    dados_enriquecidos["longitude"] = (
        pd.to_numeric(
            dados_enriquecidos["longitude"],
            errors="coerce",
        )
    )

    registros_invalidos = (
        dados_enriquecidos[
            ["data", "latitude", "longitude"]
        ]
        .isna()
        .any(axis=1)
    )

    if registros_invalidos.any():
        linhas_invalidas = (
            dados_enriquecidos.index[
                registros_invalidos
            ]
            .to_series()
            .add(2)
            .astype(str)
            .tolist()
        )

        raise ValueError(
            "Existem registros sem data ou coordenadas. "
            "Linhas: "
            + ", ".join(linhas_invalidas)
        )

    combinacoes_climaticas = (
        dados_enriquecidos[
            ["data", "latitude", "longitude"]
        ]
        .drop_duplicates()
        .reset_index(drop=True)
    )

    resultados_climaticos = []
    sessao = criar_sessao_http()

    try:
        for registro in (
            combinacoes_climaticas.itertuples(
                index=False
            )
        ):
            clima = consultar_clima_open_meteo(
                data=registro.data,
                latitude=registro.latitude,
                longitude=registro.longitude,
                sessao=sessao,
            )

            resultados_climaticos.append(
                {
                    "data": registro.data,
                    "latitude": registro.latitude,
                    "longitude": registro.longitude,
                    **clima,
                }
            )

    finally:
        sessao.close()

    tabela_clima = pd.DataFrame(
        resultados_climaticos
    )

    resultado = dados_enriquecidos.merge(
        tabela_clima,
        on=[
            "data",
            "latitude",
            "longitude",
        ],
        how="left",
        validate="many_to_one",
    )

    colunas_climaticas = [
        "temperatura_media_c",
        "irradiacao_diaria_kwh_m2",
    ]

    if resultado[
        colunas_climaticas
    ].isna().any().any():
        raise ErroConsultaClimatica(
            "Alguns registros não receberam "
            "dados climáticos."
        )

    return resultado