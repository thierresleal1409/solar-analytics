from __future__ import annotations

from datetime import datetime
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
import plotly.graph_objects as go
from jinja2 import (
    Environment,
    FileSystemLoader,
    select_autoescape,
)
from plotly.io import to_html
from plotly.offline import get_plotlyjs


RAIZ_PROJETO = Path(__file__).resolve().parents[1]

PASTA_TEMPLATES = RAIZ_PROJETO / "templates"

NOME_TEMPLATE = "relatorio_processamento.html"

COR_AZUL = "#1F4E78"
COR_LARANJA = "#F59E0B"
COR_VERDE = "#15803D"
COR_VERMELHO = "#B91C1C"
COR_CINZA = "#64748B"

CORES_STATUS = {
    "Dentro do esperado": COR_VERDE,
    "Possível anomalia": COR_VERMELHO,
    "Verificar arranjo": COR_LARANJA,
    "Sem medição real": COR_CINZA,
}


def formatar_numero_br(
    valor,
    casas: int = 2,
) -> str:
    """Formata números no padrão brasileiro."""

    if valor is None or pd.isna(valor):
        return "—"

    texto = f"{float(valor):,.{casas}f}"

    return (
        texto
        .replace(",", "_")
        .replace(".", ",")
        .replace("_", ".")
    )


def formatar_energia(valor) -> str:
    """Formata energia em kWh."""

    if valor is None or pd.isna(valor):
        return "Não informada"

    return f"{formatar_numero_br(valor)} kWh"


def formatar_potencia(valor) -> str:
    """Formata potência em kWp."""

    return f"{formatar_numero_br(valor)} kWp"


def formatar_percentual(
    valor,
    incluir_sinal: bool = False,
) -> str:
    """Formata percentuais."""

    if valor is None or pd.isna(valor):
        return "—"

    sinal = ""

    if incluir_sinal and float(valor) > 0:
        sinal = "+"

    return (
        f"{sinal}{formatar_numero_br(valor)}%"
    )


def obter_limiar(
    resultados_arranjos: pd.DataFrame,
) -> float:
    """Obtém o limite de anomalia dos resultados."""

    if (
        "limiar_anomalia_pct"
        in resultados_arranjos.columns
    ):
        valores = (
            resultados_arranjos[
                "limiar_anomalia_pct"
            ]
            .dropna()
        )

        if not valores.empty:
            return float(valores.iloc[0])

    return 4.76


def agregar_desempenho(
    dados: pd.DataFrame,
    chaves: list[str],
    limiar: float,
) -> pd.DataFrame:
    """Agrega resultados mantendo comparações coerentes."""

    registros = []

    agrupamento = dados.groupby(
        chaves,
        dropna=False,
        sort=True,
    )

    for chave, grupo in agrupamento:
        if not isinstance(chave, tuple):
            chave = (chave,)

        registro = dict(
            zip(chaves, chave)
        )

        possui_medicao = (
            grupo["geracao_real_kwh"].notna()
        )

        quantidade_medicoes = int(
            possui_medicao.sum()
        )

        geracao_esperada_total = float(
            grupo["geracao_esperada_kwh"].sum()
        )

        if quantidade_medicoes:
            geracao_real = float(
                grupo.loc[
                    possui_medicao,
                    "geracao_real_kwh",
                ].sum()
            )

            geracao_esperada_comparavel = float(
                grupo.loc[
                    possui_medicao,
                    "geracao_esperada_kwh",
                ].sum()
            )

            desvio_percentual = (
                (
                    geracao_real
                    - geracao_esperada_comparavel
                )
                / geracao_esperada_comparavel
                * 100
                if geracao_esperada_comparavel > 0
                else np.nan
            )
        else:
            geracao_real = np.nan
            geracao_esperada_comparavel = np.nan
            desvio_percentual = np.nan

        alertas = int(
            (
                grupo["status_modelo"]
                == "Possível anomalia"
            ).sum()
        )

        if quantidade_medicoes == 0:
            status = "Sem medição real"
        elif (
            pd.notna(desvio_percentual)
            and desvio_percentual < -limiar
        ):
            status = "Possível anomalia"
        elif alertas > 0:
            status = "Verificar arranjo"
        else:
            status = "Dentro do esperado"

        if "data" in grupo.columns:
            potencia_total = float(
                grupo.groupby("data")[
                    "potencia_instalada_kwp"
                ]
                .sum()
                .max()
            )
        else:
            potencia_total = float(
                grupo["potencia_instalada_kwp"]
                .sum()
            )

        registro.update(
            {
                "quantidade_arranjos": (
                    grupo[
                        [
                            "id_usina",
                            "id_arranjo",
                        ]
                    ]
                    .drop_duplicates()
                    .shape[0]
                ),
                "quantidade_registros": len(grupo),
                "quantidade_medicoes": (
                    quantidade_medicoes
                ),
                "cobertura_medicoes_pct": (
                    quantidade_medicoes
                    / len(grupo)
                    * 100
                ),
                "potencia_total_kwp": potencia_total,
                "geracao_esperada_total_kwh": (
                    geracao_esperada_total
                ),
                "geracao_esperada_comparavel_kwh": (
                    geracao_esperada_comparavel
                ),
                "geracao_real_kwh": geracao_real,
                "desvio_percentual": (
                    desvio_percentual
                ),
                "arranjos_com_alerta": alertas,
                "status": status,
            }
        )

        registros.append(registro)

    return pd.DataFrame(registros)


