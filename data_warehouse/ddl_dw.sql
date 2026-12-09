-- =============================================================================
-- DDL de Referência do Data Warehouse — Constelação de Fatos (Galaxy Schema)
-- Projeto: Evolução e Valorização das Tecnologias no Desenvolvimento de Software
-- Disciplina: COM11075 – Tópicos Especiais em BD II (UFES)
-- SGBD: PostgreSQL (bancos: dw_tecnologias / dw_tecnologias_SAMPLE)
-- Nota: Este DDL é espelhado automaticamente por etl/warehouse/loader.py
-- =============================================================================

DROP TABLE IF EXISTS fato_atividade_github CASCADE;
DROP TABLE IF EXISTS fato_interacao_sede CASCADE;
DROP TABLE IF EXISTS fato_mercado_sods CASCADE;
DROP TABLE IF EXISTS dim_tempo CASCADE;
DROP TABLE IF EXISTS dim_tecnologia CASCADE;
DROP TABLE IF EXISTS dim_geografia CASCADE;
DROP TABLE IF EXISTS dim_perfil_dev CASCADE;

-- -----------------------------------------------------------------------------
-- 1. DIMENSÕES CONFORMADAS E DE SEGMENTAÇÃO
-- -----------------------------------------------------------------------------

CREATE TABLE dim_tempo (
    sk_tempo_mes INTEGER PRIMARY KEY,      -- Formato YYYYMM (201101..202512)
    ano          INTEGER NOT NULL,
    semestre     INTEGER NOT NULL,
    trimestre    INTEGER NOT NULL,
    bimestre     INTEGER NOT NULL,
    mes          INTEGER NOT NULL,
    nome_mes     VARCHAR(20) NOT NULL
);

CREATE TABLE dim_tecnologia (
    sk_tecnologia     SERIAL PRIMARY KEY,
    nome_canonico     VARCHAR(100) UNIQUE NOT NULL,
    categoria         VARCHAR(50) NOT NULL,
    disponivel_github BOOLEAN NOT NULL     -- TRUE: detectável no GitHub Linguist
);

CREATE TABLE dim_geografia (
    sk_geografia SERIAL PRIMARY KEY,
    pais         VARCHAR(120) UNIQUE NOT NULL
);

CREATE TABLE dim_perfil_dev (
    sk_perfil    SERIAL PRIMARY KEY,
    senioridade  VARCHAR(50) NOT NULL,
    escolaridade VARCHAR(120) NOT NULL,
    dev_type     VARCHAR(150) NOT NULL,
    UNIQUE (senioridade, escolaridade, dev_type)
);

-- -----------------------------------------------------------------------------
-- 2. TABELAS FATO (PRESERVAÇÃO DO GRÃO NATURAL DE CADA FONTE)
-- -----------------------------------------------------------------------------

-- Grão: Mês x Tecnologia x Tipo de Evento x Flag Bot (GH Archive, dia 15 14h UTC)
CREATE TABLE fato_atividade_github (
    sk_tempo_mes     INTEGER NOT NULL REFERENCES dim_tempo(sk_tempo_mes),
    sk_tecnologia    INTEGER NOT NULL REFERENCES dim_tecnologia(sk_tecnologia),
    event_type       VARCHAR(40) NOT NULL,
    is_bot           BOOLEAN NOT NULL,
    qtd_eventos      INTEGER NOT NULL,
    repos_distintos  INTEGER NOT NULL,
    atores_distintos INTEGER NOT NULL,
    qtd_novos_repos  INTEGER NOT NULL,
    PRIMARY KEY (sk_tempo_mes, sk_tecnologia, event_type, is_bot)
);

-- Grão: Mês x Tecnologia (SEDE / Stack Overflow, dia 15 14h UTC)
CREATE TABLE fato_interacao_sede (
    sk_tempo_mes               INTEGER NOT NULL REFERENCES dim_tempo(sk_tempo_mes),
    sk_tecnologia              INTEGER NOT NULL REFERENCES dim_tecnologia(sk_tecnologia),
    qtd_perguntas              INTEGER NOT NULL,
    autores_distintos          INTEGER NOT NULL,
    total_respostas            INTEGER NOT NULL,
    total_views                BIGINT NOT NULL,
    score_medio                DOUBLE PRECISION,
    taxa_resolucao             DOUBLE PRECISION, -- Percentual (0..100)
    taxa_sem_resposta          DOUBLE PRECISION, -- Percentual (0..100)
    mediana_tempo_resposta_min DOUBLE PRECISION,
    PRIMARY KEY (sk_tempo_mes, sk_tecnologia)
);

-- Grão: Ano (Âncora YYYY01) x Tecnologia x País x Perfil x Tipo de Relação (SODS)
CREATE TABLE fato_mercado_sods (
    sk_tempo_anual         INTEGER NOT NULL REFERENCES dim_tempo(sk_tempo_mes),
    sk_tecnologia          INTEGER NOT NULL REFERENCES dim_tecnologia(sk_tecnologia),
    sk_geografia           INTEGER NOT NULL REFERENCES dim_geografia(sk_geografia),
    sk_perfil              INTEGER NOT NULL REFERENCES dim_perfil_dev(sk_perfil),
    tipo_relacao           VARCHAR(30) NOT NULL, -- WorkedWith | WantToWorkWith | Admired
    qtd_respondentes       INTEGER NOT NULL,
    total_respondentes_ano INTEGER NOT NULL,
    mediana_salario_usd    DOUBLE PRECISION,
    p25_salario_usd        DOUBLE PRECISION,
    p75_salario_usd        DOUBLE PRECISION
);
