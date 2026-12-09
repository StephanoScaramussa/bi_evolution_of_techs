import pandas as pd
from sqlalchemy import create_engine, text
from sqlalchemy.engine import make_url
from sqlalchemy.exc import OperationalError
from etl.config.settings import DB_URL, DB_NAME, TECH_META, ANO_INICIO, ANO_FIM, RAIZ_PROJETO

engine = create_engine(DB_URL)
ARQUIVO_VIEWS_BI = RAIZ_PROJETO / "data_warehouse" / "views_bi.sql"


def garantir_banco_existe():
    try:
        with engine.connect():
            return
    except (OperationalError, UnicodeDecodeError) as erro_original:
        # No Windows PT-BR, o PostgreSQL pode retornar "não existe" em cp1252,
        # fazendo o psycopg2 lançar UnicodeDecodeError antes de OperationalError.
        url = make_url(DB_URL)
        db_name = url.database
        if not db_name:
            raise
        admin_engine = create_engine(
            url.set(database="postgres"),
            isolation_level="AUTOCOMMIT",
        )
        try:
            with admin_engine.connect() as conn:
                existe = conn.execute(
                    text("SELECT 1 FROM pg_database WHERE datname = :nome"),
                    {"nome": db_name},
                ).scalar()
                if not existe:
                    nome_escapado = db_name.replace('"', '""')
                    conn.execute(text(f'CREATE DATABASE "{nome_escapado}"'))
                    print(f'\n[DW] Banco de dados "{db_name}" criado automaticamente no PostgreSQL.')
                else:
                    raise erro_original
        except (OperationalError, UnicodeDecodeError):
            raise erro_original
        finally:
            admin_engine.dispose()


def criar_constelacao_fatos():
    garantir_banco_existe()
    ddl = """
    DROP TABLE IF EXISTS fato_atividade_github CASCADE;
    DROP TABLE IF EXISTS fato_interacao_sede CASCADE;
    DROP TABLE IF EXISTS fato_mercado_sods CASCADE;
    DROP TABLE IF EXISTS dim_tempo CASCADE;
    DROP TABLE IF EXISTS dim_tecnologia CASCADE;
    DROP TABLE IF EXISTS dim_geografia CASCADE;
    DROP TABLE IF EXISTS dim_perfil_dev CASCADE;

    CREATE TABLE dim_tempo (
        sk_tempo_mes INTEGER PRIMARY KEY,
        ano INTEGER NOT NULL,
        semestre INTEGER NOT NULL,
        trimestre INTEGER NOT NULL,
        bimestre INTEGER NOT NULL,
        mes INTEGER NOT NULL,
        nome_mes VARCHAR(20) NOT NULL
    );

    CREATE TABLE dim_tecnologia (
        sk_tecnologia SERIAL PRIMARY KEY,
        nome_canonico VARCHAR(100) UNIQUE NOT NULL,
        categoria VARCHAR(50) NOT NULL,
        disponivel_github BOOLEAN NOT NULL
    );

    CREATE TABLE dim_geografia (
        sk_geografia SERIAL PRIMARY KEY,
        pais VARCHAR(120) UNIQUE NOT NULL
    );

    CREATE TABLE dim_perfil_dev (
        sk_perfil SERIAL PRIMARY KEY,
        senioridade VARCHAR(50) NOT NULL,
        escolaridade VARCHAR(120) NOT NULL,
        dev_type VARCHAR(150) NOT NULL,
        UNIQUE (senioridade, escolaridade, dev_type)
    );

    CREATE TABLE fato_atividade_github (
        sk_tempo_mes INTEGER NOT NULL REFERENCES dim_tempo(sk_tempo_mes),
        sk_tecnologia INTEGER NOT NULL REFERENCES dim_tecnologia(sk_tecnologia),
        event_type VARCHAR(40) NOT NULL,
        is_bot BOOLEAN NOT NULL,
        qtd_eventos INTEGER NOT NULL,
        repos_distintos INTEGER NOT NULL,
        atores_distintos INTEGER NOT NULL,
        qtd_novos_repos INTEGER NOT NULL,
        PRIMARY KEY (sk_tempo_mes, sk_tecnologia, event_type, is_bot)
    );

    CREATE TABLE fato_interacao_sede (
        sk_tempo_mes INTEGER NOT NULL REFERENCES dim_tempo(sk_tempo_mes),
        sk_tecnologia INTEGER NOT NULL REFERENCES dim_tecnologia(sk_tecnologia),
        qtd_perguntas INTEGER NOT NULL,
        autores_distintos INTEGER NOT NULL,
        total_respostas INTEGER NOT NULL,
        total_views BIGINT NOT NULL,
        score_medio DOUBLE PRECISION,
        taxa_resolucao DOUBLE PRECISION,
        taxa_sem_resposta DOUBLE PRECISION,
        mediana_tempo_resposta_min DOUBLE PRECISION,
        PRIMARY KEY (sk_tempo_mes, sk_tecnologia)
    );

    CREATE TABLE fato_mercado_sods (
        sk_tempo_anual INTEGER NOT NULL REFERENCES dim_tempo(sk_tempo_mes),
        sk_tecnologia INTEGER NOT NULL REFERENCES dim_tecnologia(sk_tecnologia),
        sk_geografia INTEGER NOT NULL REFERENCES dim_geografia(sk_geografia),
        sk_perfil INTEGER NOT NULL REFERENCES dim_perfil_dev(sk_perfil),
        tipo_relacao VARCHAR(30) NOT NULL,
        qtd_respondentes INTEGER NOT NULL,
        total_respondentes_ano INTEGER NOT NULL,
        mediana_salario_usd DOUBLE PRECISION,
        p25_salario_usd DOUBLE PRECISION,
        p75_salario_usd DOUBLE PRECISION
    );
    """
    with engine.begin() as conn:
        conn.execute(text(ddl))
    print(f"\n[DW] Esquema em Constelação de Fatos criado no PostgreSQL (banco: {DB_NAME}).")


