CREATE OR REPLACE VIEW analytics.vw_resumo_usinas AS

WITH resumo_geracao AS (
    SELECT
        sk_usina,

        SUM(
            geracao_esperada_kwh
        ) AS geracao_esperada_kwh,

        SUM(
            geracao_real_kwh
        ) AS geracao_real_kwh,

        SUM(
            energia_perdida_kwh
        ) AS energia_perdida_kwh,

        SUM(
            receita_esperada_brl
        ) AS receita_esperada_brl,

        SUM(
            receita_real_brl
        ) AS receita_real_brl,

        SUM(
            receita_perdida_brl
        ) AS receita_perdida_brl,

        AVG(disponibilidade_pct)
            FILTER (
                WHERE status_operacional
                    <> 'Pré-operação'
            )
            AS disponibilidade_media_pct,

        AVG(performance_ratio_real)
            FILTER (
                WHERE radiacao_global_wm2 >= 50
                  AND status_operacional
                    <> 'Pré-operação'
            )
            * 100
            AS performance_ratio_medio_pct

    FROM analytics.fato_geracao_horaria

    GROUP BY sk_usina
),

resumo_eventos AS (
    SELECT
        sk_usina,

        COUNT(*) AS total_eventos,

        COUNT(*) FILTER (
            WHERE planejado = TRUE
        ) AS eventos_planejados,

        COUNT(*) FILTER (
            WHERE planejado = FALSE
        ) AS eventos_nao_planejados,

        SUM(
            duracao_horas
        ) AS horas_em_eventos,

        SUM(
            custo_manutencao_brl
        ) AS custo_manutencao_brl,

        SUM(
            energia_perdida_kwh
        ) AS energia_perdida_eventos_kwh,

        SUM(
            receita_perdida_brl
        ) AS receita_perdida_eventos_brl

    FROM analytics.fato_eventos

    GROUP BY sk_usina
),

resumo_base AS (
    SELECT
        u.sk_usina,
        u.id_usina,
        u.nome_usina,
        u.municipio,
        u.uf,
        u.potencia_instalada_kwp,
        u.ilr,

        ROUND(
            g.geracao_esperada_kwh::NUMERIC,
            2
        ) AS geracao_esperada_kwh,

        ROUND(
            g.geracao_real_kwh::NUMERIC,
            2
        ) AS geracao_real_kwh,

        ROUND(
            g.energia_perdida_kwh::NUMERIC,
            2
        ) AS energia_perdida_kwh,

        ROUND(
            (
                100.0
                * g.geracao_real_kwh
                / NULLIF(
                    g.geracao_esperada_kwh,
                    0
                )
            )::NUMERIC,
            2
        ) AS eficiencia_geracao_pct,

        ROUND(
            (
                100.0
                * g.energia_perdida_kwh
                / NULLIF(
                    g.geracao_esperada_kwh,
                    0
                )
            )::NUMERIC,
            2
        ) AS perda_geracao_pct,

        ROUND(
            g.receita_esperada_brl::NUMERIC,
            2
        ) AS receita_esperada_brl,

        ROUND(
            g.receita_real_brl::NUMERIC,
            2
        ) AS receita_real_brl,

        ROUND(
            g.receita_perdida_brl::NUMERIC,
            2
        ) AS receita_perdida_brl,

        ROUND(
            g.disponibilidade_media_pct::NUMERIC,
            2
        ) AS disponibilidade_media_pct,

        ROUND(
            g.performance_ratio_medio_pct::NUMERIC,
            2
        ) AS performance_ratio_medio_pct,

        COALESCE(
            e.total_eventos,
            0
        ) AS total_eventos,

        COALESCE(
            e.eventos_planejados,
            0
        ) AS eventos_planejados,

        COALESCE(
            e.eventos_nao_planejados,
            0
        ) AS eventos_nao_planejados,

        COALESCE(
            e.horas_em_eventos,
            0
        ) AS horas_em_eventos,

        ROUND(
            COALESCE(
                e.custo_manutencao_brl,
                0
            )::NUMERIC,
            2
        ) AS custo_manutencao_brl,

        ROUND(
            (
                g.receita_perdida_brl
                + COALESCE(
                    e.custo_manutencao_brl,
                    0
                )
            )::NUMERIC,
            2
        ) AS impacto_financeiro_total_brl

    FROM analytics.dim_usina AS u

    INNER JOIN resumo_geracao AS g
        ON g.sk_usina = u.sk_usina

    LEFT JOIN resumo_eventos AS e
        ON e.sk_usina = u.sk_usina
)

SELECT
    resumo_base.*,

    DENSE_RANK() OVER (
        ORDER BY
            eficiencia_geracao_pct DESC
    ) AS ranking_eficiencia

FROM resumo_base;