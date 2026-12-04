DROP TABLE IF EXISTS analytics.fato_geracao_horaria CASCADE;

CREATE TABLE analytics.fato_geracao_horaria (
    sk_geracao BIGINT
        GENERATED ALWAYS AS IDENTITY
        PRIMARY KEY,

    sk_usina SMALLINT
        NOT NULL,

    sk_data INTEGER
        NOT NULL,

    data_hora TIMESTAMP
        NOT NULL,

    hora SMALLINT
        NOT NULL
        CHECK (hora BETWEEN 0 AND 23),

    id_evento VARCHAR(10),

    temperatura_c DOUBLE PRECISION,
    umidade_relativa_pct DOUBLE PRECISION,
    precipitacao_mm DOUBLE PRECISION,
    cobertura_nuvens_pct DOUBLE PRECISION,
    velocidade_vento_kmh DOUBLE PRECISION,
    radiacao_global_wm2 DOUBLE PRECISION,
    radiacao_direta_wm2 DOUBLE PRECISION,
    radiacao_difusa_wm2 DOUBLE PRECISION,

    geracao_esperada_kwh DOUBLE PRECISION
        NOT NULL
        CHECK (geracao_esperada_kwh >= 0),

    geracao_real_kwh DOUBLE PRECISION
        NOT NULL
        CHECK (geracao_real_kwh >= 0),

    energia_perdida_kwh DOUBLE PRECISION
        NOT NULL
        CHECK (energia_perdida_kwh >= 0),

    disponibilidade_pct DOUBLE PRECISION
        CHECK (
            disponibilidade_pct
            BETWEEN 0 AND 100
        ),

    performance_ratio_real DOUBLE PRECISION,

    temperatura_celula_estimada_c
        DOUBLE PRECISION,

    fator_temperatura DOUBLE PRECISION,
    fator_eficiencia_operacional
        DOUBLE PRECISION,

    tarifa_kwh_brl DOUBLE PRECISION,

    receita_esperada_brl DOUBLE PRECISION,
    receita_real_brl DOUBLE PRECISION,
    receita_perdida_brl DOUBLE PRECISION,

    status_operacional VARCHAR(50),
    dado_simulado BOOLEAN NOT NULL,

    CONSTRAINT fk_fato_usina
        FOREIGN KEY (sk_usina)
        REFERENCES analytics.dim_usina (
            sk_usina
        ),

    CONSTRAINT fk_fato_calendario
        FOREIGN KEY (sk_data)
        REFERENCES analytics.dim_calendario (
            sk_data
        ),

    CONSTRAINT uq_fato_usina_data_hora
        UNIQUE (
            sk_usina,
            data_hora
        )
);
INSERT INTO analytics.fato_geracao_horaria (
    sk_usina,
    sk_data,
    data_hora,
    hora,
    id_evento,

    temperatura_c,
    umidade_relativa_pct,
    precipitacao_mm,
    cobertura_nuvens_pct,
    velocidade_vento_kmh,
    radiacao_global_wm2,
    radiacao_direta_wm2,
    radiacao_difusa_wm2,

    geracao_esperada_kwh,
    geracao_real_kwh,
    energia_perdida_kwh,
    disponibilidade_pct,
    performance_ratio_real,

    temperatura_celula_estimada_c,
    fator_temperatura,
    fator_eficiencia_operacional,

    tarifa_kwh_brl,
    receita_esperada_brl,
    receita_real_brl,
    receita_perdida_brl,

    status_operacional,
    dado_simulado
)
SELECT
    du.sk_usina,
    dc.sk_data,

    g.data_hora,

    EXTRACT(
        HOUR FROM g.data_hora
    )::SMALLINT AS hora,

    g.id_evento,

    c.temperatura_c,
    c.umidade_relativa_pct,
    c.precipitacao_mm,
    c.cobertura_nuvens_pct,
    c.velocidade_vento_kmh,
    c.radiacao_global_wm2,
    c.radiacao_direta_wm2,
    c.radiacao_difusa_wm2,

    g.geracao_esperada_kwh,
    g.geracao_real_kwh,
    g.energia_perdida_kwh,
    g.disponibilidade_pct,
    g.performance_ratio_real,

    g.temperatura_celula_estimada_c,
    g.fator_temperatura,
    g.fator_eficiencia_operacional,

    g.tarifa_kwh_brl,
    g.receita_esperada_brl,
    g.receita_real_brl,
    g.receita_perdida_brl,

    g.status_operacional,
    g.dado_simulado

FROM staging.geracao_horaria AS g

INNER JOIN staging.clima_horario AS c
    ON c.id_usina = g.id_usina
    AND c.data_hora = g.data_hora

INNER JOIN analytics.dim_usina AS du
    ON du.id_usina = g.id_usina

INNER JOIN analytics.dim_calendario AS dc
    ON dc.data = g.data_hora::DATE

ORDER BY
    du.sk_usina,
    g.data_hora;


CREATE INDEX idx_fato_geracao_sk_data
    ON analytics.fato_geracao_horaria (
        sk_data
    );


CREATE INDEX idx_fato_geracao_id_evento
    ON analytics.fato_geracao_horaria (
        id_evento
    )
    WHERE id_evento IS NOT NULL;


ANALYZE analytics.fato_geracao_horaria;