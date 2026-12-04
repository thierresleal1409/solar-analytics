CREATE OR REPLACE VIEW analytics.vw_alertas_operacionais AS

WITH alertas_base AS (
    SELECT
        CONCAT(
            id_usina,
            '-',
            TO_CHAR(data, 'YYYYMMDD')
        ) AS id_alerta,

        sk_usina,
        id_usina,
        nome_usina,

        sk_data,
        data,
        nome_dia_semana,
        nome_mes,
        ano_mes,

        geracao_esperada_kwh,
        geracao_real_kwh,
        energia_perdida_kwh,
        eficiencia_geracao_pct,
        perda_geracao_pct,

        receita_real_brl,
        receita_perdida_brl,

        disponibilidade_media_pct,
        performance_ratio_medio_pct,

        irradiacao_diaria_kwh_m2,
        precipitacao_total_mm,
        temperatura_media_c,
        cobertura_nuvens_media_pct,

        total_eventos,
        classificacao_desempenho,

        CASE
            WHEN total_eventos > 0
             AND disponibilidade_media_pct < 90
                THEN
                    'Evento com indisponibilidade crítica'

            WHEN total_eventos > 0
                THEN
                    'Evento operacional'

            WHEN eficiencia_geracao_pct < 85
                THEN
                    'Queda severa de geração'

            WHEN eficiencia_geracao_pct < 95
                THEN
                    'Desempenho abaixo do esperado'

            ELSE
                'Monitoramento preventivo'
        END AS tipo_alerta,

        CASE
            WHEN total_eventos > 0
                THEN
                    'Causa operacional'

            WHEN precipitacao_total_mm >= 1
              OR cobertura_nuvens_media_pct >= 70
                THEN
                    'Provável influência climática'

            ELSE
                'Possível ineficiência técnica'
        END AS causa_provavel,

        CASE
            WHEN total_eventos > 0
             AND disponibilidade_media_pct < 90
                THEN
                    'Priorizar diagnóstico e manutenção'

            WHEN total_eventos > 0
                THEN
                    'Consultar eventos operacionais'

            WHEN precipitacao_total_mm >= 1
              OR cobertura_nuvens_media_pct >= 70
                THEN
                    'Monitorar: possível efeito climático'

            ELSE
                'Inspecionar módulos e inversores'
        END AS acao_recomendada

    FROM analytics.vw_desempenho_diario

    WHERE classificacao_desempenho
        IN ('Crítico', 'Atenção')

       OR total_eventos > 0
)

SELECT
    alertas_base.*,

    ROW_NUMBER() OVER (
        ORDER BY
            CASE classificacao_desempenho
                WHEN 'Crítico' THEN 1
                WHEN 'Atenção' THEN 2
                ELSE 3
            END,

            receita_perdida_brl DESC,

            data DESC
    ) AS ordem_prioridade

FROM alertas_base;