def calcular_metricas(
    dados: pd.DataFrame,
) -> dict[str, Any]:
    """Calcula os indicadores gerais do relatório."""

    possui_medicao = (
        dados["geracao_real_kwh"].notna()
    )

    quantidade_medicoes = int(
        possui_medicao.sum()
    )

    geracao_esperada_total = float(
        dados["geracao_esperada_kwh"].sum()
    )

    if quantidade_medicoes:
        geracao_real_total = float(
            dados.loc[
                possui_medicao,
                "geracao_real_kwh",
            ].sum()
        )

        geracao_esperada_comparavel = float(
            dados.loc[
                possui_medicao,
                "geracao_esperada_kwh",
            ].sum()
        )

        desvio_total_percentual = (
            (
                geracao_real_total
                - geracao_esperada_comparavel
            )
            / geracao_esperada_comparavel
            * 100
            if geracao_esperada_comparavel > 0
            else None
        )
    else:
        geracao_real_total = None
        geracao_esperada_comparavel = None
        desvio_total_percentual = None

    potencia_total = float(
        dados.groupby(
            ["id_usina", "id_arranjo"]
        )["potencia_instalada_kwp"]
        .max()
        .sum()
    )

    return {
        "registros": len(dados),
        "usinas": dados["id_usina"].nunique(),
        "arranjos": (
            dados[
                ["id_usina", "id_arranjo"]
            ]
            .drop_duplicates()
            .shape[0]
        ),
        "datas": dados["data"].nunique(),
        "potencia_total_kwp": potencia_total,
        "geracao_esperada_total_kwh": (
            geracao_esperada_total
        ),
        "geracao_esperada_comparavel_kwh": (
            geracao_esperada_comparavel
        ),
        "geracao_real_total_kwh": (
            geracao_real_total
        ),
        "desvio_total_percentual": (
            desvio_total_percentual
        ),
        "cobertura_medicoes_pct": (
            quantidade_medicoes
            / len(dados)
            * 100
        ),
        "arranjos_com_alerta": int(
            (
                dados["status_modelo"]
                == "Possível anomalia"
            ).sum()
        ),
    }


def criar_indicadores(
    metricas: dict[str, Any],
) -> list[dict[str, str]]:
    """Cria os cartões exibidos no relatório."""

    return [
        {
            "rotulo": "Potência analisada",
            "valor": formatar_potencia(
                metricas["potencia_total_kwp"]
            ),
            "detalhe": (
                f"{metricas['usinas']} usinas e "
                f"{metricas['arranjos']} arranjos"
            ),
        },
        {
            "rotulo": "Geração esperada",
            "valor": formatar_energia(
                metricas[
                    "geracao_esperada_total_kwh"
                ]
            ),
            "detalhe": (
                f"{metricas['datas']} "
                + (
                    "data processada"
                    if metricas["datas"] == 1
                    else "datas processadas"
                )
            ),
        },
        {
            "rotulo": "Geração real registrada",
            "valor": formatar_energia(
                metricas[
                    "geracao_real_total_kwh"
                ]
            ),
            "detalhe": (
                "Cobertura de medições: "
                + formatar_percentual(
                    metricas[
                        "cobertura_medicoes_pct"
                    ]
                )
            ),
        },
        {
            "rotulo": "Desvio consolidado",
            "valor": formatar_percentual(
                metricas[
                    "desvio_total_percentual"
                ],
                incluir_sinal=True,
            ),
            "detalhe": (
                "Calculado somente sobre registros "
                "com medição real"
            ),
        },
        {
            "rotulo": "Alertas do modelo",
            "valor": str(
                metricas["arranjos_com_alerta"]
            ),
            "detalhe": (
                "Arranjos acima do limite de anomalia"
            ),
        },
        {
            "rotulo": "Registros processados",
            "valor": str(metricas["registros"]),
            "detalhe": (
                "Linhas válidas após o processamento"
            ),
        },
    ]


