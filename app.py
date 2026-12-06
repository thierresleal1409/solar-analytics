from __future__ import annotations

from datetime import timedelta
from io import BytesIO
from pathlib import Path
from textwrap import dedent
from zoneinfo import ZoneInfo

import pandas as pd
import streamlit as st
import streamlit.components.v1 as components

from src.gerador_relatorio import gerar_relatorio_html
from src.pipeline_previsao import processar_planilha_arranjos
from src.servico_clima import consultar_clima_open_meteo
from src.servico_excel import criar_template_excel
from src.servico_geocodificacao import geocodificar_endereco
from src.servico_modelo import (
    carregar_pacote_modelo,
    prever_individual,
)


FUSO_HORARIO = ZoneInfo("America/Sao_Paulo")

ORIENTACOES_SUPORTADAS = [
    "Norte",
    "Nordeste",
    "Noroeste",
]


st.set_page_config(
    page_title="Solar Analytics",
    page_icon="☀️",
    layout="wide",
    initial_sidebar_state="collapsed",
)


st.html(
    dedent(
        """
        <style>
            :root {
                --azul-noite: #071d31;
                --azul-escuro: #0b2b47;
                --azul: #1f5b89;
                --azul-claro: #e9f3fb;
                --laranja: #f59e0b;
                --laranja-claro: #fff3d6;
                --verde: #16834a;
                --texto: #102a43;
                --texto-suave: #52667a;
                --borda: #d7e2ec;
                --branco: #ffffff;
            }

            html {
                scroll-behavior: smooth;
            }

            .stApp {
                background:
                    radial-gradient(
                        circle at 8% 2%,
                        rgba(245, 158, 11, 0.10),
                        transparent 20rem
                    ),
                    radial-gradient(
                        circle at 94% 28%,
                        rgba(31, 91, 137, 0.10),
                        transparent 27rem
                    ),
                    linear-gradient(
                        180deg,
                        #f8fafc 0%,
                        #eef4f8 100%
                    );
                color: var(--texto);
            }

            .block-container {
                max-width: 1480px;
                padding-top: 1.4rem;
                padding-bottom: 4rem;
            }

            header[data-testid="stHeader"] {
                height: 0;
                background: transparent;
            }

            div[data-testid="stToolbar"],
            .stDeployButton,
            #MainMenu,
            footer {
                visibility: hidden;
            }

            .hero {
                position: relative;
                display: grid;
                grid-template-columns:
                    minmax(0, 1.12fr)
                    minmax(360px, 0.88fr);
                min-height: 410px;
                margin: 0 0 1.5rem;
                overflow: hidden;
                border:
                    1px solid
                    rgba(255, 255, 255, 0.11);
                border-radius: 30px;
                background:
                    radial-gradient(
                        circle at 79% 20%,
                        rgba(245, 158, 11, 0.28),
                        transparent 25%
                    ),
                    linear-gradient(
                        130deg,
                        #061a2c 0%,
                        #123f62 68%,
                        #31576a 100%
                    );
                box-shadow:
                    0 25px 60px
                    rgba(7, 29, 49, 0.18);
            }

            .hero::before {
                position: absolute;
                inset: 0;
                background-image:
                    linear-gradient(
                        rgba(255, 255, 255, 0.025) 1px,
                        transparent 1px
                    ),
                    linear-gradient(
                        90deg,
                        rgba(255, 255, 255, 0.025) 1px,
                        transparent 1px
                    );
                background-size: 42px 42px;
                content: "";
                mask-image:
                    linear-gradient(
                        to right,
                        black,
                        transparent 76%
                    );
            }

            .hero-conteudo {
                position: relative;
                z-index: 2;
                display: flex;
                flex-direction: column;
                justify-content: center;
                padding:
                    3.4rem
                    1.5rem
                    3.4rem
                    3.4rem;
            }

            .marca {
                display: inline-flex;
                align-items: center;
                width: fit-content;
                margin-bottom: 1.4rem;
                padding: 0.48rem 0.82rem;
                border:
                    1px solid
                    rgba(255, 255, 255, 0.24);
                border-radius: 999px;
                background:
                    rgba(255, 255, 255, 0.08);
                color: #ffffff;
                font-size: 0.76rem;
                font-weight: 800;
                letter-spacing: 0.1em;
                text-transform: uppercase;
                backdrop-filter: blur(8px);
            }

            .marca-sol {
                display: inline-grid;
                width: 25px;
                height: 25px;
                margin-right: 0.55rem;
                place-items: center;
                border-radius: 8px;
                background: var(--laranja);
                box-shadow:
                    0 6px 16px
                    rgba(245, 158, 11, 0.35);
            }

            .hero h1 {
                max-width: 720px;
                margin: 0;
                color: #ffffff;
                font-size:
                    clamp(
                        2.65rem,
                        5vw,
                        4.75rem
                    );
                line-height: 0.99;
                letter-spacing: -0.055em;
            }

            .hero h1 span {
                color: #ffc34d;
            }

            .hero p {
                max-width: 650px;
                margin:
                    1.35rem
                    0
                    1.55rem;
                color: #d7e7f4;
                font-size: 1.04rem;
                line-height: 1.7;
            }

            .hero-etiquetas {
                display: flex;
                flex-wrap: wrap;
                gap: 0.6rem;
            }

            .hero-etiquetas span {
                padding: 0.5rem 0.72rem;
                border:
                    1px solid
                    rgba(255, 255, 255, 0.18);
                border-radius: 10px;
                background:
                    rgba(255, 255, 255, 0.07);
                color: #f4f8fb;
                font-size: 0.79rem;
            }

            .hero-visual {
                position: relative;
                z-index: 1;
                display: flex;
                align-items: center;
                justify-content: center;
                min-height: 390px;
                padding:
                    2rem
                    2.4rem
                    2rem
                    0;
            }

            .hero-visual svg {
                width: min(100%, 520px);
                overflow: visible;
                filter:
                    drop-shadow(
                        0 22px 28px
                        rgba(0, 0, 0, 0.20)
                    );
            }

            .hero-mini-card {
                position: absolute;
                right: 9%;
                bottom: 12%;
                min-width: 205px;
                padding: 0.9rem 1rem;
                border:
                    1px solid
                    rgba(255, 255, 255, 0.20);
                border-radius: 15px;
                background:
                    rgba(5, 24, 41, 0.78);
                color: white;
                box-shadow:
                    0 14px 30px
                    rgba(0, 0, 0, 0.20);
                backdrop-filter: blur(12px);
            }

            .hero-mini-card small {
                display: block;
                margin-bottom: 0.22rem;
                color: #a9c6da;
                font-size: 0.68rem;
                font-weight: 700;
                letter-spacing: 0.08em;
                text-transform: uppercase;
            }

            .hero-mini-card strong {
                font-size: 1rem;
            }

            .secao-intro {
                margin: 1.3rem 0 1.1rem;
            }

            .secao-selo {
                display: inline-block;
                margin-bottom: 0.35rem;
                color: #b86c00;
                font-size: 0.74rem;
                font-weight: 800;
                letter-spacing: 0.09em;
                text-transform: uppercase;
            }

            .secao-intro h2 {
                margin: 0;
                color: var(--texto);
                font-size:
                    clamp(
                        1.65rem,
                        3vw,
                        2.25rem
                    );
                letter-spacing: -0.035em;
            }

            .secao-intro p {
                max-width: 850px;
                margin: 0.45rem 0 0;
                color: var(--texto-suave);
                line-height: 1.65;
            }

            .passos {
                display: grid;
                grid-template-columns:
                    repeat(
                        3,
                        minmax(0, 1fr)
                    );
                gap: 0.8rem;
                margin: 0.6rem 0 1.2rem;
            }

            .passo {
                display: flex;
                align-items: center;
                padding: 0.85rem 1rem;
                border:
                    1px solid
                    var(--borda);
                border-radius: 14px;
                background:
                    rgba(255, 255, 255, 0.76);
                color: var(--texto-suave);
                font-size: 0.86rem;
            }

            .passo-numero {
                display: grid;
                flex: 0 0 auto;
                width: 30px;
                height: 30px;
                margin-right: 0.7rem;
                place-items: center;
                border-radius: 9px;
                background:
                    var(--laranja-claro);
                color: #9a5c00;
                font-weight: 800;
            }

            .passo strong {
                color: var(--texto);
            }

            .regra-planilha {
                min-height: 98px;
                padding: 1rem;
                border:
                    1px solid
                    var(--borda);
                border-radius: 14px;
                background: #ffffff;
                box-shadow:
                    0 8px 22px
                    rgba(16, 42, 67, 0.05);
            }

            .regra-planilha strong {
                display: block;
                margin-bottom: 0.28rem;
                color: var(--texto);
            }

            .regra-planilha span {
                color: var(--texto-suave);
                font-size: 0.84rem;
                line-height: 1.5;
            }

            div[data-testid="stForm"] {
                padding: 1.35rem;
                border:
                    1px solid
                    var(--borda);
                border-radius: 20px;
                background:
                    rgba(255, 255, 255, 0.88);
                box-shadow:
                    0 12px 30px
                    rgba(16, 42, 67, 0.07);
            }

            div[data-testid="stMetric"] {
                min-height: 132px;
                padding: 1.15rem 1.2rem;
                border:
                    1px solid
                    var(--borda);
                border-radius: 18px;
                background: #ffffff;
                box-shadow:
                    0 10px 26px
                    rgba(16, 42, 67, 0.07);
            }

            div[data-testid="stMetricLabel"] {
                color: var(--texto-suave);
            }

            div[data-testid="stMetricValue"] {
                color: var(--azul-escuro);
            }

            div[data-testid="stFileUploader"] {
                padding: 0.8rem;
                border:
                    1px dashed
                    #9eb6c9;
                border-radius: 18px;
                background:
                    rgba(255, 255, 255, 0.82);
            }

            div[data-testid="stExpander"] {
                overflow: hidden;
                border:
                    1px solid
                    var(--borda);
                border-radius: 18px;
                background:
                    rgba(255, 255, 255, 0.82);
                box-shadow:
                    0 10px 26px
                    rgba(16, 42, 67, 0.05);
            }

            .stTabs [data-baseweb="tab-list"] {
                width: fit-content;
                gap: 0.35rem;
                margin: 0.4rem 0 0.5rem;
                padding: 0.35rem;
                border:
                    1px solid
                    var(--borda);
                border-radius: 14px;
                background:
                    rgba(255, 255, 255, 0.82);
                box-shadow:
                    0 8px 22px
                    rgba(16, 42, 67, 0.05);
            }

            .stTabs [data-baseweb="tab"] {
                height: 42px;
                padding: 0 1rem;
                border-radius: 10px;
                color: var(--texto-suave);
            }

            .stTabs [aria-selected="true"] {
                background:
                    var(--azul-escuro);
                color: #ffffff !important;
            }

            .stTabs
            [data-baseweb="tab-highlight"] {
                display: none;
            }

            .stButton
            > button[kind="primary"],
            .stFormSubmitButton
            > button {
                min-height: 48px;
                border: 0;
                border-radius: 12px;
                background:
                    linear-gradient(
                        135deg,
                        #f59e0b,
                        #f7b32b
                    );
                color: #0b2239;
                font-weight: 800;
                box-shadow:
                    0 10px 20px
                    rgba(245, 158, 11, 0.20);
                transition:
                    transform 160ms ease,
                    box-shadow 160ms ease;
            }

            .stButton
            > button[kind="primary"]:hover,
            .stFormSubmitButton
            > button:hover {
                transform:
                    translateY(-1px);
                box-shadow:
                    0 13px 26px
                    rgba(245, 158, 11, 0.29);
            }

            .stDownloadButton
            > button {
                min-height: 48px;
                border:
                    1px solid
                    #b9cad8;
                border-radius: 12px;
                background: #ffffff;
                color: var(--azul-escuro);
                font-weight: 750;
            }

            .stDownloadButton
            > button:hover {
                border-color:
                    var(--laranja);
                color: #9a5c00;
            }

            .aviso-metodologico {
                margin-top: 1rem;
                padding: 0.95rem 1rem;
                border-left:
                    4px solid
                    var(--laranja);
                border-radius: 10px;
                background: #fff7e8;
                color: #7c4b00;
            }

            .rodape-projeto {
                margin-top: 2.5rem;
                padding-top: 1.2rem;
                border-top:
                    1px solid
                    var(--borda);
                color: #71869a;
                font-size: 0.78rem;
                text-align: center;
            }

            @media (max-width: 980px) {
                .hero {
                    grid-template-columns: 1fr;
                }

                .hero-conteudo {
                    padding: 2.6rem;
                }

                .hero-visual {
                    display: none;
                }

                .passos {
                    grid-template-columns: 1fr;
                }
            }

            @media (max-width: 640px) {
                .block-container {
                    padding-right: 1rem;
                    padding-left: 1rem;
                }

                .hero {
                    border-radius: 22px;
                }

                .hero-conteudo {
                    padding: 2rem 1.4rem;
                }

                .hero h1 {
                    font-size: 2.55rem;
                }
            }
        </style>
        """
    ),
)


