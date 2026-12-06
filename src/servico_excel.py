from __future__ import annotations

from datetime import datetime
from io import BytesIO
from typing import Any

import pandas as pd
from openpyxl import Workbook, load_workbook
from openpyxl.styles import (
    Alignment,
    Font,
    PatternFill,
)
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.datavalidation import (
    DataValidation,
)

from src.validacao_arranjos import (
    COLUNAS_ENTRADA,
    ORIENTACOES_ACEITAS,
)


COR_CABECALHO = "1F4E78"
COR_FONTE_CABECALHO = "FFFFFF"

CORES_STATUS = {
    "Dentro do esperado": "C6EFCE",
    "Possível anomalia": "FFC7CE",
    "Verificar arranjo": "FFEB9C",
    "Sem medição real": "D9E1F2",
}

COLUNAS_SAIDA_ARRANJOS = [
    "linha_excel",
    "id_usina",
    "id_arranjo",
    "data",
    "endereco",
    "endereco_geocodificado",
    "latitude",
    "longitude",
    "fonte_geocodificacao",
    "potencia_instalada_kwp",
    "quantidade_modulos",
    "potencia_modulo_wp",
    "inclinacao_graus",
    "orientacao",
    "irradiacao_diaria_kwh_m2",
    "temperatura_media_c",
    "fonte_clima",
    "geracao_real_kwh",
    "geracao_esperada_kwh_kwp",
    "geracao_esperada_kwh",
    "desvio_kwh",
    "desvio_percentual",
    "deficit_percentual",
    "status_modelo",
    "versao_modelo",
    "limiar_anomalia_pct",
]

DICIONARIO_COLUNAS = [
    (
        "id_usina",
        "Sim",
        "Identificação da usina.",
        "USINA-001",
    ),
    (
        "id_arranjo",
        "Sim",
        "Identificação do conjunto de painéis.",
        "ARR-001",
    ),
    (
        "data",
        "Sim",
        "Data da medição ou previsão.",
        "05/12/2026",
    ),
    (
        "endereco",
        "Condicional",
        (
            "Endereço utilizado quando latitude e "
            "longitude não forem informadas."
        ),
        "Santa Luzia, Minas Gerais, Brasil",
    ),
    (
        "latitude",
        "Condicional",
        "Obrigatória quando não houver endereço.",
        "-19.7702",
    ),
    (
        "longitude",
        "Condicional",
        "Obrigatória quando não houver endereço.",
        "-43.8505",
    ),
    (
        "potencia_instalada_kwp",
        "Condicional",
        (
            "Potência do arranjo. Pode ser calculada "
            "pela quantidade e potência dos módulos."
        ),
        "11.00",
    ),
    (
        "quantidade_modulos",
        "Condicional",
        (
            "Quantidade de módulos quando a potência "
            "instalada não for informada."
        ),
        "20",
    ),
    (
        "potencia_modulo_wp",
        "Condicional",
        "Potência nominal de cada módulo.",
        "550",
    ),
    (
        "inclinacao_graus",
        "Sim",
        "Inclinação dos painéis entre 0 e 90 graus.",
        "20",
    ),
    (
        "orientacao",
        "Sim",
        "Norte, Nordeste ou Noroeste.",
        "Norte",
    ),
    (
        "geracao_real_kwh",
        "Não",
        "Medição real utilizada para calcular desvios.",
        "52.40",
    ),
]


def estilizar_cabecalho(aba) -> None:
    """Aplica o padrão visual ao cabeçalho."""

    for celula in aba[1]:
        celula.fill = PatternFill(
            fill_type="solid",
            fgColor=COR_CABECALHO,
        )
        celula.font = Font(
            color=COR_FONTE_CABECALHO,
            bold=True,
        )
        celula.alignment = Alignment(
            horizontal="center",
            vertical="center",
            wrap_text=True,
        )


def ajustar_larguras(
    aba,
    largura_maxima: int = 35,
) -> None:
    """Ajusta as colunas de acordo com o conteúdo."""

    for coluna in aba.columns:
        letra_coluna = get_column_letter(
            coluna[0].column
        )

        maior_tamanho = max(
            len(str(celula.value))
            if celula.value is not None
            else 0
            for celula in coluna
        )

        aba.column_dimensions[
            letra_coluna
        ].width = min(
            max(maior_tamanho + 2, 12),
            largura_maxima,
        )


