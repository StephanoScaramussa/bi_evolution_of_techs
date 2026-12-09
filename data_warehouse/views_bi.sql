-- =============================================================================
-- Camada Analítica para Business Intelligence (Índices + Views SQL)
-- Projeto: Evolução e Valorização das Tecnologias no Desenvolvimento de Software
-- SGBD: PostgreSQL (executado automaticamente ao final de etl/warehouse/loader.py)
-- Consumo: Power BI Desktop (Modo Importação recomendado)
-- =============================================================================

-- -----------------------------------------------------------------------------
-- 1. ÍNDICES DE PERFORMANCE PARA CONSULTAS ANALÍTICAS E IMPORTAÇÃO NO POWER BI
-- -----------------------------------------------------------------------------

CREATE INDEX IF NOT EXISTS idx_fato_gh_tech_tempo
    ON fato_atividade_github (sk_tecnologia, sk_tempo_mes);

CREATE INDEX IF NOT EXISTS idx_fato_gh_bot_event
    ON fato_atividade_github (is_bot, event_type, sk_tempo_mes);

CREATE INDEX IF NOT EXISTS idx_fato_sede_tech_tempo
    ON fato_interacao_sede (sk_tecnologia, sk_tempo_mes);

CREATE INDEX IF NOT EXISTS idx_fato_sods_tempo_tech_rel
    ON fato_mercado_sods (sk_tempo_anual, sk_tecnologia, tipo_relacao);

CREATE INDEX IF NOT EXISTS idx_fato_sods_geo
    ON fato_mercado_sods (sk_geografia);

CREATE INDEX IF NOT EXISTS idx_fato_sods_perfil
    ON fato_mercado_sods (sk_perfil);

-- -----------------------------------------------------------------------------
-- 2. VIEW AUXILIAR: DIMENSÃO ANUAL (PONTE LIMPA PARA RELACIONAMENTOS ANUAIS)
-- -----------------------------------------------------------------------------

CREATE OR REPLACE VIEW vw_dim_ano AS
SELECT DISTINCT
    ano,
    (ano * 100 + 1) AS sk_tempo_anual,
    MAKE_DATE(ano, 1, 1) AS data_ano
FROM dim_tempo
ORDER BY ano;

-- -----------------------------------------------------------------------------
-- 3. VIEW MENSAL (GH ARCHIVE x SEDE — 1:1 NA JANELA DIA 15 14h UTC)
--    Atende: Dashboard 1 (Evolução Temporal), Dashboard 3 (Atrito Técnico)
-- -----------------------------------------------------------------------------

