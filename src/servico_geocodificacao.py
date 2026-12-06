from __future__ import annotations

import json
import os
import threading
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import pandas as pd
import requests


RAIZ_PROJETO = Path(__file__).resolve().parents[1]

URL_NOMINATIM = (
    "https://nominatim.openstreetmap.org/search"
)

CAMINHO_CACHE_PADRAO = (
    RAIZ_PROJETO
    / "data"
    / "cache"
    / "geocodificacao.json"
)

INTERVALO_MINIMO_REQUISICOES = 1.1
MAXIMO_ENDERECOS_NOVOS_POR_LOTE = 20
TIMEOUT_REQUISICAO = 30

ATRIBUICAO_OSM = (
    "Geocodificação © OpenStreetMap contributors"
)

_BLOQUEIO_REQUISICAO = threading.Lock()
_ULTIMA_REQUISICAO = 0.0


class ErroGeocodificacao(RuntimeError):
    """Erro relacionado à conversão de endereços."""


def normalizar_endereco(endereco: str) -> str:
    """Padroniza o endereço utilizado como chave do cache."""

    if endereco is None or pd.isna(endereco):
        raise ValueError(
            "O endereço não foi informado."
        )

    endereco_normalizado = " ".join(
        str(endereco).strip().split()
    )

    if not endereco_normalizado:
        raise ValueError(
            "O endereço não foi informado."
        )

    return endereco_normalizado.casefold()


def carregar_cache_geocodificacao(
    caminho_cache: str | Path = CAMINHO_CACHE_PADRAO,
) -> dict[str, dict[str, Any]]:
    """Carrega o cache persistente de endereços."""

    caminho = Path(caminho_cache)

    if not caminho.exists():
        return {}

    try:
        return json.loads(
            caminho.read_text(
                encoding="utf-8"
            )
        )
    except (OSError, json.JSONDecodeError) as erro:
        raise ErroGeocodificacao(
            "Não foi possível carregar o cache "
            "de geocodificação."
        ) from erro


def salvar_cache_geocodificacao(
    cache: dict[str, dict[str, Any]],
    caminho_cache: str | Path = CAMINHO_CACHE_PADRAO,
) -> None:
    """Salva o cache de forma segura."""

    caminho = Path(caminho_cache)
    caminho.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    caminho_temporario = caminho.with_suffix(
        ".tmp"
    )

    caminho_temporario.write_text(
        json.dumps(
            cache,
            ensure_ascii=False,
            indent=2,
        ),
        encoding="utf-8",
    )

    caminho_temporario.replace(caminho)


def aguardar_limite_requisicao() -> None:
    """Garante no máximo uma requisição por segundo."""

    global _ULTIMA_REQUISICAO

    with _BLOQUEIO_REQUISICAO:
        agora = time.monotonic()

        tempo_decorrido = (
            agora - _ULTIMA_REQUISICAO
        )

        tempo_restante = (
            INTERVALO_MINIMO_REQUISICOES
            - tempo_decorrido
        )

        if tempo_restante > 0:
            time.sleep(tempo_restante)

        _ULTIMA_REQUISICAO = time.monotonic()


def consultar_nominatim(
    endereco: str,
    sessao: requests.Session | None = None,
) -> dict[str, Any]:
    """Consulta um endereço no Nominatim."""

    endereco_limpo = " ".join(
        str(endereco).strip().split()
    )

    if not endereco_limpo:
        raise ValueError(
            "O endereço não foi informado."
        )

    parametros = {
        "q": endereco_limpo,
        "format": "jsonv2",
        "limit": 1,
        "addressdetails": 1,
        "countrycodes": "br",
    }

    email_contato = os.getenv(
        "NOMINATIM_EMAIL"
    )

    if email_contato:
        parametros["email"] = email_contato

    identificacao = os.getenv(
        "NOMINATIM_USER_AGENT",
        "solar-analytics-portfolio/1.0",
    )

    cabecalhos = {
        "User-Agent": identificacao,
        "Accept-Language": "pt-BR,pt;q=0.9",
    }

    sessao_local = sessao is None
    cliente = sessao or requests.Session()

    aguardar_limite_requisicao()

    try:
        resposta = cliente.get(
            URL_NOMINATIM,
            params=parametros,
            headers=cabecalhos,
            timeout=TIMEOUT_REQUISICAO,
        )

        resposta.raise_for_status()
        resultados = resposta.json()

    except requests.RequestException as erro:
        raise ErroGeocodificacao(
            "Não foi possível consultar o endereço: "
            f"{endereco_limpo}"
        ) from erro

    except ValueError as erro:
        raise ErroGeocodificacao(
            "O serviço de geocodificação retornou "
            "uma resposta inválida."
        ) from erro

    finally:
        if sessao_local:
            cliente.close()

    if not resultados:
        raise ErroGeocodificacao(
            "Nenhum resultado foi encontrado para: "
            f"{endereco_limpo}"
        )

    primeiro_resultado = resultados[0]

    try:
        latitude = float(
            primeiro_resultado["lat"]
        )
        longitude = float(
            primeiro_resultado["lon"]
        )
    except (KeyError, TypeError, ValueError) as erro:
        raise ErroGeocodificacao(
            "O resultado encontrado não contém "
            "coordenadas válidas."
        ) from erro

    return {
        "latitude": latitude,
        "longitude": longitude,
        "endereco_geocodificado": (
            primeiro_resultado.get(
                "display_name",
                endereco_limpo,
            )
        ),
        "fonte_geocodificacao": ATRIBUICAO_OSM,
        "consultado_em_utc": datetime.now(
            timezone.utc
        ).isoformat(),
    }