@st.cache_resource
def obter_pacote_modelo():
    """Carrega o modelo somente uma vez."""

    return carregar_pacote_modelo()


@st.cache_data
def obter_template_excel() -> bytes:
    """Disponibiliza o modelo para download."""

    return criar_template_excel()


def formatar_numero_br(
    valor,
    casas: int = 2,
) -> str:
    """Formata números no padrão brasileiro."""

    if valor is None or pd.isna(valor):
        return "-"

    texto = f"{float(valor):,.{casas}f}"

    return (
        texto
        .replace(",", "_")
        .replace(".", ",")
        .replace("_", ".")
    )


def limpar_resultado_lote() -> None:
    """Remove o resultado quando o arquivo muda."""

    st.session_state.pop(
        "resultado_lote",
        None,
    )


def criar_exemplo_planilha(
    data_base,
) -> pd.DataFrame:
    """Cria exemplos válidos de preenchimento."""

    return pd.DataFrame(
        [
            {
                "id_usina": "USINA-001",
                "id_arranjo": "ARR-001",
                "data": (
                    data_base.strftime(
                        "%d/%m/%Y"
                    )
                ),
                "endereco": (
                    "Santa Luzia, MG, Brasil"
                ),
                "latitude": "",
                "longitude": "",
                "potencia_instalada_kwp": (
                    "11,00"
                ),
                "quantidade_modulos": "",
                "potencia_modulo_wp": "",
                "inclinacao_graus": "20",
                "orientacao": "Norte",
                "geracao_real_kwh": "52,40",
            },
            {
                "id_usina": "USINA-002",
                "id_arranjo": "ARR-001",
                "data": (
                    data_base
                    - timedelta(days=1)
                ).strftime("%d/%m/%Y"),
                "endereco": "",
                "latitude": "-19,7702",
                "longitude": "-43,8505",
                "potencia_instalada_kwp": "",
                "quantidade_modulos": "20",
                "potencia_modulo_wp": "550",
                "inclinacao_graus": "18",
                "orientacao": "Nordeste",
                "geracao_real_kwh": "",
            },
        ]
    )