def configurar_validacoes_template(aba) -> None:
    """Adiciona regras de preenchimento ao template."""

    orientacoes = ",".join(
        sorted(ORIENTACOES_ACEITAS)
    )

    validacao_orientacao = DataValidation(
        type="list",
        formula1=f'"{orientacoes}"',
        allow_blank=False,
    )
    validacao_orientacao.errorTitle = (
        "Orientação inválida"
    )
    validacao_orientacao.error = (
        "Escolha Norte, Nordeste ou Noroeste."
    )
    validacao_orientacao.showErrorMessage = True
    aba.add_data_validation(validacao_orientacao)
    validacao_orientacao.add("K2:K1001")

    validacao_latitude = DataValidation(
        type="decimal",
        operator="between",
        formula1="-90",
        formula2="90",
        allow_blank=True,
    )
    aba.add_data_validation(validacao_latitude)
    validacao_latitude.add("E2:E1001")

    validacao_longitude = DataValidation(
        type="decimal",
        operator="between",
        formula1="-180",
        formula2="180",
        allow_blank=True,
    )
    aba.add_data_validation(validacao_longitude)
    validacao_longitude.add("F2:F1001")

    validacao_positivo = DataValidation(
        type="decimal",
        operator="greaterThan",
        formula1="0",
        allow_blank=True,
    )
    aba.add_data_validation(validacao_positivo)
    validacao_positivo.add("G2:G1001")
    validacao_positivo.add("I2:I1001")

    validacao_quantidade = DataValidation(
        type="whole",
        operator="greaterThan",
        formula1="0",
        allow_blank=True,
    )
    aba.add_data_validation(validacao_quantidade)
    validacao_quantidade.add("H2:H1001")

    validacao_inclinacao = DataValidation(
        type="decimal",
        operator="between",
        formula1="0",
        formula2="90",
        allow_blank=False,
    )
    aba.add_data_validation(validacao_inclinacao)
    validacao_inclinacao.add("J2:J1001")

    validacao_geracao = DataValidation(
        type="decimal",
        operator="greaterThanOrEqual",
        formula1="0",
        allow_blank=True,
    )
    aba.add_data_validation(validacao_geracao)
    validacao_geracao.add("L2:L1001")


def criar_template_excel() -> bytes:
    """Gera o template de entrada em memória."""

    workbook = Workbook()

    aba_dados = workbook.active
    aba_dados.title = "Dados"

    aba_instrucoes = workbook.create_sheet(
        "Instruções"
    )

    for numero_coluna, nome_coluna in enumerate(
        COLUNAS_ENTRADA,
        start=1,
    ):
        aba_dados.cell(
            row=1,
            column=numero_coluna,
            value=nome_coluna,
        )

    estilizar_cabecalho(aba_dados)

    aba_dados.freeze_panes = "A2"
    aba_dados.auto_filter.ref = (
        f"A1:"
        f"{get_column_letter(len(COLUNAS_ENTRADA))}1"
    )
    aba_dados.sheet_view.showGridLines = False
    aba_dados.sheet_properties.tabColor = "4472C4"

    larguras = {
        "A": 16,
        "B": 16,
        "C": 14,
        "D": 38,
        "E": 14,
        "F": 14,
        "G": 25,
        "H": 22,
        "I": 22,
        "J": 20,
        "K": 18,
        "L": 20,
    }

    for coluna, largura in larguras.items():
        aba_dados.column_dimensions[
            coluna
        ].width = largura

    for linha in range(2, 1002):
        aba_dados[
            f"C{linha}"
        ].number_format = "dd/mm/yyyy"

        for coluna in [
            "E",
            "F",
            "G",
            "I",
            "J",
            "L",
        ]:
            aba_dados[
                f"{coluna}{linha}"
            ].number_format = "0.00"

    configurar_validacoes_template(aba_dados)

    cabecalhos_instrucoes = [
        "Coluna",
        "Obrigatoriedade",
        "Descrição",
        "Exemplo",
    ]

    for numero_coluna, nome_coluna in enumerate(
        cabecalhos_instrucoes,
        start=1,
    ):
        aba_instrucoes.cell(
            row=1,
            column=numero_coluna,
            value=nome_coluna,
        )

    for numero_linha, linha in enumerate(
        DICIONARIO_COLUNAS,
        start=2,
    ):
        for numero_coluna, valor in enumerate(
            linha,
            start=1,
        ):
            celula = aba_instrucoes.cell(
                row=numero_linha,
                column=numero_coluna,
                value=valor,
            )
            celula.alignment = Alignment(
                vertical="top",
                wrap_text=True,
            )

    estilizar_cabecalho(aba_instrucoes)
    ajustar_larguras(
        aba_instrucoes,
        largura_maxima=70,
    )

    aba_instrucoes.freeze_panes = "A2"
    aba_instrucoes.sheet_view.showGridLines = False
    aba_instrucoes.sheet_properties.tabColor = "70AD47"

    saida = BytesIO()
    workbook.save(saida)

    return saida.getvalue()


