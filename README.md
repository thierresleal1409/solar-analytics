<div align="center">

# ☀️ Solar Analytics

### Previsão e análise de geração solar orientada por dados climáticos

Aplicação end-to-end desenvolvida para transformar informações de usinas, condições climáticas e medições reais em previsões, análises de desempenho e relatórios interativos.

[![Aplicação Online](https://img.shields.io/badge/Acessar_aplicação-Streamlit-FF4B4B?style=for-the-badge&logo=streamlit&logoColor=white)](https://solar-analytics-thierres.streamlit.app)

![Python](https://img.shields.io/badge/Python-3.14-3776AB?style=flat-square&logo=python&logoColor=white)
![Streamlit](https://img.shields.io/badge/Streamlit-1.68-FF4B4B?style=flat-square&logo=streamlit&logoColor=white)
![Pandas](https://img.shields.io/badge/Pandas-Análise_de_dados-150458?style=flat-square&logo=pandas&logoColor=white)
![Scikit-learn](https://img.shields.io/badge/Scikit--learn-Machine_Learning-F7931E?style=flat-square&logo=scikitlearn&logoColor=white)
![Status](https://img.shields.io/badge/Status-Online-16803A?style=flat-square)

</div>

---

## Visão geral

O **Solar Analytics** é uma aplicação web para previsão e análise de geração de energia solar.

A solução combina dados técnicos dos arranjos fotovoltaicos, localização geográfica, condições climáticas e um modelo de Machine Learning para calcular a geração esperada.

O sistema oferece dois fluxos principais:

- **Previsão individual:** simulação rápida para um arranjo e uma data.
- **Processamento em lote:** análise de várias usinas, arranjos e datas por meio de uma planilha Excel.

Ao final do processamento em lote, o usuário recebe uma planilha enriquecida e um relatório HTML interativo pronto para compartilhar.

---

## Aplicação online

Acesse a versão publicada:

### [solar-analytics-thierres.streamlit.app](https://solar-analytics-thierres.streamlit.app)

> Aplicações hospedadas gratuitamente no Streamlit Community Cloud podem entrar em hibernação após um período sem acessos. Caso isso aconteça, basta solicitar a reativação na própria página.

---

## Demonstração visual

### Interface e processamento em lote

[![Interface do Solar Analytics](docs/images/01_interface_processamento.png)](docs/images/01_interface_processamento.png)

_Interface principal e acesso ao processamento de múltiplas usinas, arranjos e datas._

### Modelo de entrada e upload

[![Exemplo da planilha e área de upload](docs/images/02_processamento_lote.png)](docs/images/02_processamento_lote.png)

_Exemplo de preenchimento, regras das informações e envio da planilha para processamento._

### Relatório interativo

[![Indicadores do relatório solar](docs/images/03_relatorio_indicadores.png)](docs/images/03_relatorio_indicadores.png)

_Indicadores consolidados de potência, geração esperada, geração real, desvios e alertas._

### Análise automática e comparação da geração

[![Análise automática e gráfico](docs/images/04_relatorio_analise.png)](docs/images/04_relatorio_analise.png)

_Conclusões automáticas e comparação entre a geração esperada e a geração real._

### Resultados detalhados por usina e data

[![Tabela de resultados detalhados](docs/images/05_relatorio_tabela.png)](docs/images/05_relatorio_tabela.png)

_Consolidação dos resultados por usina e data, incluindo cobertura, desvios, alertas e classificação de status._

---

## Problema de negócio

A geração de energia solar varia de acordo com fatores como:

- localização da usina;
- data analisada;
- irradiação solar;
- temperatura;
- potência instalada;
- inclinação dos painéis;
- orientação dos módulos;
- condições operacionais do arranjo.

Comparar apenas a geração registrada entre diferentes usinas pode produzir conclusões incorretas. O Solar Analytics cria uma referência esperada para cada contexto e permite identificar diferenças relevantes entre a geração prevista e a geração real.

---

## Principais funcionalidades

### Previsão individual

- Seleção da data da previsão.
- Localização por endereço ou coordenadas.
- Geocodificação automática do endereço.
- Consulta das condições climáticas.
- Entrada da potência instalada.
- Configuração da inclinação e orientação dos painéis.
- Estimativa da geração esperada para o dia.
- Exibição das variáveis climáticas utilizadas.

### Processamento em lote

- Download do modelo oficial de planilha.
- Upload de arquivos Excel.
- Processamento de múltiplas usinas, arranjos e datas.
- Validação automática da estrutura da planilha.
- Consulta climática por combinação de data e localização.
- Geocodificação com cache.
- Previsão individual de cada registro.
- Consolidação dos resultados por usina e data.
- Comparação entre geração esperada e geração real.
- Classificação de desvios e alertas.
- Exportação de uma planilha Excel enriquecida.
- Geração de relatório HTML interativo.

---

## Fluxo da solução

```mermaid
flowchart TD
    A["Entrada individual ou Excel"] --> B["Validação e padronização"]
    B --> C["Geocodificação da localização"]
    C --> D["Consulta de dados climáticos"]
    D --> E["Modelo de previsão solar"]
    E --> F["Consolidação e análise"]
    F --> G["Excel enriquecido"]
    F --> H["Relatório HTML interativo"]
```

---

## Estrutura da entrada em lote

O modelo oficial pode ser baixado diretamente na aplicação.

Cada linha representa uma combinação de:

- data;
- usina;
- arranjo homogêneo;
- localização;
- características técnicas;
- geração real, quando disponível.

| Informação | Obrigatoriedade | Finalidade |
|---|---:|---|
| Data | Obrigatória | Define o período da consulta climática |
| Identificação da usina | Obrigatória | Permite consolidar os resultados |
| Identificação do arranjo | Obrigatória | Define a granularidade técnica |
| Endereço ou coordenadas | Obrigatória | Determina a localização da consulta |
| Potência instalada | Obrigatória | Dimensiona a geração prevista |
| Inclinação | Obrigatória | Representa a configuração dos painéis |
| Orientação | Obrigatória | Representa a direção dos painéis |
| Geração real | Opcional | Permite calcular desvios e alertas |

A planilha pode conter diferentes datas e diferentes localidades. Cada combinação é processada utilizando as condições climáticas correspondentes.

---

## Resultados gerados

### Planilha Excel enriquecida

O arquivo final contém:

- dados originais;
- endereço geocodificado;
- latitude e longitude;
- fonte da geocodificação;
- dados climáticos consultados;
- potência instalada;
- geração esperada;
- geração real;
- desvio em kWh;
- desvio percentual;
- déficit percentual;
- alertas;
- classificação de status;
- informações de rastreabilidade.

### Relatório HTML interativo

O relatório apresenta:

- potência total analisada;
- geração esperada;
- geração real registrada;
- cobertura das medições;
- desvio consolidado;
- quantidade de alertas;
- análise automática;
- comparação entre geração esperada e real;
- desvio por usina;
- distribuição dos status;
- evolução temporal;
- resultados detalhados;
- metodologia e rastreabilidade.

---

## Metodologia

O pipeline executa as seguintes etapas:

1. Recepção e validação dos dados.
2. Padronização das datas e dos campos numéricos.
3. Identificação da localização informada.
4. Geocodificação do endereço, quando necessária.
5. Consulta das condições climáticas da data.
6. Preparação das variáveis utilizadas pelo modelo.
7. Cálculo da geração esperada.
8. Comparação com a geração real disponível.
9. Consolidação dos resultados.
10. Geração do Excel e do relatório HTML.

---

## Fontes de dados

- **Dados climáticos:** [Open-Meteo](https://open-meteo.com/)
- **Geocodificação:** [OpenStreetMap](https://www.openstreetmap.org/) e Nominatim
- **Dados técnicos e medições:** planilha fornecida pelo usuário
- **Modelo de previsão:** versão `1.0.0`

---

## Tecnologias utilizadas

| Área | Tecnologias |
|---|---|
| Linguagem | Python |
| Interface web | Streamlit |
| Manipulação de dados | Pandas e NumPy |
| Machine Learning | Scikit-learn e Joblib |
| Requisições HTTP | Requests |
| Visualizações | Plotly |
| Templates HTML | Jinja2 |
| Arquivos Excel | OpenPyXL |
| Banco de dados e SQL | PostgreSQL, SQLAlchemy e scripts SQL |
| Dados climáticos | Open-Meteo |
| Geocodificação | OpenStreetMap/Nominatim |
| Versionamento | Git e GitHub |
| Hospedagem | Streamlit Community Cloud |

---

## Estrutura do projeto

```text
solar-analytics/
├── .streamlit/                  # Configuração visual do Streamlit
├── data/
│   └── raw/                     # Dados brutos do projeto
├── modelos/                     # Modelo de Machine Learning serializado
├── notebooks/                   # Análises e desenvolvimento do modelo
├── sql/                         # Tabelas, views e validações SQL
├── src/                         # Serviços e pipeline da aplicação
├── templates/                   # Planilha-modelo e template do relatório
├── app.py                       # Interface web principal
├── requirements.txt             # Dependências do projeto
└── README.md                    # Documentação
```

---

## Executando localmente

### 1. Clone o repositório

```bash
git clone https://github.com/thierresleal1409/solar-analytics.git
cd solar-analytics
```

### 2. Crie o ambiente virtual

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

### 3. Instale as dependências

```powershell
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

### 4. Execute a aplicação

```powershell
python -m streamlit run app.py
```

A aplicação ficará disponível localmente em:

```text
http://localhost:8501
```

---

## Estrutura analítica em SQL

O repositório também contém scripts para construção de uma camada analítica, incluindo:

- calendário;
- fatos de geração horária;
- fatos de eventos;
- views de desempenho diário;
- views de eventos detalhados;
- views de alertas operacionais;
- validações de qualidade dos dados.

Essa estrutura permite evoluir o projeto para persistência histórica, dashboards e análises operacionais de longo prazo.

---

## Limitações e interpretação dos resultados

As previsões representam estimativas produzidas a partir dos dados disponíveis e das características informadas.

Os alertas indicam desvios estatísticos em relação à geração esperada, mas não determinam automaticamente a causa de um problema operacional. Os resultados devem ser utilizados como apoio à análise e à tomada de decisão.

---

## Próximas evoluções

- Persistência dos processamentos em banco de dados.
- Autenticação de usuários.
- Histórico de relatórios gerados.
- Monitoramento contínuo das usinas.
- Retreinamento automatizado do modelo.
- Testes automatizados do pipeline.
- API para integração com outros sistemas.
- Dashboard histórico de desempenho.
- Conteinerização da aplicação.

---

## Autor

**Thierres Douglas Leal dos Santos**

Engenheiro de Produção com atuação em dados, automação de processos, Business Intelligence e desenvolvimento de soluções analíticas.

- GitHub: [@thierresleal1409](https://github.com/thierresleal1409)
- Aplicação: [Solar Analytics](https://solar-analytics-thierres.streamlit.app)

---

<div align="center">

Projeto end-to-end desenvolvido com **Python, SQL/PostgreSQL, Machine Learning, APIs climáticas e Streamlit**.

</div>