st.html(
    dedent(
        """
        <section class="hero">
            <div class="hero-conteudo">
                <div class="marca">
                    <span class="marca-sol">☀</span>
                    Solar Analytics
                </div>

                <h1>
                    Inteligência solar<br>
                    <span>orientada por dados.</span>
                </h1>

                <p>
                    Transforme dados de usinas, condições
                    climáticas e medições reais em previsões
                    confiáveis, análises de desempenho e
                    relatórios prontos para compartilhar.
                </p>

                <div class="hero-etiquetas">
                    <span>☁ Dados climáticos</span>
                    <span>◫ Processamento em lote</span>
                    <span>↗ Relatório interativo</span>
                </div>
            </div>

            <div
                class="hero-visual"
                aria-hidden="true"
            >
                <svg
                    viewBox="0 0 560 390"
                    role="img"
                >
                    <defs>
                        <linearGradient
                            id="ceu"
                            x1="0"
                            y1="0"
                            x2="1"
                            y2="1"
                        >
                            <stop
                                offset="0"
                                stop-color="#6da6c8"
                                stop-opacity="0.35"
                            />
                            <stop
                                offset="1"
                                stop-color="#163d5a"
                                stop-opacity="0.05"
                            />
                        </linearGradient>

                        <linearGradient
                            id="painel"
                            x1="0"
                            y1="0"
                            x2="1"
                            y2="1"
                        >
                            <stop
                                offset="0"
                                stop-color="#2b78b5"
                            />
                            <stop
                                offset="1"
                                stop-color="#092b48"
                            />
                        </linearGradient>

                        <linearGradient
                            id="solo"
                            x1="0"
                            y1="0"
                            x2="1"
                            y2="0"
                        >
                            <stop
                                offset="0"
                                stop-color="#2b6b58"
                            />
                            <stop
                                offset="1"
                                stop-color="#183f3b"
                            />
                        </linearGradient>
                    </defs>

                    <circle
                        cx="430"
                        cy="76"
                        r="42"
                        fill="#ffbd38"
                        opacity="0.96"
                    />

                    <circle
                        cx="430"
                        cy="76"
                        r="61"
                        fill="#ffbd38"
                        opacity="0.12"
                    />

                    <path
                        d="
                            M15 270
                            L145 150
                            L235 238
                            L330 126
                            L540 270
                            Z
                        "
                        fill="url(#ceu)"
                    />

                    <path
                        d="
                            M0 284
                            Q145 238 290 276
                            T560 264
                            L560 390
                            L0 390
                            Z
                        "
                        fill="url(#solo)"
                    />

                    <g
                        transform="
                            translate(54 218)
                        "
                    >
                        <path
                            d="
                                M93 105
                                L117 105
                                L135 156
                                L72 156
                                Z
                            "
                            fill="#d6e5ee"
                            opacity="0.82"
                        />

                        <path
                            d="
                                M0 15
                                L205 0
                                L236 93
                                L30 109
                                Z
                            "
                            fill="url(#painel)"
                            stroke="#80b9dc"
                            stroke-width="3"
                        />

                        <path
                            d="
                                M51 11 L80 105
                                M103 7 L132 101
                                M154 4 L184 97
                            "
                            stroke="#82b9dc"
                            stroke-width="2"
                            opacity="0.65"
                        />

                        <path
                            d="
                                M9 46 L216 31
                                M20 78 L226 63
                            "
                            stroke="#82b9dc"
                            stroke-width="2"
                            opacity="0.65"
                        />
                    </g>

                    <g
                        transform="
                            translate(292 238)
                            scale(0.82)
                        "
                    >
                        <path
                            d="
                                M93 105
                                L117 105
                                L135 156
                                L72 156
                                Z
                            "
                            fill="#d6e5ee"
                            opacity="0.82"
                        />

                        <path
                            d="
                                M0 15
                                L205 0
                                L236 93
                                L30 109
                                Z
                            "
                            fill="url(#painel)"
                            stroke="#80b9dc"
                            stroke-width="3"
                        />

                        <path
                            d="
                                M51 11 L80 105
                                M103 7 L132 101
                                M154 4 L184 97
                            "
                            stroke="#82b9dc"
                            stroke-width="2"
                            opacity="0.65"
                        />

                        <path
                            d="
                                M9 46 L216 31
                                M20 78 L226 63
                            "
                            stroke="#82b9dc"
                            stroke-width="2"
                            opacity="0.65"
                        />
                    </g>
                </svg>

                <div class="hero-mini-card">
                    <small>Análise automatizada</small>
                    <strong>
                        Clima + modelo + desempenho
                    </strong>
                </div>
            </div>
        </section>
        """
    ),
)