def criar_analises(
    dados: pd.DataFrame,
    metricas: dict[str, Any],
    resumo_usinas: pd.DataFrame,
    limiar: float,
) -> list[dict[str, str]]:
    """Gera textos analíticos baseados nos resultados."""

    analises = []

    desvio_total = metricas[
        "desvio_total_percentual"
    ]

    if desvio_total is None:
        analises.append(
            {
                "titulo": "Previsão sem medição real",
                "texto": (
                    "A planilha não contém medições "
                    "reais. O relatório apresenta somente "
                    "a geração esperada."
                ),
                "classe": "",
            }
        )
    elif desvio_total < -limiar:
        analises.append(
            {
                "titulo": "Desempenho abaixo da referência",
                "texto": (
                    "A geração real ficou "
                    f"{formatar_percentual(abs(desvio_total))} "
                    "abaixo da geração esperada nos "
                    "registros medidos."
                ),
                "classe": "critica",
            }
        )
    elif desvio_total < 0:
        analises.append(
            {
                "titulo": "Variação dentro do limite",
                "texto": (
                    "A geração real ficou "
                    f"{formatar_percentual(abs(desvio_total))} "
                    "abaixo do esperado, permanecendo "
                    f"dentro do limite de {limiar:.2f}%."
                ),
                "classe": "positiva",
            }
        )
    else:
        analises.append(
            {
                "titulo": "Geração acima da referência",
                "texto": (
                    "A geração real ficou "
                    f"{formatar_percentual(desvio_total)} "
                    "acima da geração esperada."
                ),
                "classe": "positiva",
            }
        )

    quantidade_alertas = metricas[
        "arranjos_com_alerta"
    ]

    if quantidade_alertas:
        analises.append(
            {
                "titulo": "Arranjos para investigação",
                "texto": (
                    f"Foram identificados "
                    f"{quantidade_alertas} arranjos "
                    "com déficit superior ao limite "
                    f"de {formatar_percentual(limiar)}."
                ),
                "classe": "critica",
            }
        )
    else:
        analises.append(
            {
                "titulo": "Nenhum alerta identificado",
                "texto": (
                    "Nenhum arranjo com medição real "
                    "ultrapassou o limite de anomalia."
                ),
                "classe": "positiva",
            }
        )

    cobertura = metricas[
        "cobertura_medicoes_pct"
    ]

    if cobertura < 100:
        analises.append(
            {
                "titulo": "Cobertura parcial de medições",
                "texto": (
                    f"{formatar_percentual(cobertura)} "
                    "dos registros possuem geração real. "
                    "Os desvios consideram somente esses "
                    "registros."
                ),
                "classe": "atencao",
            }
        )

    usinas_com_medicao = resumo_usinas.loc[
        resumo_usinas[
            "desvio_percentual"
        ].notna()
    ]

    if not usinas_com_medicao.empty:
        pior_usina = (
            usinas_com_medicao.sort_values(
                "desvio_percentual"
            ).iloc[0]
        )

        if pior_usina["desvio_percentual"] < 0:
            analises.append(
                {
                    "titulo": "Maior déficit relativo",
                    "texto": (
                        f"A usina "
                        f"{pior_usina['id_usina']} "
                        "apresentou o maior déficit, com "
                        f"{formatar_percentual(abs(pior_usina['desvio_percentual']))} "
                        "abaixo do esperado."
                    ),
                    "classe": (
                        "critica"
                        if pior_usina[
                            "desvio_percentual"
                        ] < -limiar
                        else "atencao"
                    ),
                }
            )

    participacao = (
        resumo_usinas[
            "geracao_esperada_total_kwh"
        ]
        / resumo_usinas[
            "geracao_esperada_total_kwh"
        ].sum()
        * 100
    )

    if not participacao.empty:
        indice_maior = participacao.idxmax()
        maior_usina = resumo_usinas.loc[
            indice_maior
        ]

        analises.append(
            {
                "titulo": "Maior participação esperada",
                "texto": (
                    f"A usina "
                    f"{maior_usina['id_usina']} "
                    "representa "
                    f"{formatar_percentual(participacao.loc[indice_maior])} "
                    "da geração esperada no período."
                ),
                "classe": "",
            }
        )

    return analises