def aplicar_camada_bi():
    """Aplica índices nas tabelas fato e cria/atualiza as views analíticas para Power BI."""
    if not ARQUIVO_VIEWS_BI.exists():
        print(f"\n[DW] AVISO: Script de views BI não encontrado em {ARQUIVO_VIEWS_BI}.")
        return
    sql_bi = ARQUIVO_VIEWS_BI.read_text(encoding="utf-8")
    with engine.begin() as conn:
        conn.execute(text(sql_bi))
    print(f"\n[DW] Índices analíticos e views de BI aplicados com sucesso ({ARQUIVO_VIEWS_BI.name}).")


def validar_contagens():
    """Exibe contagem de registros das tabelas do DW e das views analíticas de BI."""
    print(f"\n[VALIDAÇÃO PÓS-CARGA NO POSTGRESQL — {DB_NAME}]")
    tabelas = [
        "dim_tempo", "dim_tecnologia", "dim_geografia", "dim_perfil_dev",
        "fato_atividade_github", "fato_interacao_sede", "fato_mercado_sods"
    ]
    views_bi = [
        "vw_dim_ano",
        "vw_mensal_gh_sede",
        "vw_tri_fonte_anual",
        "vw_mercado_geografia_sods",
        "vw_efeito_pos_llms",
    ]
    with engine.connect() as conn:
        for t in tabelas:
            cnt = conn.execute(text(f"SELECT COUNT(*) FROM {t}")).scalar()
            print(f"  -> {t:<25}: {cnt:>10,} registros")
        if ARQUIVO_VIEWS_BI.exists():
            print(f"\n[VALIDAÇÃO VIEWS ANALÍTICAS BI — {DB_NAME}]")
            for v in views_bi:
                cnt = conn.execute(text(f"SELECT COUNT(*) FROM {v}")).scalar()
                print(f"  -> {v:<25}: {cnt:>10,} registros")