aba_individual, aba_lote = st.tabs(
    [
        "☀️  Previsão individual",
        "📊  Processamento em lote",
    ]
)


hoje = pd.Timestamp.now(
    tz=FUSO_HORARIO
).date()


with aba_individual:
    st.html(
        dedent(
            """
            <div class="secao-intro">
                <span class="secao-selo">
                    Simulação rápida
                </span>

                <h2>Previsão individual</h2>

                <p>
                    Informe a localização e as
                    características do arranjo.
                    O sistema consulta o clima da data
                    escolhida e calcula a geração esperada.
                </p>
            </div>
            """
        ),
    )

    modo_localizacao = st.radio(
        "Como deseja informar a localização?",
        [
            "Endereço",
            "Coordenadas",
        ],
        horizontal=True,
        key="modo_localizacao_individual",
    )

    with st.form(
        "formulario_previsao_individual"
    ):
        (
            coluna_data,
            coluna_potencia,
            coluna_inclinacao,
            coluna_orientacao,
        ) = st.columns(4)

        with coluna_data:
            data_previsao = st.date_input(
                "Data da previsão",
                value=hoje,
                max_value=(
                    hoje
                    + timedelta(days=16)
                ),
                help=(
                    "Datas futuras são limitadas "
                    "ao horizonte climático de "
                    "16 dias."
                ),
            )

        with coluna_potencia:
            potencia_instalada = (
                st.number_input(
                    "Potência instalada (kWp)",
                    min_value=0.01,
                    value=300.11,
                    step=0.01,
                    format="%.2f",
                )
            )

        with coluna_inclinacao:
            inclinacao = st.number_input(
                "Inclinação dos painéis (°)",
                min_value=0.0,
                max_value=90.0,
                value=18.0,
                step=0.5,
                format="%.1f",
            )

        with coluna_orientacao:
            orientacao = st.selectbox(
                "Orientação dos painéis",
                ORIENTACOES_SUPORTADAS,
            )

        if modo_localizacao == "Endereço":
            endereco = st.text_input(
                "Endereço",
                value=(
                    "Santa Luzia, "
                    "Minas Gerais, Brasil"
                ),
                help=(
                    "Informe cidade, estado e país "
                    "para melhorar a localização."
                ),
            )

            latitude = None
            longitude = None

        else:
            endereco = ""

            (
                coluna_latitude,
                coluna_longitude,
            ) = st.columns(2)

            with coluna_latitude:
                latitude = st.number_input(
                    "Latitude",
                    min_value=-90.0,
                    max_value=90.0,
                    value=-19.7702,
                    step=0.0001,
                    format="%.6f",
                )

            with coluna_longitude:
                longitude = st.number_input(
                    "Longitude",
                    min_value=-180.0,
                    max_value=180.0,
                    value=-43.8505,
                    step=0.0001,
                    format="%.6f",
                )

        enviar_individual = (
            st.form_submit_button(
                "Calcular geração esperada",
                type="primary",
                width="stretch",
            )
        )

    if enviar_individual:
        try:
            with st.spinner(
                "Consultando o clima e "
                "executando o modelo..."
            ):
                if (
                    modo_localizacao
                    == "Endereço"
                ):
                    if not endereco.strip():
                        raise ValueError(
                            "Informe um endereço "
                            "para continuar."
                        )

                    localizacao = (
                        geocodificar_endereco(
                            endereco
                        )
                    )

                    latitude_utilizada = float(
                        localizacao["latitude"]
                    )

                    longitude_utilizada = float(
                        localizacao["longitude"]
                    )

                    descricao_localizacao = (
                        localizacao.get(
                            "endereco_geocodificado",
                            endereco,
                        )
                    )

                else:
                    latitude_utilizada = float(
                        latitude
                    )

                    longitude_utilizada = float(
                        longitude
                    )

                    descricao_localizacao = (
                        "Coordenadas fornecidas "
                        "pelo usuário"
                    )

                clima = (
                    consultar_clima_open_meteo(
                        data=(
                            data_previsao
                            .isoformat()
                        ),
                        latitude=(
                            latitude_utilizada
                        ),
                        longitude=(
                            longitude_utilizada
                        ),
                    )
                )

                previsao = prever_individual(
                    data=(
                        data_previsao
                        .isoformat()
                    ),
                    latitude=(
                        latitude_utilizada
                    ),
                    longitude=(
                        longitude_utilizada
                    ),
                    potencia_instalada_kwp=(
                        float(
                            potencia_instalada
                        )
                    ),
                    inclinacao_graus=(
                        float(inclinacao)
                    ),
                    orientacao=orientacao,
                    irradiacao_diaria_kwh_m2=(
                        float(
                            clima[
                                "irradiacao_diaria_kwh_m2"
                            ]
                        )
                    ),
                    temperatura_media_c=(
                        float(
                            clima[
                                "temperatura_media_c"
                            ]
                        )
                    ),
                    pacote_modelo=(
                        obter_pacote_modelo()
                    ),
                )

                st.session_state[
                    "resultado_individual"
                ] = {
                    "previsao": previsao,
                    "clima": clima,
                    "localizacao": (
                        descricao_localizacao
                    ),
                    "latitude": (
                        latitude_utilizada
                    ),
                    "longitude": (
                        longitude_utilizada
                    ),
                }

        except Exception as erro:
            st.session_state.pop(
                "resultado_individual",
                None,
            )

            st.error(
                "Não foi possível calcular "
                f"a previsão: {erro}"
            )

    if (
        "resultado_individual"
        in st.session_state
    ):
        resultado_individual = (
            st.session_state[
                "resultado_individual"
            ]
        )

        previsao = resultado_individual[
            "previsao"
        ]

        clima = resultado_individual[
            "clima"
        ]

        st.success(
            "Previsão calculada com sucesso."
        )

        (
            coluna_1,
            coluna_2,
            coluna_3,
        ) = st.columns(3)

        coluna_1.metric(
            "Geração esperada",
            (
                formatar_numero_br(
                    previsao[
                        "geracao_esperada_kwh"
                    ]
                )
                + " kWh"
            ),
        )

        coluna_2.metric(
            "Irradiação diária",
            (
                formatar_numero_br(
                    clima[
                        "irradiacao_diaria_kwh_m2"
                    ]
                )
                + " kWh/m²"
            ),
        )

        coluna_3.metric(
            "Temperatura média",
            (
                formatar_numero_br(
                    clima[
                        "temperatura_media_c"
                    ]
                )
                + " °C"
            ),
        )

        fonte_clima = clima.get(
            "fonte_clima",
            "Open-Meteo",
        )

        st.caption(
            "Localização: "
            f"{resultado_individual['localizacao']} "
            "• Latitude "
            f"{resultado_individual['latitude']:.5f} "
            "• Longitude "
            f"{resultado_individual['longitude']:.5f} "
            "• Fonte climática: "
            f"{fonte_clima}"
        )