CREATE OR REPLACE VIEW vw_mensal_gh_sede AS
WITH gh_mensal AS (
    SELECT
        sk_tempo_mes,
        sk_tecnologia,
        SUM(qtd_eventos) FILTER (WHERE is_bot = FALSE) AS gh_eventos_humanos,
        SUM(qtd_eventos) FILTER (WHERE is_bot = TRUE)  AS gh_eventos_bots,
        SUM(qtd_eventos)                               AS gh_eventos_total,
        SUM(qtd_eventos) FILTER (WHERE is_bot = FALSE AND event_type = 'PushEvent')        AS gh_push_eventos,
        SUM(qtd_eventos) FILTER (WHERE is_bot = FALSE AND event_type = 'PullRequestEvent') AS gh_pr_eventos,
        SUM(qtd_eventos) FILTER (WHERE is_bot = FALSE AND event_type = 'WatchEvent')       AS gh_watch_eventos,
        SUM(qtd_eventos) FILTER (WHERE is_bot = FALSE AND event_type = 'ForkEvent')        AS gh_fork_eventos,
        SUM(qtd_eventos) FILTER (WHERE is_bot = FALSE AND event_type = 'CreateEvent')      AS gh_create_eventos,
        SUM(qtd_eventos) FILTER (WHERE is_bot = FALSE AND event_type = 'IssuesEvent')      AS gh_issues_eventos,
        SUM(qtd_eventos) FILTER (WHERE is_bot = FALSE AND event_type = 'ReleaseEvent')     AS gh_release_eventos,
        SUM(qtd_novos_repos) FILTER (WHERE is_bot = FALSE)                                 AS gh_novos_repos,
        SUM(repos_distintos) FILTER (WHERE is_bot = FALSE AND event_type = 'PullRequestEvent') AS gh_pr_repos_distintos,
        SUM(atores_distintos) FILTER (WHERE is_bot = FALSE AND event_type = 'PullRequestEvent') AS gh_pr_atores_distintos
    FROM fato_atividade_github
    GROUP BY sk_tempo_mes, sk_tecnologia
),
gh_totais_mes AS (
    SELECT
        sk_tempo_mes,
        SUM(COALESCE(gh_eventos_humanos, 0)) AS total_gh_humanos_mes,
        SUM(COALESCE(gh_pr_eventos, 0))      AS total_gh_pr_mes
    FROM gh_mensal
    GROUP BY sk_tempo_mes
),
sede_totais_mes AS (
    SELECT
        sk_tempo_mes,
        SUM(qtd_perguntas) AS total_sede_perguntas_mes
    FROM fato_interacao_sede
    GROUP BY sk_tempo_mes
),
chaves_ativas AS (
    SELECT sk_tempo_mes, sk_tecnologia FROM gh_mensal
    UNION
    SELECT sk_tempo_mes, sk_tecnologia FROM fato_interacao_sede
),
base AS (
    SELECT
        t.sk_tempo_mes,
        MAKE_DATE(t.ano, t.mes, 1) AS data_mes,
        t.ano,
        t.semestre,
        t.trimestre,
        t.bimestre,
        t.mes,
        t.nome_mes,
        d.sk_tecnologia,
        d.nome_canonico,
        d.categoria,
        d.disponivel_github,
        COALESCE(g.gh_eventos_humanos, 0) AS gh_eventos_humanos,
        COALESCE(g.gh_eventos_bots, 0)    AS gh_eventos_bots,
        COALESCE(g.gh_eventos_total, 0)   AS gh_eventos_total,
        COALESCE(g.gh_push_eventos, 0)    AS gh_push_eventos,
        COALESCE(g.gh_pr_eventos, 0)      AS gh_pr_eventos,
        COALESCE(g.gh_watch_eventos, 0)   AS gh_watch_eventos,
        COALESCE(g.gh_fork_eventos, 0)    AS gh_fork_eventos,
        COALESCE(g.gh_create_eventos, 0)  AS gh_create_eventos,
        COALESCE(g.gh_issues_eventos, 0)  AS gh_issues_eventos,
        COALESCE(g.gh_release_eventos, 0) AS gh_release_eventos,
        COALESCE(g.gh_novos_repos, 0)     AS gh_novos_repos,
        (COALESCE(g.gh_push_eventos, 0) + COALESCE(g.gh_pr_eventos, 0))   AS gh_eventos_producao,
        (COALESCE(g.gh_watch_eventos, 0) + COALESCE(g.gh_fork_eventos, 0)) AS gh_eventos_interesse,
        ROUND((100.0 * COALESCE(g.gh_eventos_bots, 0) / NULLIF(g.gh_eventos_total, 0))::NUMERIC, 2) AS gh_pct_bots,
        ROUND((100.0 * COALESCE(g.gh_pr_eventos, 0) / NULLIF(gtm.total_gh_pr_mes, 0))::NUMERIC, 4)  AS gh_share_pr_pct,
        ROUND((100.0 * COALESCE(g.gh_eventos_humanos, 0) / NULLIF(gtm.total_gh_humanos_mes, 0))::NUMERIC, 4) AS gh_share_eventos_humanos_pct,
        COALESCE(s.qtd_perguntas, 0)      AS sede_qtd_perguntas,
        COALESCE(s.autores_distintos, 0)  AS sede_autores_distintos,
        COALESCE(s.total_respostas, 0)    AS sede_total_respostas,
        COALESCE(s.total_views, 0)        AS sede_total_views,
        s.score_medio                     AS sede_score_medio,
        s.taxa_resolucao                  AS sede_taxa_resolucao,
        s.taxa_sem_resposta               AS sede_taxa_sem_resposta,
        s.mediana_tempo_resposta_min      AS sede_mediana_tempo_resposta_min,
        ROUND((100.0 * COALESCE(s.qtd_perguntas, 0) / NULLIF(stm.total_sede_perguntas_mes, 0))::NUMERIC, 4) AS sede_share_perguntas_pct
    FROM chaves_ativas ca
    JOIN dim_tempo t             ON t.sk_tempo_mes = ca.sk_tempo_mes
    JOIN dim_tecnologia d        ON d.sk_tecnologia = ca.sk_tecnologia
    LEFT JOIN gh_mensal g        ON g.sk_tempo_mes = ca.sk_tempo_mes AND g.sk_tecnologia = ca.sk_tecnologia
    LEFT JOIN gh_totais_mes gtm  ON gtm.sk_tempo_mes = ca.sk_tempo_mes
    LEFT JOIN fato_interacao_sede s ON s.sk_tempo_mes = ca.sk_tempo_mes AND s.sk_tecnologia = ca.sk_tecnologia
    LEFT JOIN sede_totais_mes stm   ON stm.sk_tempo_mes = ca.sk_tempo_mes
)
SELECT
    base.*,
    CASE
        WHEN base.disponivel_github AND base.gh_share_pr_pct > 0
        THEN ROUND((base.sede_share_perguntas_pct / base.gh_share_pr_pct)::NUMERIC, 3)
        ELSE NULL
    END AS indice_atrito_relativo,
    CASE
        WHEN base.disponivel_github AND base.gh_eventos_producao > 0
        THEN ROUND((base.gh_eventos_interesse::DOUBLE PRECISION / base.gh_eventos_producao)::NUMERIC, 3)
        ELSE NULL
    END AS razao_interesse_producao_gh
