from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any

import pandas as pd

from src.servico_clima import (
    enriquecer_arranjos_com_clima,
)
from src.servico_excel import gerar_excel_resultados
from src.servico_geocodificacao import (
    preencher_coordenadas_por_endereco,
)
from src.servico_modelo import (
    carregar_pacote_modelo,
    obter_limiar_anomalia,
    prever_arranjos,
    resumir_resultados_por_usina,
)
from src.validacao_arranjos import (
    carregar_e_validar_planilha_arranjos,
)


@dataclass
class ResultadoProcessamento:
    """Resultado completo do processamento em lote."""

    dados_validados: pd.DataFrame
    resultados_arranjos: pd.DataFrame
    resumo_usinas: pd.DataFrame
    resumo_validacao: dict[str, int]
    resumo_processamento: dict[str, Any]
    arquivo_excel: bytes


def criar_resumo_processamento(
    resultados_arranjos: pd.DataFrame,
    resumo_usinas: pd.DataFrame,
) -> dict[str, Any]:
    """Calcula os principais indicadores do lote."""

    geracao_real_total = (
        resultados_arranjos[
            "geracao_real_kwh"
        ].sum(min_count=1)
    )

    geracao_esperada_total = (
        resultados_arranjos[
            "geracao_esperada_kwh"
        ].sum()
    )

    if (
        pd.notna(geracao_real_total)
        and geracao_esperada_total > 0
    ):
        desvio_total_percentual = (
            (
                geracao_real_total
                - geracao_esperada_total
            )
            / geracao_esperada_total
            * 100
        )
    else:
        desvio_total_percentual = None

    return {
        "registros_processados": len(
            resultados_arranjos
        ),
        "usinas_processadas": (
            resultados_arranjos[
                "id_usina"
            ].nunique()
        ),
        "arranjos_processados": (
            resultados_arranjos[
                "id_arranjo"
            ].nunique()
        ),
        "datas_processadas": (
            resultados_arranjos[
                "data"
            ].nunique()
        ),
        "potencia_total_kwp": float(
            resultados_arranjos[
                "potencia_instalada_kwp"
            ].sum()
        ),
        "geracao_esperada_total_kwh": float(
            geracao_esperada_total
        ),
        "geracao_real_total_kwh": (
            float(geracao_real_total)
            if pd.notna(geracao_real_total)
            else None
        ),
        "desvio_total_percentual": (
            float(desvio_total_percentual)
            if desvio_total_percentual is not None
            else None
        ),
        "arranjos_com_alerta": int(
            (
                resultados_arranjos[
                    "status_modelo"
                ]
                == "Possível anomalia"
            ).sum()
        ),
        "usinas_com_alerta": int(
            resumo_usinas[
                "status_usina"
            ]
            .isin(
                [
                    "Possível anomalia",
                    "Verificar arranjo",
                ]
            )
            .sum()
        ),
    }


def processar_planilha_arranjos(
    arquivo: str | Path | Any,
    *,
    pacote_modelo: dict[str, Any] | None = None,
) -> ResultadoProcessamento:
    """Executa todo o pipeline de previsão em lote."""

    dados_validados, resumo_validacao = (
        carregar_e_validar_planilha_arranjos(
            arquivo
        )
    )

    dados_com_coordenadas = (
        preencher_coordenadas_por_endereco(
            dados_validados
        )
    )

    dados_com_clima = (
        enriquecer_arranjos_com_clima(
            dados_com_coordenadas
        )
    )

    pacote = (
        pacote_modelo
        if pacote_modelo is not None
        else carregar_pacote_modelo()
    )

    resultados_arranjos = prever_arranjos(
        dados_com_clima,
        pacote_modelo=pacote,
    )

    limiar_anomalia = obter_limiar_anomalia(
        pacote
    )

    resumo_usinas = resumir_resultados_por_usina(
        resultados_arranjos,
        limiar_percentual=limiar_anomalia,
    )

    resumo_processamento = (
        criar_resumo_processamento(
            resultados_arranjos,
            resumo_usinas,
        )
    )

    combinacoes_climaticas = (
        resultados_arranjos[
            ["data", "latitude", "longitude"]
        ]
        .drop_duplicates()
        .shape[0]
    )

    enderecos_geocodificados = int(
        resultados_arranjos[
            "endereco_geocodificado"
        ]
        .notna()
        .sum()
    )

    metadados_excel = {
        "Versão do modelo": pacote.get(
            "versao",
            "1.0.0",
        ),
        "Limiar de anomalia": (
            f"{limiar_anomalia:.2f}%"
        ),
        "Consultas climáticas únicas": (
            combinacoes_climaticas
        ),
        "Endereços geocodificados": (
            enderecos_geocodificados
        ),
        "Geração esperada total": (
            f"{resumo_processamento['geracao_esperada_total_kwh']:.2f} kWh"
        ),
    }

    arquivo_excel = gerar_excel_resultados(
        resultados_arranjos,
        resumo_usinas,
        metadados=metadados_excel,
    )

    return ResultadoProcessamento(
        dados_validados=dados_validados,
        resultados_arranjos=(
            resultados_arranjos
        ),
        resumo_usinas=resumo_usinas,
        resumo_validacao=resumo_validacao,
        resumo_processamento=(
            resumo_processamento
        ),
        arquivo_excel=arquivo_excel,
    )