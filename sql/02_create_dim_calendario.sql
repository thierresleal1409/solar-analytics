DROP TABLE IF EXISTS analytics.dim_calendario CASCADE;

CREATE TABLE analytics.dim_calendario (
    sk_data INTEGER PRIMARY KEY,

    data DATE
        NOT NULL
        UNIQUE,

    ano SMALLINT
        NOT NULL,

    semestre SMALLINT
        NOT NULL,

    trimestre SMALLINT
        NOT NULL,

    mes SMALLINT
        NOT NULL,

    nome_mes VARCHAR(15)
        NOT NULL,

    ano_mes CHAR(7)
        NOT NULL,

    dia_mes SMALLINT
        NOT NULL,

    dia_ano SMALLINT
        NOT NULL,

    dia_semana SMALLINT
        NOT NULL,

    nome_dia_semana VARCHAR(15)
        NOT NULL,

    semana_ano SMALLINT
        NOT NULL,

    eh_fim_semana BOOLEAN
        NOT NULL
);

WITH datas AS (
    SELECT
        data_gerada::DATE AS data
    FROM GENERATE_SERIES(
        DATE '2025-01-01',
        DATE '2025-12-31',
        INTERVAL '1 day'
    ) AS serie(data_gerada)
)

INSERT INTO analytics.dim_calendario (
    sk_data,
    data,
    ano,
    semestre,
    trimestre,
    mes,
    nome_mes,
    ano_mes,
    dia_mes,
    dia_ano,
    dia_semana,
    nome_dia_semana,
    semana_ano,
    eh_fim_semana
)
SELECT
    TO_CHAR(data, 'YYYYMMDD')::INTEGER,

    data,

    EXTRACT(YEAR FROM data)::SMALLINT,

    CASE
        WHEN EXTRACT(MONTH FROM data) <= 6
            THEN 1
        ELSE 2
    END::SMALLINT,

    EXTRACT(QUARTER FROM data)::SMALLINT,

    EXTRACT(MONTH FROM data)::SMALLINT,

    CASE EXTRACT(MONTH FROM data)::INTEGER
        WHEN 1 THEN 'Janeiro'
        WHEN 2 THEN 'Fevereiro'
        WHEN 3 THEN 'Março'
        WHEN 4 THEN 'Abril'
        WHEN 5 THEN 'Maio'
        WHEN 6 THEN 'Junho'
        WHEN 7 THEN 'Julho'
        WHEN 8 THEN 'Agosto'
        WHEN 9 THEN 'Setembro'
        WHEN 10 THEN 'Outubro'
        WHEN 11 THEN 'Novembro'
        WHEN 12 THEN 'Dezembro'
    END,

    TO_CHAR(data, 'YYYY-MM'),

    EXTRACT(DAY FROM data)::SMALLINT,

    EXTRACT(DOY FROM data)::SMALLINT,

    EXTRACT(ISODOW FROM data)::SMALLINT,

    CASE EXTRACT(ISODOW FROM data)::INTEGER
        WHEN 1 THEN 'Segunda-feira'
        WHEN 2 THEN 'Terça-feira'
        WHEN 3 THEN 'Quarta-feira'
        WHEN 4 THEN 'Quinta-feira'
        WHEN 5 THEN 'Sexta-feira'
        WHEN 6 THEN 'Sábado'
        WHEN 7 THEN 'Domingo'
    END,

    EXTRACT(WEEK FROM data)::SMALLINT,

    (
        EXTRACT(ISODOW FROM data)
        IN (6, 7)
    )
FROM datas
ORDER BY data;