FROM base;

-- -----------------------------------------------------------------------------
-- 4. VIEW TRI-FONTE ANUAL (GH ARCHIVE + SEDE + SODS — SEM FAN-OUT)
--    Atende: Dashboards 1, 2 (Hype vs. Adoção), 3 (Atrito), 4 (Prêmio Salarial)
--            e 5 (Ciclo de Vida e Tendências YoY)
-- -----------------------------------------------------------------------------

CREATE OR REPLACE VIEW vw_tri_fonte_anual AS
WITH gh_anual AS (
    SELECT
        t.ano,
        f.sk_tecnologia,
        SUM(f.qtd_eventos) FILTER (WHERE f.is_bot = FALSE) AS gh_eventos_humanos,
        SUM(f.qtd_eventos) FILTER (WHERE f.is_bot = TRUE)  AS gh_eventos_bots,
        SUM(f.qtd_eventos) FILTER (WHERE f.is_bot = FALSE AND f.event_type = 'PushEvent')        AS gh_push_eventos,
        SUM(f.qtd_eventos) FILTER (WHERE f.is_bot = FALSE AND f.event_type = 'PullRequestEvent') AS gh_pr_eventos,
        SUM(f.qtd_eventos) FILTER (WHERE f.is_bot = FALSE AND f.event_type = 'WatchEvent')       AS gh_watch_eventos,
        SUM(f.qtd_eventos) FILTER (WHERE f.is_bot = FALSE AND f.event_type = 'ForkEvent')        AS gh_fork_eventos,
        SUM(f.qtd_novos_repos) FILTER (WHERE f.is_bot = FALSE)                                   AS gh_novos_repos,
        SUM(f.atores_distintos) FILTER (WHERE f.is_bot = FALSE AND f.event_type = 'PullRequestEvent') AS gh_pr_atores_soma_mensal
    FROM fato_atividade_github f
    JOIN dim_tempo t ON t.sk_tempo_mes = f.sk_tempo_mes
    GROUP BY t.ano, f.sk_tecnologia
),
gh_totais_ano AS (
    SELECT
        ano,
        SUM(COALESCE(gh_eventos_humanos, 0)) AS total_gh_humanos_ano,
        SUM(COALESCE(gh_pr_eventos, 0))      AS total_gh_pr_ano
    FROM gh_anual
    GROUP BY ano
),
sede_anual AS (
    SELECT
        t.ano,
        f.sk_tecnologia,
        SUM(f.qtd_perguntas)   AS sede_qtd_perguntas,
        SUM(f.total_respostas) AS sede_total_respostas,
        SUM(f.total_views)     AS sede_total_views,
        ROUND((SUM(f.score_medio * f.qtd_perguntas) / NULLIF(SUM(f.qtd_perguntas), 0))::NUMERIC, 2)        AS sede_score_medio_ponderado,
        ROUND((SUM(f.taxa_resolucao * f.qtd_perguntas) / NULLIF(SUM(f.qtd_perguntas), 0))::NUMERIC, 2)     AS sede_taxa_resolucao_ponderada,
        ROUND((SUM(f.taxa_sem_resposta * f.qtd_perguntas) / NULLIF(SUM(f.qtd_perguntas), 0))::NUMERIC, 2)  AS sede_taxa_sem_resposta_ponderada,
        ROUND((PERCENTILE_CONT(0.5) WITHIN GROUP (ORDER BY f.mediana_tempo_resposta_min))::NUMERIC, 2)     AS sede_mediana_tempo_resposta_min
    FROM fato_interacao_sede f
    JOIN dim_tempo t ON t.sk_tempo_mes = f.sk_tempo_mes
    GROUP BY t.ano, f.sk_tecnologia
),
sede_totais_ano AS (
    SELECT
        ano,
        SUM(sede_qtd_perguntas) AS total_sede_perguntas_ano
    FROM sede_anual
    GROUP BY ano
),
sods_anual AS (
    SELECT
        t.ano,
        f.sk_tecnologia,
        MAX(f.total_respondentes_ano) AS sods_total_respondentes_ano,
        COALESCE(SUM(f.qtd_respondentes) FILTER (WHERE f.tipo_relacao = 'WorkedWith'), 0)     AS sods_resp_worked,
        COALESCE(SUM(f.qtd_respondentes) FILTER (WHERE f.tipo_relacao = 'WantToWorkWith'), 0) AS sods_resp_want,
        COALESCE(SUM(f.qtd_respondentes) FILTER (WHERE f.tipo_relacao = 'Admired'), 0)        AS sods_resp_admired,
        ROUND((
            SUM(f.mediana_salario_usd * f.qtd_respondentes)
                FILTER (WHERE f.tipo_relacao = 'WorkedWith' AND f.mediana_salario_usd IS NOT NULL)
            / NULLIF(
                SUM(f.qtd_respondentes)
                    FILTER (WHERE f.tipo_relacao = 'WorkedWith' AND f.mediana_salario_usd IS NOT NULL),
                0
            )
        )::NUMERIC, 2) AS sods_salario_mediano_ponderado_usd,
        ROUND((
            SUM(f.p25_salario_usd * f.qtd_respondentes)
                FILTER (WHERE f.tipo_relacao = 'WorkedWith' AND f.p25_salario_usd IS NOT NULL)
            / NULLIF(
                SUM(f.qtd_respondentes)
                    FILTER (WHERE f.tipo_relacao = 'WorkedWith' AND f.p25_salario_usd IS NOT NULL),
                0
            )
        )::NUMERIC, 2) AS sods_p25_salario_ponderado_usd,
        ROUND((
            SUM(f.p75_salario_usd * f.qtd_respondentes)
                FILTER (WHERE f.tipo_relacao = 'WorkedWith' AND f.p75_salario_usd IS NOT NULL)
            / NULLIF(
                SUM(f.qtd_respondentes)
                    FILTER (WHERE f.tipo_relacao = 'WorkedWith' AND f.p75_salario_usd IS NOT NULL),
                0
            )
        )::NUMERIC, 2) AS sods_p75_salario_ponderado_usd
    FROM fato_mercado_sods f
    JOIN dim_tempo t ON t.sk_tempo_mes = f.sk_tempo_anual
    GROUP BY t.ano, f.sk_tecnologia
),
chaves_anuais AS (
    SELECT ano, sk_tecnologia FROM gh_anual
    UNION
    SELECT ano, sk_tecnologia FROM sede_anual
    UNION
    SELECT ano, sk_tecnologia FROM sods_anual
),
consolidado AS (
    SELECT
        ca.ano,
        (ca.ano * 100 + 1) AS sk_tempo_anual,
        MAKE_DATE(ca.ano, 1, 1) AS data_ano,
        d.sk_tecnologia,
        d.nome_canonico,
        d.categoria,
        d.disponivel_github,
        -- GitHub
        COALESCE(g.gh_eventos_humanos, 0) AS gh_eventos_humanos,
        COALESCE(g.gh_eventos_bots, 0)    AS gh_eventos_bots,
        COALESCE(g.gh_push_eventos, 0)    AS gh_push_eventos,
        COALESCE(g.gh_pr_eventos, 0)      AS gh_pr_eventos,
        COALESCE(g.gh_watch_eventos, 0)   AS gh_watch_eventos,
        COALESCE(g.gh_fork_eventos, 0)    AS gh_fork_eventos,
        COALESCE(g.gh_novos_repos, 0)     AS gh_novos_repos,
        COALESCE(g.gh_pr_atores_soma_mensal, 0) AS gh_pr_atores_soma_mensal,
        (COALESCE(g.gh_push_eventos, 0) + COALESCE(g.gh_pr_eventos, 0))   AS gh_eventos_producao,
        (COALESCE(g.gh_watch_eventos, 0) + COALESCE(g.gh_fork_eventos, 0)) AS gh_eventos_interesse,
        ROUND((100.0 * COALESCE(g.gh_pr_eventos, 0) / NULLIF(gta.total_gh_pr_ano, 0))::NUMERIC, 4) AS gh_share_pr_anual_pct,
        ROUND((100.0 * COALESCE(g.gh_eventos_humanos, 0) / NULLIF(gta.total_gh_humanos_ano, 0))::NUMERIC, 4) AS gh_share_eventos_anual_pct,
        -- SEDE
        COALESCE(q.sede_qtd_perguntas, 0)   AS sede_qtd_perguntas,
        COALESCE(q.sede_total_respostas, 0) AS sede_total_respostas,
        COALESCE(q.sede_total_views, 0)     AS sede_total_views,
        q.sede_score_medio_ponderado,
        q.sede_taxa_resolucao_ponderada,
        q.sede_taxa_sem_resposta_ponderada,
        q.sede_mediana_tempo_resposta_min,
        ROUND((100.0 * COALESCE(q.sede_qtd_perguntas, 0) / NULLIF(qta.total_sede_perguntas_ano, 0))::NUMERIC, 4) AS sede_share_perguntas_anual_pct,
        -- SODS
        s.sods_total_respondentes_ano,
        COALESCE(s.sods_resp_worked, 0)  AS sods_resp_worked,
        COALESCE(s.sods_resp_want, 0)    AS sods_resp_want,
        COALESCE(s.sods_resp_admired, 0) AS sods_resp_admired,
        ROUND((100.0 * COALESCE(s.sods_resp_worked, 0) / NULLIF(s.sods_total_respondentes_ano, 0))::NUMERIC, 2) AS sods_pct_adocao,
        ROUND((100.0 * COALESCE(s.sods_resp_want, 0) / NULLIF(s.sods_total_respondentes_ano, 0))::NUMERIC, 2)   AS sods_pct_desejo,
        ROUND((COALESCE(s.sods_resp_want, 0)::DOUBLE PRECISION / NULLIF(s.sods_resp_worked, 0))::NUMERIC, 3)    AS sods_razao_desejo_uso,
        ROUND((100.0 * COALESCE(s.sods_resp_admired, 0) / NULLIF(s.sods_resp_worked, 0))::NUMERIC, 2)           AS sods_taxa_admiracao_pct,
        s.sods_salario_mediano_ponderado_usd,
        s.sods_p25_salario_ponderado_usd,
        s.sods_p75_salario_ponderado_usd
    FROM chaves_anuais ca
    JOIN dim_tecnologia d           ON d.sk_tecnologia = ca.sk_tecnologia
    LEFT JOIN gh_anual g            ON g.ano = ca.ano AND g.sk_tecnologia = ca.sk_tecnologia
    LEFT JOIN gh_totais_ano gta     ON gta.ano = ca.ano
    LEFT JOIN sede_anual q          ON q.ano = ca.ano AND q.sk_tecnologia = ca.sk_tecnologia
    LEFT JOIN sede_totais_ano qta   ON qta.ano = ca.ano
    LEFT JOIN sods_anual s          ON s.ano = ca.ano AND s.sk_tecnologia = ca.sk_tecnologia
),
com_tendencias AS (
    SELECT
        c.*,
        CASE
            WHEN c.disponivel_github AND c.gh_share_pr_anual_pct > 0
            THEN ROUND((c.sede_share_perguntas_anual_pct / c.gh_share_pr_anual_pct)::NUMERIC, 3)
            ELSE NULL
        END AS indice_atrito_relativo_anual,
        CASE
            WHEN c.disponivel_github AND c.gh_eventos_producao > 0
            THEN ROUND((c.gh_eventos_interesse::DOUBLE PRECISION / c.gh_eventos_producao)::NUMERIC, 3)
            ELSE NULL
        END AS razao_interesse_producao_gh,
        ROUND((
            100.0 * (c.gh_pr_eventos - LAG(c.gh_pr_eventos) OVER (PARTITION BY c.sk_tecnologia ORDER BY c.ano))
            / NULLIF(LAG(c.gh_pr_eventos) OVER (PARTITION BY c.sk_tecnologia ORDER BY c.ano), 0)
        )::NUMERIC, 2) AS gh_pr_yoy_pct,
        ROUND((
            100.0 * (c.gh_novos_repos - LAG(c.gh_novos_repos) OVER (PARTITION BY c.sk_tecnologia ORDER BY c.ano))
            / NULLIF(LAG(c.gh_novos_repos) OVER (PARTITION BY c.sk_tecnologia ORDER BY c.ano), 0)
        )::NUMERIC, 2) AS gh_novos_repos_yoy_pct,
        ROUND((
            100.0 * (c.sede_qtd_perguntas - LAG(c.sede_qtd_perguntas) OVER (PARTITION BY c.sk_tecnologia ORDER BY c.ano))
            / NULLIF(LAG(c.sede_qtd_perguntas) OVER (PARTITION BY c.sk_tecnologia ORDER BY c.ano), 0)
        )::NUMERIC, 2) AS sede_perguntas_yoy_pct,
        ROUND((
            c.sods_pct_adocao - LAG(c.sods_pct_adocao) OVER (PARTITION BY c.sk_tecnologia ORDER BY c.ano)
        )::NUMERIC, 2) AS sods_adocao_yoy_pp
    FROM consolidado c
)
SELECT
    ct.*,
    CASE
        WHEN ct.sods_pct_adocao IS NULL THEN 'Sem Cobertura Survey'
        WHEN ct.sods_pct_adocao >= 15.0 AND COALESCE(ct.sods_razao_desejo_uso, 0) >= 0.65
            THEN 'Consolidada em Expansão'
        WHEN ct.sods_pct_adocao >= 15.0 AND COALESCE(ct.sods_razao_desejo_uso, 0) < 0.65
            THEN 'Legada em Manutenção'
        WHEN ct.sods_pct_adocao < 15.0 AND COALESCE(ct.sods_razao_desejo_uso, 0) >= 0.90
            THEN 'Emergente / Alta Tração'
        WHEN COALESCE(ct.sods_adocao_yoy_pp, 0) < 0 AND COALESCE(ct.sods_razao_desejo_uso, 0) < 0.60
            THEN 'Em Declínio / Nicho Legado'
        ELSE 'Nicho Estável'
    END AS estagio_ciclo_vida
