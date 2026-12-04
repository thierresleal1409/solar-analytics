WITH validacoes AS (

    SELECT
        1 AS ordem,
        'Quantidade de usinas' AS teste,
        15::BIGINT AS esperado,
        (
            SELECT COUNT(*)
            FROM analytics.dim_usina
        )::BIGINT AS encontrado

    UNION ALL

    SELECT
        2,
        'Quantidade de datas',
        365::BIGINT,
        (
            SELECT COUNT(*)
            FROM analytics.dim_calendario
        )::BIGINT

    UNION ALL

    SELECT
        3,
        'Registros da geração horária',
        131400::BIGINT,
        (
            SELECT COUNT(*)
            FROM analytics.fato_geracao_horaria
        )::BIGINT

    UNION ALL

    SELECT
        4,
        'Quantidade de eventos',
        77::BIGINT,
        (
            SELECT COUNT(*)
            FROM analytics.fato_eventos
        )::BIGINT

    UNION ALL

    SELECT
        5,
        'Registros da visão diária',
        5475::BIGINT,
        (
            SELECT COUNT(*)
            FROM analytics.vw_desempenho_diario
        )::BIGINT

    UNION ALL

    SELECT
        6,
        'Duplicidades por usina e hora',
        0::BIGINT,
        (
            SELECT COUNT(*)
            FROM (
                SELECT
                    sk_usina,
                    data_hora
                FROM analytics.fato_geracao_horaria
                GROUP BY
                    sk_usina,
                    data_hora
                HAVING COUNT(*) > 1
            ) AS duplicidades
        )::BIGINT

    UNION ALL

    SELECT
        7,
        'Nulos em campos obrigatórios',
        0::BIGINT,
        (
            SELECT COUNT(*)
            FROM analytics.fato_geracao_horaria
            WHERE sk_usina IS NULL
               OR sk_data IS NULL
               OR data_hora IS NULL
               OR geracao_esperada_kwh IS NULL
               OR geracao_real_kwh IS NULL
               OR energia_perdida_kwh IS NULL
        )::BIGINT

    UNION ALL

    SELECT
        8,
        'Valores negativos inválidos',
        0::BIGINT,
        (
            SELECT COUNT(*)
            FROM analytics.fato_geracao_horaria
            WHERE geracao_esperada_kwh < 0
               OR geracao_real_kwh < 0
               OR energia_perdida_kwh < 0
               OR receita_esperada_brl < 0
               OR receita_real_brl < 0
               OR receita_perdida_brl < 0
        )::BIGINT

    UNION ALL

    SELECT
        9,
        'Disponibilidade fora do intervalo',
        0::BIGINT,
        (
            SELECT COUNT(*)
            FROM analytics.fato_geracao_horaria
            WHERE disponibilidade_pct < 0
               OR disponibilidade_pct > 100
        )::BIGINT

    UNION ALL

    SELECT
        10,
        'Cálculo inconsistente de perda',
        0::BIGINT,
        (
            SELECT COUNT(*)
            FROM analytics.fato_geracao_horaria
            WHERE ABS(
                energia_perdida_kwh
                - GREATEST(
                    geracao_esperada_kwh
                    - geracao_real_kwh,
                    0
                )
            ) > 0.01
        )::BIGINT

    UNION ALL

    SELECT
        11,
        'Eventos sem cadastro correspondente',
        0::BIGINT,
        (
            SELECT COUNT(*)
            FROM analytics.fato_geracao_horaria AS g
            WHERE g.id_evento IS NOT NULL
              AND NOT EXISTS (
                  SELECT 1
                  FROM analytics.fato_eventos AS e
                  WHERE e.id_evento = g.id_evento
              )
        )::BIGINT

    UNION ALL

    SELECT
        12,
        'Usinas sem 8760 registros horários',
        0::BIGINT,
        (
            SELECT COUNT(*)
            FROM (
                SELECT
                    sk_usina
                FROM analytics.fato_geracao_horaria
                GROUP BY sk_usina
                HAVING COUNT(*) <> 8760
            ) AS usinas_incompletas
        )::BIGINT
)

SELECT
    teste,
    esperado,
    encontrado,

    CASE
        WHEN esperado = encontrado
            THEN 'APROVADO'
        ELSE 'REPROVADO'
    END AS resultado

FROM validacoes

ORDER BY ordem;