def formatar_aba_resultado(aba) -> None:
    """Formata uma aba do arquivo processado."""

    aba.freeze_panes = "A2"
    aba.auto_filter.ref = aba.dimensions
    aba.sheet_view.showGridLines = False

    estilizar_cabecalho(aba)
    ajustar_larguras(aba)

    cabecalhos = {
        celula.value: celula.column
        for celula in aba[1]
    }

    if "data" in cabecalhos:
        numero_coluna = cabecalhos["data"]

        for linha in range(2, aba.max_row + 1):
            aba.cell(
                linha,
                numero_coluna,
            ).number_format = "dd/mm/yyyy"

    colunas_numericas = [
        "latitude",
        "longitude",
        "potencia_instalada_kwp",
        "potencia_total_kwp",
        "potencia_modulo_wp",
        "inclinacao_graus",
        "irradiacao_diaria_kwh_m2",
        "temperatura_media_c",
        "geracao_real_kwh",
        "geracao_esperada_kwh_kwp",
        "geracao_esperada_kwh",
        "desvio_kwh",
    ]

    for nome_coluna in colunas_numericas:
        if nome_coluna not in cabecalhos:
            continue

        numero_coluna = cabecalhos[nome_coluna]

        for linha in range(2, aba.max_row + 1):
            aba.cell(
                linha,
                numero_coluna,
            ).number_format = "#,##0.00"

    for nome_coluna in [
        "desvio_percentual",
        "deficit_percentual",
        "limiar_anomalia_pct",
    ]:
        if nome_coluna not in cabecalhos:
            continue

        numero_coluna = cabecalhos[nome_coluna]

        for linha in range(2, aba.max_row + 1):
            aba.cell(
                linha,
                numero_coluna,
            ).number_format = '0.00"%"'

    for nome_status in [
        "status_modelo",
        "status_usina",
    ]:
        if nome_status not in cabecalhos:
            continue

        numero_coluna = cabecalhos[nome_status]

        for linha in range(2, aba.max_row + 1):
            celula = aba.cell(
                linha,
                numero_coluna,
            )

            if celula.value in CORES_STATUS:
                celula.fill = PatternFill(
                    fill_type="solid",
                    fgColor=CORES_STATUS[
                        celula.value
                    ],
                )
                celula.font = Font(bold=True)


def gerar_excel_resultados(
    resultados_arranjos: pd.DataFrame,
    resumo_usinas: pd.DataFrame,
    metadados: dict[str, Any] | None = None,
) -> bytes:
    """Gera o arquivo final processado em memória."""

    if resultados_arranjos.empty:
        raise ValueError(
            "Não existem resultados por arranjo."
        )

    if resumo_usinas.empty:
        raise ValueError(
            "Não existem resultados consolidados."
        )

    colunas_presentes = [
        coluna
        for coluna in COLUNAS_SAIDA_ARRANJOS
        if coluna in resultados_arranjos.columns
    ]

    resultados_exportacao = (
        resultados_arranjos[
            colunas_presentes
        ].copy()
    )

    resumo_exportacao = resumo_usinas.copy()

    for tabela in [
        resultados_exportacao,
        resumo_exportacao,
    ]:
        if "data" in tabela.columns:
            tabela["data"] = (
                pd.to_datetime(
                    tabela["data"]
                ).dt.date
            )

    informacoes = {
        "Data do processamento": (
            datetime.now().strftime(
                "%d/%m/%Y %H:%M:%S"
            )
        ),
        "Registros processados": len(
            resultados_exportacao
        ),
        "Usinas processadas": (
            resultados_exportacao[
                "id_usina"
            ].nunique()
            if "id_usina"
            in resultados_exportacao.columns
            else 0
        ),
        "Fonte climática": "Open-Meteo",
        "Geocodificação": (
            "© OpenStreetMap contributors"
        ),
    }

    if metadados:
        informacoes.update(metadados)

    tabela_metadados = pd.DataFrame(
        informacoes.items(),
        columns=["Informação", "Valor"],
    )

    arquivo_intermediario = BytesIO()

    with pd.ExcelWriter(
        arquivo_intermediario,
        engine="openpyxl",
    ) as escritor:
        resultados_exportacao.to_excel(
            escritor,
            sheet_name="Resultados_Arranjos",
            index=False,
        )

        resumo_exportacao.to_excel(
            escritor,
            sheet_name="Resumo_Usinas",
            index=False,
        )

        tabela_metadados.to_excel(
            escritor,
            sheet_name="Metadados",
            index=False,
        )

    arquivo_intermediario.seek(0)

    workbook = load_workbook(
        arquivo_intermediario
    )

    workbook[
        "Resultados_Arranjos"
    ].sheet_properties.tabColor = "4472C4"

    workbook[
        "Resumo_Usinas"
    ].sheet_properties.tabColor = "70AD47"

    workbook[
        "Metadados"
    ].sheet_properties.tabColor = "A5A5A5"

    for nome_aba in [
        "Resultados_Arranjos",
        "Resumo_Usinas",
    ]:
        formatar_aba_resultado(
            workbook[nome_aba]
        )

    aba_metadados = workbook["Metadados"]
    estilizar_cabecalho(aba_metadados)
    ajustar_larguras(
        aba_metadados,
        largura_maxima=60,
    )
    aba_metadados.sheet_view.showGridLines = False

    arquivo_final = BytesIO()
    workbook.save(arquivo_final)

    return arquivo_final.getvalue()