FROM com_tendencias ct;

-- -----------------------------------------------------------------------------
-- 5. VIEW GEOGRÁFICA DO MERCADO (SODS AGREGADO POR PAÍS x ANO x TECNOLOGIA)
--    Atende: Dashboard 4 (Mapa Geográfico e Prêmio Salarial por País)
-- -----------------------------------------------------------------------------

CREATE OR REPLACE VIEW vw_mercado_geografia_sods AS
SELECT
    t.ano,
    f.sk_tempo_anual,
    d.sk_tecnologia,
    d.nome_canonico,
    d.categoria,
    g.sk_geografia,
    g.pais,
    f.tipo_relacao,
    SUM(f.qtd_respondentes) AS qtd_respondentes,
    MAX(f.total_respondentes_ano) AS total_respondentes_ano,
    ROUND((
        SUM(f.mediana_salario_usd * f.qtd_respondentes) FILTER (WHERE f.mediana_salario_usd IS NOT NULL)
        / NULLIF(SUM(f.qtd_respondentes) FILTER (WHERE f.mediana_salario_usd IS NOT NULL), 0)
    )::NUMERIC, 2) AS salario_mediano_ponderado_usd,
    ROUND((
        SUM(f.p25_salario_usd * f.qtd_respondentes) FILTER (WHERE f.p25_salario_usd IS NOT NULL)
        / NULLIF(SUM(f.qtd_respondentes) FILTER (WHERE f.p25_salario_usd IS NOT NULL), 0)
    )::NUMERIC, 2) AS p25_salario_ponderado_usd,
    ROUND((
        SUM(f.p75_salario_usd * f.qtd_respondentes) FILTER (WHERE f.p75_salario_usd IS NOT NULL)
        / NULLIF(SUM(f.qtd_respondentes) FILTER (WHERE f.p75_salario_usd IS NOT NULL), 0)
    )::NUMERIC, 2) AS p75_salario_ponderado_usd