def aplicar_layout_grafico(
    figura: go.Figure,
    *,
    titulo_eixo_x: str = "",
    titulo_eixo_y: str = "",
) -> None:
    """Aplica o estilo comum aos gráficos."""

    figura.update_layout(
        template="plotly_white",
        height=380,
        margin={
            "l": 55,
            "r": 25,
            "t": 25,
            "b": 65,
        },
        font={
            "family": (
                "Inter, Segoe UI, Arial, sans-serif"
            ),
            "color": "#102A43",
        },
        paper_bgcolor="white",
        plot_bgcolor="white",
        hovermode="closest",
        legend={
            "orientation": "h",
            "yanchor": "bottom",
            "y": 1.02,
            "xanchor": "left",
            "x": 0,
        },
        xaxis_title=titulo_eixo_x,
        yaxis_title=titulo_eixo_y,
    )

    figura.update_xaxes(
        showgrid=False,
        zeroline=False,
    )

    figura.update_yaxes(
        gridcolor="#E6EDF3",
        zerolinecolor="#CBD5E1",
    )


def figura_para_html(
    figura: go.Figure,
) -> str:
    """Converte uma figura Plotly em fragmento HTML."""

    return to_html(
        figura,
        full_html=False,
        include_plotlyjs=False,
        config={
            "displayModeBar": False,
            "responsive": True,
        },
    )


