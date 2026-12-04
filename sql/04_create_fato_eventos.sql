DROP TABLE IF EXISTS analytics.fato_eventos CASCADE;

CREATE TABLE analytics.fato_eventos (
    sk_evento BIGINT
        GENERATED ALWAYS AS IDENTITY
        PRIMARY KEY,

    id_evento VARCHAR(10)
        NOT NULL
        UNIQUE,

    sk_usina SMALLINT
        NOT NULL,

    sk_data_inicio INTEGER
        NOT NULL,

    inicio_evento TIMESTAMP
        NOT NULL,

    fim_evento TIMESTAMP
        NOT NULL,

    duracao_horas INTEGER
        NOT NULL
        CHECK (duracao_horas > 0),

    tipo_evento VARCHAR(50)
        NOT NULL,

    componente VARCHAR(80)
        NOT NULL,

    planejado BOOLEAN
        NOT NULL,

    severidade VARCHAR(20)
        NOT NULL,

    disponibilidade_evento_pct
        DOUBLE PRECISION
        CHECK (
            disponibilidade_evento_pct
            BETWEEN 0 AND 100
        ),

    custo_manutencao_brl
        DOUBLE PRECISION
        CHECK (custo_manutencao_brl >= 0),

    energia_perdida_kwh
        DOUBLE PRECISION
        NOT NULL
        CHECK (energia_perdida_kwh >= 0),

    receita_perdida_brl
        DOUBLE PRECISION
        NOT NULL
        CHECK (receita_perdida_brl >= 0),

    status_evento VARCHAR(30),
    dado_simulado BOOLEAN NOT NULL,

    CONSTRAINT fk_evento_usina
        FOREIGN KEY (sk_usina)
        REFERENCES analytics.dim_usina (
            sk_usina
        ),

    CONSTRAINT fk_evento_calendario
        FOREIGN KEY (sk_data_inicio)
        REFERENCES analytics.dim_calendario (
            sk_data
        ),

    CONSTRAINT ck_periodo_evento
        CHECK (fim_evento > inicio_evento)
);


WITH perdas_por_evento AS (
    SELECT
        id_evento,

        SUM(
            energia_perdida_kwh
        ) AS energia_perdida_kwh,

        SUM(
            receita_perdida_brl
        ) AS receita_perdida_brl

    FROM analytics.fato_geracao_horaria

    WHERE id_evento IS NOT NULL

    GROUP BY id_evento
)

INSERT INTO analytics.fato_eventos (
    id_evento,
    sk_usina,
    sk_data_inicio,
    inicio_evento,
    fim_evento,
    duracao_horas,
    tipo_evento,
    componente,
    planejado,
    severidade,
    disponibilidade_evento_pct,
    custo_manutencao_brl,
    energia_perdida_kwh,
    receita_perdida_brl,
    status_evento,
    dado_simulado
)
SELECT
    e.id_evento,
    du.sk_usina,
    dc.sk_data,
    e.inicio_evento,
    e.fim_evento,
    e.duracao_horas,
    e.tipo_evento,
    e.componente,

    CASE
        WHEN e.planejado = 'Sim'
            THEN TRUE
        ELSE FALSE
    END AS planejado,

    e.severidade,

    e.fator_disponibilidade
        * 100
        AS disponibilidade_evento_pct,

    e.custo_manutencao_brl,

    COALESCE(
        p.energia_perdida_kwh,
        0
    ),

    COALESCE(
        p.receita_perdida_brl,
        0
    ),

    e.status_evento,
    e.dado_simulado

FROM staging.eventos_operacionais AS e

INNER JOIN analytics.dim_usina AS du
    ON du.id_usina = e.id_usina

INNER JOIN analytics.dim_calendario AS dc
    ON dc.data = e.inicio_evento::DATE

LEFT JOIN perdas_por_evento AS p
    ON p.id_evento = e.id_evento

ORDER BY e.id_evento;


CREATE INDEX idx_fato_eventos_sk_usina
    ON analytics.fato_eventos (
        sk_usina
    );


CREATE INDEX idx_fato_eventos_sk_data
    ON analytics.fato_eventos (
        sk_data_inicio
    );


ANALYZE analytics.fato_eventos;