def geocodificar_endereco(
    endereco: str,
    *,
    cache: dict[str, dict[str, Any]] | None = None,
    sessao: requests.Session | None = None,
    caminho_cache: str | Path = CAMINHO_CACHE_PADRAO,
) -> dict[str, Any]:
    """Geocodifica um endereço utilizando cache."""

    cache_fornecido = cache is not None

    cache_utilizado = (
        cache
        if cache is not None
        else carregar_cache_geocodificacao(
            caminho_cache
        )
    )

    chave = normalizar_endereco(endereco)

    if chave in cache_utilizado:
        resultado = dict(
            cache_utilizado[chave]
        )
        resultado["resultado_cache"] = True
        return resultado

    resultado = consultar_nominatim(
        endereco,
        sessao=sessao,
    )

    cache_utilizado[chave] = resultado

    salvar_cache_geocodificacao(
        cache_utilizado,
        caminho_cache,
    )

    retorno = dict(resultado)
    retorno["resultado_cache"] = False

    return retorno


def preencher_coordenadas_por_endereco(
    dados_arranjos: pd.DataFrame,
    *,
    caminho_cache: str | Path = CAMINHO_CACHE_PADRAO,
) -> pd.DataFrame:
    """Preenche coordenadas ausentes usando os endereços."""

    dados = dados_arranjos.copy()

    colunas_necessarias = [
        "endereco",
        "latitude",
        "longitude",
    ]

    colunas_ausentes = [
        coluna
        for coluna in colunas_necessarias
        if coluna not in dados.columns
    ]

    if colunas_ausentes:
        raise ValueError(
            "Colunas necessárias para geocodificação "
            "ausentes: "
            + ", ".join(colunas_ausentes)
        )

    dados["latitude"] = pd.to_numeric(
        dados["latitude"],
        errors="coerce",
    )

    dados["longitude"] = pd.to_numeric(
        dados["longitude"],
        errors="coerce",
    )

    coordenadas_incompletas = (
        dados["latitude"].notna()
        ^ dados["longitude"].notna()
    )

    if coordenadas_incompletas.any():
        raise ValueError(
            "Latitude e longitude devem ser "
            "informadas juntas."
        )

    sem_coordenadas = (
        dados["latitude"].isna()
        & dados["longitude"].isna()
    )

    dados["endereco_geocodificado"] = pd.NA
    dados["fonte_geocodificacao"] = (
        "Coordenadas fornecidas pelo usuário"
    )
    dados["resultado_cache_geocodificacao"] = pd.NA

    if not sem_coordenadas.any():
        return dados

    enderecos_ausentes = (
        sem_coordenadas
        & (
            dados["endereco"].isna()
            | dados["endereco"]
            .astype("string")
            .str.strip()
            .eq("")
        )
    )

    if enderecos_ausentes.any():
        raise ValueError(
            "Existem registros sem coordenadas "
            "e sem endereço."
        )

    enderecos_unicos = (
        dados.loc[
            sem_coordenadas,
            "endereco",
        ]
        .astype(str)
        .map(
            lambda valor: " ".join(
                valor.strip().split()
            )
        )
        .drop_duplicates()
        .tolist()
    )

    cache = carregar_cache_geocodificacao(
        caminho_cache
    )

    novos_enderecos = [
        endereco
        for endereco in enderecos_unicos
        if normalizar_endereco(endereco)
        not in cache
    ]

    if (
        len(novos_enderecos)
        > MAXIMO_ENDERECOS_NOVOS_POR_LOTE
    ):
        raise ErroGeocodificacao(
            "O arquivo possui muitos endereços novos "
            "para o serviço público de geocodificação. "
            f"Limite permitido: "
            f"{MAXIMO_ENDERECOS_NOVOS_POR_LOTE}. "
            "Informe as coordenadas ou utilize um "
            "provedor próprio."
        )

    resultados_por_endereco = {}

    with requests.Session() as sessao:
        for endereco in enderecos_unicos:
            resultado = geocodificar_endereco(
                endereco,
                cache=cache,
                sessao=sessao,
                caminho_cache=caminho_cache,
            )

            resultados_por_endereco[
                normalizar_endereco(endereco)
            ] = resultado

    for indice in dados.index[sem_coordenadas]:
        endereco = dados.at[
            indice,
            "endereco",
        ]

        resultado = resultados_por_endereco[
            normalizar_endereco(endereco)
        ]

        dados.at[
            indice,
            "latitude",
        ] = resultado["latitude"]

        dados.at[
            indice,
            "longitude",
        ] = resultado["longitude"]

        dados.at[
            indice,
            "endereco_geocodificado",
        ] = resultado[
            "endereco_geocodificado"
        ]

        dados.at[
            indice,
            "fonte_geocodificacao",
        ] = resultado[
            "fonte_geocodificacao"
        ]

        dados.at[
            indice,
            "resultado_cache_geocodificacao",
        ] = resultado[
            "resultado_cache"
        ]

    return dados