def criar_graficos(
    dados: pd.DataFrame,
    resumo_usinas: pd.DataFrame,
    resumo_diario: pd.DataFrame,
) -> list[dict[str, Any]]:
    """Cria os gráficos adaptativos do relatório."""

    graficos = []

    possui_medicao = (
        resumo_usinas["quantidade_medicoes"] > 0
    )

    comparativo = resumo_usinas.loc[
        possui_medicao
    ].copy()

    figura_comparacao = go.Figure()

    if not comparativo.empty:
        figura_comparacao.add_trace(
            go.Bar(
                name="Geração esperada",
                x=comparativo["id_usina"],
                y=comparativo[
                    "geracao_esperada_comparavel_kwh"
                ],
                marker_color=COR_AZUL,
                hovertemplate=(
                    "%{x}<br>Esperada: "
                    "%{y:,.2f} kWh<extra></extra>"
                ),
            )
        )

        figura_comparacao.add_trace(
            go.Bar(
                name="Geração real",
                x=comparativo["id_usina"],
                y=comparativo[
                    "geracao_real_kwh"
                ],
                marker_color=COR_LARANJA,
                hovertemplate=(
                    "%{x}<br>Real: "
                    "%{y:,.2f} kWh<extra></extra>"
                ),
            )
        )

        subtitulo_comparacao = (
            "Considera somente registros com "
            "medição real."
        )
    else:
        figura_comparacao.add_trace(
            go.Bar(
                name="Geração esperada",
                x=resumo_usinas["id_usina"],
                y=resumo_usinas[
                    "geracao_esperada_total_kwh"
                ],
                marker_color=COR_AZUL,
                hovertemplate=(
                    "%{x}<br>Esperada: "
                    "%{y:,.2f} kWh<extra></extra>"
                ),
            )
        )

        subtitulo_comparacao = (
            "Distribuição da geração esperada."
        )

    aplicar_layout_grafico(
        figura_comparacao,
        titulo_eixo_x="Usina",
        titulo_eixo_y="Geração (kWh)",
    )

    figura_comparacao.update_layout(
        barmode="group"
    )

    graficos.append(
        {
            "titulo": "Geração esperada x real",
            "subtitulo": subtitulo_comparacao,
            "html": figura_para_html(
                figura_comparacao
            ),
            "largura_total": True,
        }
    )

    desvios = resumo_usinas.loc[
        resumo_usinas[
            "desvio_percentual"
        ].notna()
    ].sort_values(
        "desvio_percentual"
    )

    if not desvios.empty:
        valores_desvio = (
            desvios["desvio_percentual"]
            .astype(float)
            .tolist()
        )

        cores_desvio = [
            (
                COR_VERMELHO
                if valor < 0
                else COR_VERDE
            )
            for valor in valores_desvio
        ]

        figura_desvios = go.Figure(
            go.Bar(
                x=valores_desvio,
                y=desvios["id_usina"],
                orientation="h",
                marker_color=cores_desvio,
                text=[
                    formatar_percentual(
                        valor,
                        incluir_sinal=True,
                    )
                    for valor in valores_desvio
                ],
                textposition="outside",
                cliponaxis=False,
                hovertemplate=(
                    "%{y}<br>Desvio: "
                    "%{x:.2f}%<extra></extra>"
                ),
            )
        )

        aplicar_layout_grafico(
            figura_desvios,
            titulo_eixo_x="Desvio (%)",
            titulo_eixo_y="Usina",
        )

        maior_magnitude = max(
            max(abs(valor) for valor in valores_desvio),
            1.0,
        )
        margem_horizontal = maior_magnitude * 0.35

        figura_desvios.update_xaxes(
            range=[
                min(min(valores_desvio), 0.0)
                - margem_horizontal,
                max(max(valores_desvio), 0.0)
                + margem_horizontal,
            ],
            automargin=True,
        )
        figura_desvios.update_yaxes(automargin=True)
        figura_desvios.update_layout(
            margin=dict(l=90, r=60, t=20, b=60)
        )

        figura_desvios.add_vline(
            x=0,
            line_dash="dash",
            line_color=COR_CINZA,
        )

        graficos.append(
            {
                "titulo": "Desvio por usina",
                "subtitulo": (
                    "Valores negativos representam "
                    "geração abaixo da referência."
                ),
                "html": figura_para_html(
                    figura_desvios
                ),
                "largura_total": False,
            }
        )

    distribuicao_status = (
        dados["status_modelo"]
        .value_counts()
        .rename_axis("status")
        .reset_index(name="quantidade")
    )

    figura_status = go.Figure(
        go.Pie(
            labels=distribuicao_status["status"],
            values=distribuicao_status[
                "quantidade"
            ],
            hole=0.58,
            marker={
                "colors": [
                    CORES_STATUS.get(
                        status,
                        COR_CINZA,
                    )
                    for status in distribuicao_status[
                        "status"
                    ]
                ]
            },
            textinfo="label+value",
            hovertemplate=(
                "%{label}<br>Registros: "
                "%{value}<br>%{percent}"
                "<extra></extra>"
            ),
        )
    )

    figura_status.update_layout(
        height=380,
        margin={
            "l": 20,
            "r": 20,
            "t": 25,
            "b": 20,
        },
        showlegend=False,
        font={
            "family": (
                "Inter, Segoe UI, Arial, sans-serif"
            )
        },
    )

    graficos.append(
        {
            "titulo": "Distribuição dos status",
            "subtitulo": (
                "Classificação de todos os arranjos "
                "processados."
            ),
            "html": figura_para_html(
                figura_status
            ),
            "largura_total": False,
        }
    )

    if dados["data"].nunique() > 1:
        figura_temporal = go.Figure()

        if (
            resumo_diario[
                "quantidade_medicoes"
            ].sum()
            > 0
        ):
            figura_temporal.add_trace(
                go.Scatter(
                    name="Esperada",
                    x=resumo_diario["data"],
                    y=resumo_diario[
                        "geracao_esperada_comparavel_kwh"
                    ],
                    mode="lines+markers",
                    line={
                        "color": COR_AZUL,
                        "width": 3,
                    },
                )
            )

            figura_temporal.add_trace(
                go.Scatter(
                    name="Real",
                    x=resumo_diario["data"],
                    y=resumo_diario[
                        "geracao_real_kwh"
                    ],
                    mode="lines+markers",
                    line={
                        "color": COR_LARANJA,
                        "width": 3,
                    },
                )
            )
        else:
            figura_temporal.add_trace(
                go.Scatter(
                    name="Esperada",
                    x=resumo_diario["data"],
                    y=resumo_diario[
                        "geracao_esperada_total_kwh"
                    ],
                    mode="lines+markers",
                    line={
                        "color": COR_AZUL,
                        "width": 3,
                    },
                )
            )

        aplicar_layout_grafico(
            figura_temporal,
            titulo_eixo_x="Data",
            titulo_eixo_y="Geração (kWh)",
        )

        graficos.append(
            {
                "titulo": "Evolução temporal",
                "subtitulo": (
                    "Comportamento diário no período "
                    "analisado."
                ),
                "html": figura_para_html(
                    figura_temporal
                ),
                "largura_total": True,
            }
        )

    elif dados["geracao_real_kwh"].notna().any():
        pontos = dados.loc[
            dados["geracao_real_kwh"].notna()
        ]

        figura_dispersao = go.Figure()

        figura_dispersao.add_trace(
            go.Scatter(
                x=pontos["geracao_esperada_kwh"],
                y=pontos["geracao_real_kwh"],
                mode="markers",
                marker={
                    "size": 10,
                    "color": COR_LARANJA,
                    "line": {
                        "color": COR_AZUL,
                        "width": 1,
                    },
                },
                text=pontos["id_usina"],
                hovertemplate=(
                    "%{text}<br>Esperada: "
                    "%{x:,.2f} kWh<br>Real: "
                    "%{y:,.2f} kWh<extra></extra>"
                ),
                name="Arranjos",
            )
        )

        valor_minimo = min(
            pontos["geracao_esperada_kwh"].min(),
            pontos["geracao_real_kwh"].min(),
        )

        valor_maximo = max(
            pontos["geracao_esperada_kwh"].max(),
            pontos["geracao_real_kwh"].max(),
        )

        figura_dispersao.add_trace(
            go.Scatter(
                x=[valor_minimo, valor_maximo],
                y=[valor_minimo, valor_maximo],
                mode="lines",
                line={
                    "dash": "dash",
                    "color": COR_CINZA,
                },
                name="Previsão perfeita",
                hoverinfo="skip",
            )
        )

        aplicar_layout_grafico(
            figura_dispersao,
            titulo_eixo_x="Esperada (kWh)",
            titulo_eixo_y="Real (kWh)",
        )

        graficos.append(
            {
                "titulo": "Aderência à previsão",
                "subtitulo": (
                    "Quanto mais próximo da linha, menor "
                    "a diferença entre real e esperado."
                ),
                "html": figura_para_html(
                    figura_dispersao
                ),
                "largura_total": True,
            }
        )

    return graficos


