CREATE OR REPLACE VIEW analytics.vw_desempenho_diario AS

WITH resumo_diario AS (
    SELECT
        u.sk_usina,
        u.id_usina,
        u.nome_usina,

        c.sk_data,
        c.data,
        c.ano,
        c.mes,
        c.nome_mes,
        c.ano_mes,
        c.dia_semana,
        c.nome_dia_semana,
        c.eh_fim_semana,

        SUM(
            f.geracao_esperada_kwh
        ) AS geracao_esperada_kwh,

        SUM(
            f.geracao_real_kwh
        ) AS geracao_real_kwh,

        SUM(
            f.energia_perdida_kwh
        ) AS energia_perdida_kwh,

        SUM(
            f.receita_real_brl
        ) AS receita_real_brl,

        SUM(
            f.receita_perdida_brl
        ) AS receita_perdida_brl,

        AVG(f.disponibilidade_pct)
            FILTER (
                WHERE f.status_operacional
                    <> 'Pré-operação'
            )
            AS disponibilidade_media_pct,

        AVG(f.performance_ratio_real)
            FILTER (
                WHERE f.radiacao_global_wm2 >= 50
                  AND f.status_operacional
                    <> 'Pré-operação'
            )
            * 100
            AS performance_ratio_medio_pct,

        SUM(
            f.radiacao_global_wm2
        ) / 1000.0
            AS irradiacao_diaria_kwh_m2,

        SUM(
            f.precipitacao_mm
        ) AS precipitacao_total_mm,

        AVG(
            f.temperatura_c
        ) AS temperatura_media_c,

        AVG(
            f.cobertura_nuvens_pct
        ) AS cobertura_nuvens_media_pct,

        COUNT(
            DISTINCT f.id_evento
        ) AS total_eventos,

        COUNT(*) FILTER (
            WHERE f.status_operacional
                = 'Pré-operação'
        ) AS horas_pre_operacao

    FROM analytics.fato_geracao_horaria AS f

    INNER JOIN analytics.dim_usina AS u
        ON u.sk_usina = f.sk_usina

    INNER JOIN analytics.dim_calendario AS c
        ON c.sk_data = f.sk_data

    GROUP BY
        u.sk_usina,
        u.id_usina,
        u.nome_usina,
        c.sk_data,
        c.data,
        c.ano,
        c.mes,
        c.nome_mes,
        c.ano_mes,
        c.dia_semana,
        c.nome_dia_semana,
        c.eh_fim_semana
),

metricas AS (
    SELECT
        resumo_diario.*,

        100.0
        * geracao_real_kwh
        / NULLIF(
            geracao_esperada_kwh,
            0
        ) AS eficiencia_geracao_pct,

        100.0
        * energia_perdida_kwh
        / NULLIF(
            geracao_esperada_kwh,
            0
        ) AS perda_geracao_pct

    FROM resumo_diario
)

SELECT
    sk_usina,
    id_usina,
    nome_usina,

    sk_data,
    data,
    ano,
    mes,
    nome_mes,
    ano_mes,
    dia_semana,
    nome_dia_semana,
    eh_fim_semana,

    ROUND(
        geracao_esperada_kwh::NUMERIC,
        2
    ) AS geracao_esperada_kwh,

    ROUND(
        geracao_real_kwh::NUMERIC,
        2
    ) AS geracao_real_kwh,

    ROUND(
        energia_perdida_kwh::NUMERIC,
        2
    ) AS energia_perdida_kwh,

    ROUND(
        eficiencia_geracao_pct::NUMERIC,
        2
    ) AS eficiencia_geracao_pct,

    ROUND(
        perda_geracao_pct::NUMERIC,
        2
    ) AS perda_geracao_pct,

    ROUND(
        receita_real_brl::NUMERIC,
        2
    ) AS receita_real_brl,

    ROUND(
        receita_perdida_brl::NUMERIC,
        2
    ) AS receita_perdida_brl,

    ROUND(
        disponibilidade_media_pct::NUMERIC,
        2
    ) AS disponibilidade_media_pct,

    ROUND(
        performance_ratio_medio_pct::NUMERIC,
        2
    ) AS performance_ratio_medio_pct,

    ROUND(
        irradiacao_diaria_kwh_m2::NUMERIC,
        2
    ) AS irradiacao_diaria_kwh_m2,

    ROUND(
        precipitacao_total_mm::NUMERIC,
        2
    ) AS precipitacao_total_mm,

    ROUND(
        temperatura_media_c::NUMERIC,
        2
    ) AS temperatura_media_c,

    ROUND(
        cobertura_nuvens_media_pct::NUMERIC,
        2
    ) AS cobertura_nuvens_media_pct,

    total_eventos,

    CASE
        WHEN horas_pre_operacao = 24
            THEN 'Pré-operação'

        WHEN geracao_esperada_kwh = 0
            THEN 'Sem geração esperada'

        WHEN eficiencia_geracao_pct < 85
          OR disponibilidade_media_pct < 90
            THEN 'Crítico'

        WHEN eficiencia_geracao_pct < 95
          OR disponibilidade_media_pct < 97
            THEN 'Atenção'

        ELSE 'Normal'
    END AS classificacao_desempenho

FROM metricas;