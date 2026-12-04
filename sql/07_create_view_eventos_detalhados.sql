CREATE OR REPLACE VIEW analytics.vw_eventos_detalhados AS

WITH geracao_durante_evento AS (
    SELECT
        id_evento,

        COUNT(*) AS horas_registradas,

        SUM(
            geracao_esperada_kwh
        ) AS geracao_esperada_kwh,

        SUM(
            geracao_real_kwh
        ) AS geracao_real_kwh

    FROM analytics.fato_geracao_horaria

    WHERE id_evento IS NOT NULL

    GROUP BY id_evento
),

eventos_base AS (
    SELECT
        e.sk_evento,
        e.id_evento,

        u.sk_usina,
        u.id_usina,
        u.nome_usina,
        u.municipio,
        u.uf,
        u.potencia_instalada_kwp,

        c.sk_data,
        c.data AS data_inicio,
        c.ano,
        c.mes,
        c.nome_mes,
        c.ano_mes,

        e.inicio_evento,
        e.fim_evento,
        e.duracao_horas,

        e.tipo_evento,
        e.componente,
        e.planejado,

        CASE
            WHEN e.planejado = TRUE
                THEN 'Planejado'
            ELSE 'Não planejado'
        END AS tipo_planejamento,

        e.severidade,
        e.disponibilidade_evento_pct,

        COALESCE(
            g.horas_registradas,
            0
        ) AS horas_registradas,

        COALESCE(
            g.geracao_esperada_kwh,
            0
        ) AS geracao_esperada_kwh,

        COALESCE(
            g.geracao_real_kwh,
            0
        ) AS geracao_real_kwh,

        100.0
        * COALESCE(
            g.geracao_real_kwh,
            0
        )
        / NULLIF(
            g.geracao_esperada_kwh,
            0
        ) AS eficiencia_durante_evento_pct,

        e.energia_perdida_kwh,
        e.receita_perdida_brl,
        e.custo_manutencao_brl,

        (
            e.receita_perdida_brl
            + e.custo_manutencao_brl
        ) AS impacto_financeiro_total_brl,

        (
            e.receita_perdida_brl
            + e.custo_manutencao_brl
        )
        / NULLIF(
            e.duracao_horas,
            0
        ) AS impacto_financeiro_por_hora_brl,

        e.status_evento,
        e.dado_simulado

    FROM analytics.fato_eventos AS e

    INNER JOIN analytics.dim_usina AS u
        ON u.sk_usina = e.sk_usina

    INNER JOIN analytics.dim_calendario AS c
        ON c.sk_data = e.sk_data_inicio

    LEFT JOIN geracao_durante_evento AS g
        ON g.id_evento = e.id_evento
)

SELECT
    sk_evento,
    id_evento,

    sk_usina,
    id_usina,
    nome_usina,
    municipio,
    uf,
    potencia_instalada_kwp,

    sk_data,
    data_inicio,
    ano,
    mes,
    nome_mes,
    ano_mes,

    inicio_evento,
    fim_evento,
    duracao_horas,

    tipo_evento,
    componente,
    planejado,
    tipo_planejamento,
    severidade,

    ROUND(
        disponibilidade_evento_pct::NUMERIC,
        2
    ) AS disponibilidade_evento_pct,

    horas_registradas,

    ROUND(
        geracao_esperada_kwh::NUMERIC,
        2
    ) AS geracao_esperada_kwh,

    ROUND(
        geracao_real_kwh::NUMERIC,
        2
    ) AS geracao_real_kwh,

    ROUND(
        eficiencia_durante_evento_pct::NUMERIC,
        2
    ) AS eficiencia_durante_evento_pct,

    ROUND(
        energia_perdida_kwh::NUMERIC,
        2
    ) AS energia_perdida_kwh,

    ROUND(
        receita_perdida_brl::NUMERIC,
        2
    ) AS receita_perdida_brl,

    ROUND(
        custo_manutencao_brl::NUMERIC,
        2
    ) AS custo_manutencao_brl,

    ROUND(
        impacto_financeiro_total_brl::NUMERIC,
        2
    ) AS impacto_financeiro_total_brl,

    ROUND(
        impacto_financeiro_por_hora_brl::NUMERIC,
        2
    ) AS impacto_financeiro_por_hora_brl,

    CASE
        WHEN severidade = 'Crítica'
          OR eficiencia_durante_evento_pct < 30
          OR impacto_financeiro_total_brl >= 15000
            THEN 'Prioridade 1'

        WHEN severidade = 'Alta'
          OR eficiencia_durante_evento_pct < 60
          OR impacto_financeiro_total_brl >= 8000
            THEN 'Prioridade 2'

        WHEN severidade = 'Média'
          OR impacto_financeiro_total_brl >= 3000
            THEN 'Prioridade 3'

        ELSE 'Prioridade 4'
    END AS prioridade_atendimento,

    DENSE_RANK() OVER (
        ORDER BY
            impacto_financeiro_total_brl DESC
    ) AS ranking_impacto_financeiro,

    status_evento,
    dado_simulado

FROM eventos_base;