def criar_tabela_resultados(
    resumo_tabela: pd.DataFrame,
) -> str:
    """Cria a tabela HTML consolidada."""

    tabela = resumo_tabela[
        [
            "id_usina",
            "data",
            "quantidade_arranjos",
            "potencia_total_kwp",
            "geracao_esperada_total_kwh",
            "geracao_real_kwh",
            "cobertura_medicoes_pct",
            "desvio_percentual",
            "arranjos_com_alerta",
            "status",
        ]
    ].copy()

    tabela["data"] = (
        pd.to_datetime(tabela["data"])
        .dt.strftime("%d/%m/%Y")
    )

    tabela["potencia_total_kwp"] = (
        tabela["potencia_total_kwp"]
        .map(formatar_numero_br)
    )

    tabela["geracao_esperada_total_kwh"] = (
        tabela["geracao_esperada_total_kwh"]
        .map(formatar_numero_br)
    )

    tabela["geracao_real_kwh"] = (
        tabela["geracao_real_kwh"]
        .map(formatar_numero_br)
    )

    tabela["cobertura_medicoes_pct"] = (
        tabela["cobertura_medicoes_pct"]
        .map(formatar_percentual)
    )

    tabela["desvio_percentual"] = (
        tabela["desvio_percentual"]
        .map(
            lambda valor: formatar_percentual(
                valor,
                incluir_sinal=True,
            )
        )
    )

    tabela = tabela.rename(
        columns={
            "id_usina": "Usina",
            "data": "Data",
            "quantidade_arranjos": "Arranjos",
            "potencia_total_kwp": "Potência (kWp)",
            "geracao_esperada_total_kwh": (
                "Esperada (kWh)"
            ),
            "geracao_real_kwh": "Real (kWh)",
            "cobertura_medicoes_pct": (
                "Cobertura"
            ),
            "desvio_percentual": "Desvio",
            "arranjos_com_alerta": "Alertas",
            "status": "Status",
        }
    )

    return tabela.to_html(
        index=False,
        border=0,
        classes="tabela-resultados",
        escape=True,
        na_rep="—",
    )


