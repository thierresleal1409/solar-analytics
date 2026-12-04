import random
from datetime import date, timedelta
from pathlib import Path

import pandas as pd


random.seed(42)

CIDADES = [
    ("Santa Luzia", -19.7697, -43.8514),
    ("Belo Horizonte", -19.9167, -43.9345),
    ("Contagem", -19.9321, -44.0539),
    ("Betim", -19.9678, -44.1983),
    ("Sete Lagoas", -19.4658, -44.2467),
    ("Montes Claros", -16.7286, -43.8582),
    ("Uberlândia", -18.9186, -48.2772),
    ("Uberaba", -19.7474, -47.9392),
    ("Divinópolis", -20.1435, -44.8907),
    ("Juiz de Fora", -21.7624, -43.3434),
    ("Governador Valadares", -18.8549, -41.9559),
    ("Ipatinga", -19.4703, -42.5476),
    ("Varginha", -21.5514, -45.4303),
    ("Poços de Caldas", -21.7878, -46.5614),
    ("Patos de Minas", -18.5789, -46.5185),
]

CAPACIDADES_DESEJADAS = [
    300, 450, 500, 650, 750,
    900, 1100, 1250, 1400, 1600,
    1800, 2000, 550, 800, 1000,
]

CLASSES_CONSUMO = ["Comercial", "Industrial", "Rural"]
MODALIDADES = [
    "Autoconsumo remoto",
    "Geração compartilhada",
    "Junto à carga",
]
ORIENTACOES = ["Norte", "Nordeste", "Noroeste"]

data_inicial = date(2019, 1, 1)
data_final = date(2025, 12, 31)
intervalo_dias = (data_final - data_inicial).days

registros = []

for indice, (cidade, latitude, longitude) in enumerate(CIDADES):
    potencia_modulo_wp = random.choice([550, 565, 585])
    capacidade_desejada = CAPACIDADES_DESEJADAS[indice]

    quantidade_modulos = round(
        capacidade_desejada * 1000 / potencia_modulo_wp
    )

    potencia_instalada_kwp = round(
        quantidade_modulos * potencia_modulo_wp / 1000,
        2,
    )

    ilr = random.uniform(1.12, 1.28)
    potencia_inversores_kw = round(potencia_instalada_kwp / ilr, 2)

    quantidade_inversores = max(
        1,
        round(potencia_inversores_kw / 100),
    )

    data_conexao = data_inicial + timedelta(
        days=random.randint(0, intervalo_dias)
    )

    registros.append(
        {
            "id_usina": f"UFV{indice + 1:03d}",
            "nome_usina": f"UFV {cidade}",
            "municipio": cidade,
            "uf": "MG",
            "latitude": latitude,
            "longitude": longitude,
            "potencia_instalada_kwp": potencia_instalada_kwp,
            "potencia_inversores_kw": potencia_inversores_kw,
            "quantidade_modulos": quantidade_modulos,
            "potencia_modulo_wp": potencia_modulo_wp,
            "quantidade_inversores": quantidade_inversores,
            "data_conexao": data_conexao.isoformat(),
            "inclinacao_graus": random.randint(15, 25),
            "orientacao": random.choice(ORIENTACOES),
            "classe_consumo": random.choice(CLASSES_CONSUMO),
            "modalidade": random.choice(MODALIDADES),
            "status_operacional": "Operacional",
        }
    )

df_usinas = pd.DataFrame(registros)

pasta_projeto = Path(__file__).resolve().parents[1]
arquivo_saida = pasta_projeto / "data" / "raw" / "usinas.csv"

df_usinas.to_csv(
    arquivo_saida,
    index=False,
    encoding="utf-8-sig",
)

print("Base de usinas criada com sucesso!")
print(f"Quantidade de usinas: {len(df_usinas)}")
print(f"Arquivo: {arquivo_saida}")