def carregar_data_warehouse(df_gh: pd.DataFrame, df_sede: pd.DataFrame, df_sods: pd.DataFrame):
    criar_constelacao_fatos()

    # 1. Dim_Tempo (180 meses: 2011-01 a 2025-12)
    grid = pd.MultiIndex.from_product(
        [range(ANO_INICIO, ANO_FIM + 1), range(1, 13)], names=["ano", "mes"]
    ).to_frame().reset_index(drop=True)
    grid["sk_tempo_mes"] = grid["ano"] * 100 + grid["mes"]
    grid["semestre"] = (grid["mes"] - 1) // 6 + 1
    grid["trimestre"] = (grid["mes"] - 1) // 3 + 1
    grid["bimestre"] = (grid["mes"] - 1) // 2 + 1
    meses_pt = {
        1: "Janeiro", 2: "Fevereiro", 3: "Março", 4: "Abril",
        5: "Maio", 6: "Junho", 7: "Julho", 8: "Agosto",
        9: "Setembro", 10: "Outubro", 11: "Novembro", 12: "Dezembro"
    }
    grid["nome_mes"] = grid["mes"].map(meses_pt)
    grid.to_sql("dim_tempo", engine, if_exists="append", index=False)

    # 2. Dim_Tecnologia
    linhas_tech = [
        {"nome_canonico": nome, "categoria": meta["categoria"], "disponivel_github": meta["disponivel_github"]}
        for nome, meta in sorted(TECH_META.items())
    ]
    pd.DataFrame(linhas_tech).to_sql("dim_tecnologia", engine, if_exists="append", index=False)
    df_tech_db = pd.read_sql("SELECT sk_tecnologia, nome_canonico FROM dim_tecnologia", engine)

    # 3. Carga Fato_Atividade_GitHub
    if not df_gh.empty:
        f_gh = df_gh.copy()
        f_gh["sk_tempo_mes"] = f_gh["ano"] * 100 + f_gh["mes"]
        f_gh = f_gh.merge(df_tech_db, left_on="nome_tecnologia", right_on="nome_canonico")
        cols_gh = [
            "sk_tempo_mes", "sk_tecnologia", "event_type", "is_bot",
            "qtd_eventos", "repos_distintos", "atores_distintos", "qtd_novos_repos"
        ]
        f_gh[cols_gh].to_sql("fato_atividade_github", engine, if_exists="append", index=False)

    # 4. Carga Fato_Interacao_SEDE
    if not df_sede.empty:
        f_sede = df_sede.copy()
        f_sede["sk_tempo_mes"] = f_sede["ano"] * 100 + f_sede["mes"]
        f_sede = f_sede.merge(df_tech_db, left_on="nome_tecnologia", right_on="nome_canonico")
        cols_sede = [
            "sk_tempo_mes", "sk_tecnologia", "qtd_perguntas", "autores_distintos",
            "total_respostas", "total_views", "score_medio", "taxa_resolucao",
            "taxa_sem_resposta", "mediana_tempo_resposta_min"
        ]
        f_sede[cols_sede].to_sql("fato_interacao_sede", engine, if_exists="append", index=False)

    # 5. Carga Dim_Geografia, Dim_Perfil_Dev e Fato_Mercado_SODS
    if not df_sods.empty:
        dim_geo = df_sods[["pais"]].drop_duplicates().sort_values("pais")
        dim_geo.to_sql("dim_geografia", engine, if_exists="append", index=False)
        df_geo_db = pd.read_sql("SELECT sk_geografia, pais FROM dim_geografia", engine)

        dim_perf = (
            df_sods[["senioridade", "escolaridade", "dev_type"]]
            .drop_duplicates()
            .sort_values(["senioridade", "escolaridade", "dev_type"])
        )
        dim_perf.to_sql("dim_perfil_dev", engine, if_exists="append", index=False)
        df_perf_db = pd.read_sql("SELECT sk_perfil, senioridade, escolaridade, dev_type FROM dim_perfil_dev", engine)

        f_sods = df_sods.copy()
        f_sods["sk_tempo_anual"] = f_sods["ano"] * 100 + 1  # Âncora anual (YYYY01)
        f_sods = (
            f_sods.merge(df_tech_db, left_on="nome_tecnologia", right_on="nome_canonico")
            .merge(df_geo_db, on="pais")
            .merge(df_perf_db, on=["senioridade", "escolaridade", "dev_type"])
        )
        cols_sods = [
            "sk_tempo_anual", "sk_tecnologia", "sk_geografia", "sk_perfil",
            "tipo_relacao", "qtd_respondentes", "total_respondentes_ano",
            "mediana_salario_usd", "p25_salario_usd", "p75_salario_usd"
        ]
        f_sods[cols_sods].to_sql("fato_mercado_sods", engine, if_exists="append", index=False, chunksize=10000)

    # 6. Índices de performance e Views analíticas para Power BI
    aplicar_camada_bi()
    validar_contagens()