def criar_metodologia(
    versao_modelo: str,
    limiar: float,
) -> list[dict[str, str]]:
    """Cria as informações metodológicas."""

    return [
        {
            "titulo": "Modelo de previsão",
            "texto": (
                f"Modelo versão {versao_modelo}, "
                "responsável por estimar a geração "
                "normalizada em kWh/kWp."
            ),
        },
        {
            "titulo": "Limite de anomalia",
            "texto": (
                "Registros com déficit superior a "
                f"{formatar_percentual(limiar)} "
                "são sinalizados para investigação."
            ),
        },
        {
            "titulo": "Dados climáticos",
            "texto": (
                "Irradiação solar e temperatura média "
                "obtidas por meio da Open-Meteo."
            ),
        },
        {
            "titulo": "Localização",
            "texto": (
                "Coordenadas fornecidas pelo usuário ou "
                "geocodificadas com dados do "
                "OpenStreetMap."
            ),
        },
        {
            "titulo": "Comparabilidade",
            "texto": (
                "Os desvios são calculados somente para "
                "linhas que possuem geração real."
            ),
        },
        {
            "titulo": "Granularidade",
            "texto": (
                "Cada registro representa uma data, "
                "usina e arranjo homogêneo."
            ),
        },
    ]


def gerar_relatorio_html(
    resultados_arranjos: pd.DataFrame,
    *,
    titulo: str = (
        "Relatório de desempenho da geração solar"
    ),
) -> bytes:
    """Gera um relatório HTML completo e independente."""

    if resultados_arranjos.empty:
        raise ValueError(
            "Não existem resultados para o relatório."
        )

    dados = resultados_arranjos.copy()

    dados["data"] = pd.to_datetime(
        dados["data"],
        errors="coerce",
    )

    if dados["data"].isna().any():
        raise ValueError(
            "Existem datas inválidas nos resultados."
        )

    limiar = obter_limiar(dados)

    versoes = (
        dados.get(
            "versao_modelo",
            pd.Series(["1.0.0"]),
        )
        .dropna()
        .astype(str)
    )

    versao_modelo = (
        versoes.iloc[0]
        if not versoes.empty
        else "1.0.0"
    )

    metricas = calcular_metricas(dados)

    resumo_usinas = agregar_desempenho(
        dados,
        ["id_usina"],
        limiar,
    )

    resumo_diario = agregar_desempenho(
        dados,
        ["data"],
        limiar,
    )

    resumo_tabela = agregar_desempenho(
        dados,
        ["id_usina", "data"],
        limiar,
    )

    data_inicial = dados["data"].min()
    data_final = dados["data"].max()

    if data_inicial == data_final:
        periodo = data_inicial.strftime(
            "%d/%m/%Y"
        )
    else:
        periodo = (
            f"{data_inicial:%d/%m/%Y} a "
            f"{data_final:%d/%m/%Y}"
        )

    ambiente = Environment(
        loader=FileSystemLoader(
            PASTA_TEMPLATES
        ),
        autoescape=select_autoescape(
            ["html", "xml"]
        ),
        trim_blocks=True,
        lstrip_blocks=True,
    )

    template = ambiente.get_template(
        NOME_TEMPLATE
    )

    html = template.render(
        titulo=titulo,
        periodo=periodo,
        versao_modelo=versao_modelo,
        gerado_em=datetime.now().strftime(
            "%d/%m/%Y às %H:%M"
        ),
        indicadores=criar_indicadores(
            metricas
        ),
        analises=criar_analises(
            dados,
            metricas,
            resumo_usinas,
            limiar,
        ),
        graficos=criar_graficos(
            dados,
            resumo_usinas,
            resumo_diario,
        ),
        tabela_resultados=(
            criar_tabela_resultados(
                resumo_tabela
            )
        ),
        metodologia=criar_metodologia(
            versao_modelo,
            limiar,
        ),
        plotly_javascript=get_plotlyjs(),
    )

    return html.encode("utf-8")