with aba_lote:
    st.html(
        dedent(
            """
            <div class="secao-intro">
                <span class="secao-selo">
                    Análise operacional
                </span>

                <h2>Processamento em lote</h2>

                <p>
                    Processe várias usinas, arranjos
                    e datas de uma vez. Ao final,
                    baixe a planilha enriquecida e o
                    relatório HTML interativo.
                </p>
            </div>

            <div class="passos">
                <div class="passo">
                    <span class="passo-numero">
                        1
                    </span>

                    <span>
                        <strong>Baixe</strong>
                        o modelo oficial
                    </span>
                </div>

                <div class="passo">
                    <span class="passo-numero">
                        2
                    </span>

                    <span>
                        <strong>Preencha</strong>
                        uma linha por arranjo e data
                    </span>
                </div>

                <div class="passo">
                    <span class="passo-numero">
                        3
                    </span>

                    <span>
                        <strong>Envie</strong>
                        e gere os resultados
                    </span>
                </div>
            </div>
            """
        ),
    )

    (
        coluna_download,
        coluna_aviso,
    ) = st.columns(
        [
            1,
            1.7,
        ]
    )

    with coluna_download:
        st.download_button(
            "⬇️ Baixar modelo oficial (.xlsx)",
            data=obter_template_excel(),
            file_name=(
                "modelo_entrada_arranjos.xlsx"
            ),
            mime=(
                "application/vnd."
                "openxmlformats-officedocument."
                "spreadsheetml.sheet"
            ),
            on_click="ignore",
            width="stretch",
        )

    with coluna_aviso:
        st.info(
            "A data é obrigatória. "
            "A geração real é opcional e "
            "permite calcular desvios, "
            "cobertura e alertas."
        )

    with st.expander(
        "👀 Veja um exemplo de preenchimento",
        expanded=True,
    ):
        st.write(
            "As duas linhas abaixo mostram "
            "as duas formas válidas de informar "
            "localização e potência."
        )

        exemplo_planilha = (
            criar_exemplo_planilha(
                hoje
            )
        )

        st.dataframe(
            exemplo_planilha,
            hide_index=True,
            width="stretch",
            height=145,
        )

        (
            regra_1,
            regra_2,
            regra_3,
        ) = st.columns(3)

        with regra_1:
            st.html(
                dedent(
                    """
                    <div class="regra-planilha">
                        <strong>
                            📍 Localização
                        </strong>

                        <span>
                            Preencha o endereço ou
                            latitude e longitude.
                            Não é necessário
                            preencher os dois.
                        </span>
                    </div>
                    """
                ),
            )

        with regra_2:
            st.html(
                dedent(
                    """
                    <div class="regra-planilha">
                        <strong>
                            ⚡ Potência
                        </strong>

                        <span>
                            Informe a potência
                            instalada ou a quantidade
                            e a potência dos módulos.
                        </span>
                    </div>
                    """
                ),
            )

        with regra_3:
            st.html(
                dedent(
                    """
                    <div class="regra-planilha">
                        <strong>
                            📅 Data e geração real
                        </strong>

                        <span>
                            A data é essencial.
                            A geração real pode ficar
                            vazia quando ainda não
                            houver medição.
                        </span>
                    </div>
                    """
                ),
            )

    st.markdown(
        "#### Envie a planilha preenchida"
    )

    arquivo_lote = st.file_uploader(
        "Planilha de entrada",
        type=["xlsx"],
        accept_multiple_files=False,
        on_change=limpar_resultado_lote,
        help=(
            "Utilize preferencialmente "
            "o modelo disponibilizado "
            "pelo sistema."
        ),
        width="stretch",
    )

    processar_lote = st.button(
        "Processar planilha e gerar resultados",
        type="primary",
        disabled=(
            arquivo_lote is None
        ),
        width="stretch",
    )

    if (
        processar_lote
        and arquivo_lote is not None
    ):
        try:
            with st.spinner(
                "Validando, consultando o clima "
                "e gerando os arquivos..."
            ):
                resultado = (
                    processar_planilha_arranjos(
                        BytesIO(
                            arquivo_lote
                            .getvalue()
                        )
                    )
                )

                relatorio_html = (
                    gerar_relatorio_html(
                        resultado
                        .resultados_arranjos
                    )
                )

                st.session_state[
                    "resultado_lote"
                ] = {
                    "nome_base": Path(
                        arquivo_lote.name
                    ).stem,
                    "excel": (
                        resultado
                        .arquivo_excel
                    ),
                    "relatorio": (
                        relatorio_html
                    ),
                    "resultados": (
                        resultado
                        .resultados_arranjos
                    ),
                }

        except Exception as erro:
            st.session_state.pop(
                "resultado_lote",
                None,
            )

            st.error(
                "Não foi possível processar "
                f"a planilha: {erro}"
            )

    if (
        "resultado_lote"
        in st.session_state
    ):
        resultado_lote = (
            st.session_state[
                "resultado_lote"
            ]
        )

        dados_resultados = (
            resultado_lote[
                "resultados"
            ]
        )

        st.success(
            "Processamento concluído. "
            "Os arquivos estão prontos "
            "para download."
        )

        (
            coluna_1,
            coluna_2,
            coluna_3,
            coluna_4,
        ) = st.columns(4)

        coluna_1.metric(
            "Registros",
            len(dados_resultados),
        )

        coluna_2.metric(
            "Usinas",
            dados_resultados[
                "id_usina"
            ].nunique(),
        )

        coluna_3.metric(
            "Datas",
            dados_resultados[
                "data"
            ].nunique(),
        )

        coluna_4.metric(
            "Geração esperada",
            (
                formatar_numero_br(
                    dados_resultados[
                        "geracao_esperada_kwh"
                    ].sum()
                )
                + " kWh"
            ),
        )

        (
            coluna_excel,
            coluna_relatorio,
        ) = st.columns(2)

        with coluna_excel:
            st.download_button(
                "⬇️ Baixar resultados em Excel",
                data=(
                    resultado_lote[
                        "excel"
                    ]
                ),
                file_name=(
                    "resultado_"
                    f"{resultado_lote['nome_base']}"
                    ".xlsx"
                ),
                mime=(
                    "application/vnd."
                    "openxmlformats-officedocument."
                    "spreadsheetml.sheet"
                ),
                on_click="ignore",
                width="stretch",
            )

        with coluna_relatorio:
            st.download_button(
                (
                    "↗ Baixar relatório "
                    "HTML interativo"
                ),
                data=(
                    resultado_lote[
                        "relatorio"
                    ]
                ),
                file_name=(
                    "relatorio_"
                    f"{resultado_lote['nome_base']}"
                    ".html"
                ),
                mime="text/html",
                on_click="ignore",
                width="stretch",
            )

        with st.expander(
            "Visualizar dados processados"
        ):
            colunas_visualizacao = [
                "id_usina",
                "id_arranjo",
                "data",
                "potencia_instalada_kwp",
                "geracao_esperada_kwh",
                "geracao_real_kwh",
                "desvio_percentual",
                "status_modelo",
            ]

            colunas_disponiveis = [
                coluna
                for coluna
                in colunas_visualizacao
                if coluna
                in dados_resultados.columns
            ]

            st.dataframe(
                dados_resultados[
                    colunas_disponiveis
                ],
                hide_index=True,
                width="stretch",
            )

        visualizar_relatorio = (
            st.checkbox(
                "Exibir prévia do relatório "
                "nesta página"
            )
        )

        if visualizar_relatorio:
            relatorio = (
                resultado_lote[
                    "relatorio"
                ]
            )

            if isinstance(
                relatorio,
                (
                    bytes,
                    bytearray,
                ),
            ):
                relatorio = (
                    relatorio.decode(
                        "utf-8"
                    )
                )

            components.html(
                relatorio,
                height=950,
                scrolling=True,
            )

        st.html(
            dedent(
                """
                <div class="aviso-metodologico">
                    Os alertas representam desvios
                    estatísticos e indicam necessidade
                    de investigação. Eles não determinam
                    automaticamente a causa de um
                    problema operacional.
                </div>
                """
            ),
        )


st.html(
    dedent(
        """
        <div class="rodape-projeto">
            Dados climáticos: Open-Meteo
            &nbsp;•&nbsp;
            Geocodificação:
            © OpenStreetMap contributors
            &nbsp;•&nbsp;
            Modelo de previsão versão 1.0.0
        </div>
        """
    ),
)