FROM fato_mercado_sods f
JOIN dim_tempo t      ON t.sk_tempo_mes = f.sk_tempo_anual
JOIN dim_tecnologia d ON d.sk_tecnologia = f.sk_tecnologia
JOIN dim_geografia g  ON g.sk_geografia = f.sk_geografia
GROUP BY
    t.ano, f.sk_tempo_anual, d.sk_tecnologia, d.nome_canonico, d.categoria,
    g.sk_geografia, g.pais, f.tipo_relacao;

-- -----------------------------------------------------------------------------
-- 6. VIEW EFEITO PÓS-LLMs (PRÉ-IA 2021–2022 vs. PÓS-IA 2024–2025)
--    Atende: Dashboard 5 (Desintermediação do Stack Overflow vs. Código no GitHub)
-- -----------------------------------------------------------------------------

CREATE OR REPLACE VIEW vw_efeito_pos_llms AS
WITH periodos AS (
    SELECT
        sk_tecnologia,
        nome_canonico,
        categoria,
        disponivel_github,
        AVG(sede_qtd_perguntas) FILTER (WHERE ano IN (2021, 2022)) AS sede_media_anual_pre_llm,
        AVG(sede_qtd_perguntas) FILTER (WHERE ano IN (2024, 2025)) AS sede_media_anual_pos_llm,
        AVG(gh_eventos_humanos) FILTER (WHERE ano IN (2021, 2022)) AS gh_eventos_media_pre_llm,
        AVG(gh_eventos_humanos) FILTER (WHERE ano IN (2024, 2025)) AS gh_eventos_media_pos_llm,
        AVG(gh_pr_eventos)      FILTER (WHERE ano IN (2021, 2022)) AS gh_pr_media_pre_llm,
        AVG(gh_pr_eventos)      FILTER (WHERE ano IN (2024, 2025)) AS gh_pr_media_pos_llm,
        AVG(sods_pct_adocao)    FILTER (WHERE ano IN (2021, 2022)) AS sods_adocao_media_pre_llm,
        AVG(sods_pct_adocao)    FILTER (WHERE ano IN (2024, 2025)) AS sods_adocao_media_pos_llm
    FROM vw_tri_fonte_anual
    WHERE ano IN (2021, 2022, 2024, 2025)
    GROUP BY sk_tecnologia, nome_canonico, categoria, disponivel_github
)
SELECT
    sk_tecnologia,
    nome_canonico,
    categoria,
    disponivel_github,
    ROUND(COALESCE(sede_media_anual_pre_llm, 0)::NUMERIC, 1) AS sede_media_anual_pre_llm,
    ROUND(COALESCE(sede_media_anual_pos_llm, 0)::NUMERIC, 1) AS sede_media_anual_pos_llm,
    ROUND((100.0 * (sede_media_anual_pos_llm - sede_media_anual_pre_llm) / NULLIF(sede_media_anual_pre_llm, 0))::NUMERIC, 2) AS variacao_sede_pct,
    ROUND(COALESCE(gh_eventos_media_pre_llm, 0)::NUMERIC, 1) AS gh_eventos_media_pre_llm,
    ROUND(COALESCE(gh_eventos_media_pos_llm, 0)::NUMERIC, 1) AS gh_eventos_media_pos_llm,
    ROUND((100.0 * (gh_eventos_media_pos_llm - gh_eventos_media_pre_llm) / NULLIF(gh_eventos_media_pre_llm, 0))::NUMERIC, 2) AS variacao_gh_eventos_pct,
    ROUND(COALESCE(gh_pr_media_pre_llm, 0)::NUMERIC, 1)      AS gh_pr_media_pre_llm,
    ROUND(COALESCE(gh_pr_media_pos_llm, 0)::NUMERIC, 1)      AS gh_pr_media_pos_llm,
    ROUND((100.0 * (gh_pr_media_pos_llm - gh_pr_media_pre_llm) / NULLIF(gh_pr_media_pre_llm, 0))::NUMERIC, 2) AS variacao_gh_pr_pct,
    ROUND(sods_adocao_media_pre_llm::NUMERIC, 2)             AS sods_adocao_media_pre_llm,
    ROUND(sods_adocao_media_pos_llm::NUMERIC, 2)             AS sods_adocao_media_pos_llm,
    ROUND((sods_adocao_media_pos_llm - sods_adocao_media_pre_llm)::NUMERIC, 2) AS variacao_sods_adocao_pp,
    ROUND((
        (100.0 * (gh_eventos_media_pos_llm - gh_eventos_media_pre_llm) / NULLIF(gh_eventos_media_pre_llm, 0))
        - (100.0 * (sede_media_anual_pos_llm - sede_media_anual_pre_llm) / NULLIF(sede_media_anual_pre_llm, 0))
    )::NUMERIC, 2) AS divergencia_gh_vs_sede_pp
FROM periodos;
