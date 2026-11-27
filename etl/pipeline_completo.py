import glob
import gzip
import json
import os
import re
from pathlib import Path
import pandas as pd
from sqlalchemy import create_engine, text

# ==========================================
# 1. CONFIGURAÇÕES E CONEXÃO POSTGRESQL
# ==========================================
RAIZ = Path(__file__).resolve().parent.parent
PASTA_GITHUB = Path(os.getenv("GH_ARCHIVE_DIR", RAIZ / "data" / "raw" / "github"))
ARQUIVO_SEDE = RAIZ / "data" / "raw" / "sede_raw.csv"
PASTA_SURVEY = RAIZ / "data" / "raw" / "survey"
PASTA_STAGING = RAIZ / "data" / "staging"
PASTA_STAGING.mkdir(parents=True, exist_ok=True)

# Ajuste sua senha do PostgreSQL aqui
DB_URL = os.getenv("DATABASE_URL", "postgresql+psycopg2://postgres:postgres@127.0.0.1:5432/dw_tecnologias")
engine = create_engine(DB_URL)

MAPA_TECNOLOGIAS = {
    "Python": ("Python", "Linguagem de Programação"),
    "python": ("Python", "Linguagem de Programação"),
    "JavaScript": ("JavaScript", "Linguagem de Programação"),
    "javascript": ("JavaScript", "Linguagem de Programação"),
    "Java": ("Java", "Linguagem de Programação"),
    "java": ("Java", "Linguagem de Programação"),
    "C#": ("C#", "Linguagem de Programação"),
    "c#": ("C#", "Linguagem de Programação"),
    "PHP": ("PHP", "Linguagem de Programação"),
    "php": ("PHP", "Linguagem de Programação"),
    "C++": ("C++", "Linguagem de Programação"),
    "c++": ("C++", "Linguagem de Programação"),
    "TypeScript": ("TypeScript", "Linguagem de Programação"),
    "typescript": ("TypeScript", "Linguagem de Programação"),
    "C": ("C", "Linguagem de Programação"),
    "c": ("C", "Linguagem de Programação"),
    "Ruby": ("Ruby", "Linguagem de Programação"),
    "ruby": ("Ruby", "Linguagem de Programação"),
    "Swift": ("Swift", "Linguagem de Programação"),
    "swift": ("Swift", "Linguagem de Programação"),
    "Go": ("Go", "Linguagem de Programação"),
    "go": ("Go", "Linguagem de Programação"),
    "Rust": ("Rust", "Linguagem de Programação"),
    "rust": ("Rust", "Linguagem de Programação"),
    "Kotlin": ("Kotlin", "Linguagem de Programação"),
    "kotlin": ("Kotlin", "Linguagem de Programação"),
    "R": ("R", "Linguagem de Programação"),
    "r": ("R", "Linguagem de Programação"),
    "Scala": ("Scala", "Linguagem de Programação"),
    "scala": ("Scala", "Linguagem de Programação"),
    "Dart": ("Dart", "Linguagem de Programação"),
    "dart": ("Dart", "Linguagem de Programação"),
    "Shell": ("Shell", "Linguagem de Script"),
    "shell": ("Shell", "Linguagem de Script"),
    "Bash/Shell": ("Shell", "Linguagem de Script"),
    "Bash/Shell (all shells)": ("Shell", "Linguagem de Script"),
}


def as_dict(val) -> dict:
    return val if isinstance(val, dict) else {}


# ==========================================
# 2. PIPELINE 1: GH ARCHIVE (MENSAL)
# ==========================================
def processar_github() -> pd.DataFrame:
    arquivos = sorted(
        glob.glob(str(PASTA_GITHUB / "*.json")) + glob.glob(str(PASTA_GITHUB / "*.json.gz"))
    )
    if not arquivos:
        raise FileNotFoundError(f"Nenhum JSON encontrado em {PASTA_GITHUB}. Defina GH_ARCHIVE_DIR.")

    print(f"[1/3 GITHUB] Lendo {len(arquivos)} arquivos em {PASTA_GITHUB}...")
    registros = []
    eventos_alvo = {"PullRequestEvent", "PushEvent", "CreateEvent", "ReleaseEvent", "WatchEvent", "ForkEvent"}

    for idx, caminho in enumerate(arquivos, 1):
        opener = gzip.open if caminho.endswith(".gz") else open
        with opener(caminho, "rt", encoding="utf-8") as f:
            for linha in f:
                ev = as_dict(json.loads(linha))
                tipo = ev.get("type")
                if tipo not in eventos_alvo:
                    continue
                repo = as_dict(ev.get("repo"))
                actor = as_dict(ev.get("actor"))
                payload = as_dict(ev.get("payload"))
                pr = as_dict(payload.get("pull_request"))
                pr_repo = as_dict(as_dict(pr.get("base")).get("repo"))
                forkee = as_dict(payload.get("forkee"))
                meta = pr_repo if pr_repo else forkee

                registros.append({
                    "event_id": ev.get("id"),
                    "event_type": tipo,
                    "raw_created_at": ev.get("created_at"),
                    "repo_id": repo.get("id"),
                    "raw_repo_full_name": repo.get("name"),
                    "actor_login": actor.get("login"),
                    "raw_language": meta.get("language"),
                })
        if idx % 24 == 0 or idx == len(arquivos):
            print(f"  -> {idx}/{len(arquivos)} arquivos lidos ({len(registros)} eventos)")

    df = pd.DataFrame(registros)
    df.head(5).to_csv(PASTA_STAGING / "amostra_antes_github.csv", index=False)

    df = df.drop_duplicates(subset=["event_id"])
    df = df[~df["actor_login"].fillna("").str.endswith("[bot]")]
    dt = pd.to_datetime(df["raw_created_at"], errors="coerce")
    df["ano"] = dt.dt.year
    df["mes"] = dt.dt.month

    # Propagação de linguagem por repo_id
    mapa_repo = df.dropna(subset=["repo_id", "raw_language"]).drop_duplicates("repo_id").set_index("repo_id")["raw_language"]
    df["lang"] = df["raw_language"].fillna(df["repo_id"].map(mapa_repo))
    df = df[df["lang"].isin(MAPA_TECNOLOGIAS)].copy()
    df["nome_tecnologia"] = df["lang"].map(lambda x: MAPA_TECNOLOGIAS[x][0])
    df["categoria"] = df["lang"].map(lambda x: MAPA_TECNOLOGIAS[x][1])

    return df.groupby(["ano", "mes", "nome_tecnologia", "categoria"], as_index=False).agg(
        qtd_repositorios_ativos=("repo_id", "nunique"),
        qtd_eventos_github=("event_id", "count"),
        qtd_pull_requests=("event_type", lambda s: (s == "PullRequestEvent").sum()),
        qtd_releases=("event_type", lambda s: (s == "ReleaseEvent").sum()),
        qtd_stars=("event_type", lambda s: (s == "WatchEvent").sum()),
    )


# ==========================================
# 3. PIPELINE 2: SEDE (MENSAL)
# ==========================================
def processar_sede() -> pd.DataFrame:
    print(f"\n[2/3 SEDE] Lendo e tratando {ARQUIVO_SEDE}...")
    df_raw = pd.read_csv(ARQUIVO_SEDE)
    df_raw.head(5).to_csv(PASTA_STAGING / "amostra_antes_sede.csv", index=False)

    df = df_raw.drop_duplicates(subset=["post_id"]).copy()
    dt_p = pd.to_datetime(df["raw_creation_date"], errors="coerce")
    dt_r = pd.to_datetime(df["accepted_answer_creation_date"], errors="coerce")
    df["ano"] = dt_p.dt.year
    df["mes"] = dt_p.dt.month
    df = df[(df["ano"] >= 2015) & (df["ano"] <= 2025)].copy()

    diff_h = (dt_r - dt_p).dt.total_seconds() / 3600.0
    df["tempo_resposta_horas"] = diff_h.where(diff_h >= 0)

    for col in ["view_count", "answer_count"]:
        df[col] = pd.to_numeric(df[col], errors="coerce").fillna(0)

    # Explosão de tags (<python><sql> ou |python|sql|)
    df["tag_name"] = (
        df["raw_tags_string"].fillna("")
        .str.replace(r"^<|>$", "", regex=True)
        .str.replace("><", "|", regex=False)
        .str.strip("|")
        .str.split("|")
    )
    df = df.explode("tag_name")
    df = df[df["tag_name"].isin(MAPA_TECNOLOGIAS)].copy()
    df["nome_tecnologia"] = df["tag_name"].map(lambda x: MAPA_TECNOLOGIAS[x][0])
    df["categoria"] = df["tag_name"].map(lambda x: MAPA_TECNOLOGIAS[x][1])

    return df.groupby(["ano", "mes", "nome_tecnologia", "categoria"], as_index=False).agg(
        vol_perguntas_sede=("post_id", "nunique"),
        qtd_usuarios_unicos_sede=("owner_user_id", "nunique"),
        vol_respostas_sede=("answer_count", "sum"),
        vol_views_sede=("view_count", "sum"),
        tempo_medio_resposta_horas=("tempo_resposta_horas", "mean"),
    )


# ==========================================
# 4. PIPELINE 3: STACK OVERFLOW SURVEY (ANUAL - SCHEMA DRIFT)
# ==========================================
def processar_survey() -> pd.DataFrame:
    arquivos = sorted(glob.glob(str(PASTA_SURVEY / "*.csv")))
    if not arquivos:
        print(f"\n[3/3 SURVEY] AVISO: Nenhum CSV encontrado em {PASTA_SURVEY}. Pulando Fato Anual.")
        return pd.DataFrame()

    print(f"\n[3/3 SURVEY] Processando {len(arquivos)} arquivos anuais (tratando Schema Drift)...")
    lista_dfs = []

    # Dicionário De/Para para lidar com mudança de colunas entre 2015 e 2025
    mapa_colunas = {
        "Country": "pais",
        "ConvertedCompYearly": "salario_usd",
        "ConvertedComp": "salario_usd",
        "Salary": "salario_usd",
        "LanguageHaveWorkedWith": "tech_usada",
        "LanguageWorkedWith": "tech_usada",
        "HaveWorkedLanguage": "tech_usada",
        "LanguageWantToWorkWith": "tech_desejada",
        "LanguageDesireNextYear": "tech_desejada",
        "WantWorkLanguage": "tech_desejada",
        "DevType": "tipo_dev",
        "EdLevel": "escolaridade",
    }

    for idx, arq in enumerate(arquivos, 1):
        match_ano = re.search(r"(20\d{2})", os.path.basename(arq))
        if not match_ano:
            continue
        ano = int(match_ano.group(1))
        if ano < 2015 or ano > 2025:
            continue

        df_ano = pd.read_csv(arq, low_memory=False)
        if idx == 1:
            df_ano.iloc[:5, :8].to_csv(PASTA_STAGING / "amostra_antes_survey.csv", index=False)

        # Renomeia colunas conhecidas e mantém apenas as primeiras ocorrências padronizadas
        df_renomeado = pd.DataFrame()
        df_renomeado["ano"] = [ano] * len(df_ano)
        for col_orig, col_padrao in mapa_colunas.items():
            if col_orig in df_ano.columns and col_padrao not in df_renomeado.columns:
                df_renomeado[col_padrao] = df_ano[col_orig]

        for col_obrig in ["pais", "salario_usd", "tech_usada", "tech_desejada", "tipo_dev", "escolaridade"]:
            if col_obrig not in df_renomeado.columns:
                df_renomeado[col_obrig] = None

        lista_dfs.append(df_renomeado)
        print(f"  -> Ano {ano}: {len(df_renomeado)} respondentes carregados")

    if not lista_dfs:
        return pd.DataFrame()

    df_all = pd.concat(lista_dfs, ignore_index=True)

    # Limpeza de salários (conversão numérica e remoção de outliers irreais: < $1k ou > $1M/ano)
    sal = pd.to_numeric(df_all["salario_usd"], errors="coerce")
    df_all["salario_usd"] = sal.where((sal >= 1000) & (sal <= 1_000_000))

    # Padronização de Geografia e Perfil
    df_all["pais"] = df_all["pais"].fillna("Não Informado").replace({
        "United States of America": "United States",
        "United Kingdom of Great Britain and Northern Ireland": "United Kingdom",
    })
    df_all["tipo_dev"] = df_all["tipo_dev"].fillna("Não Informado").str.split(";").str[0].str.strip()
    df_all["escolaridade"] = df_all["escolaridade"].fillna("Não Informado").str.split("(").str[0].str.strip()

    # Explosão de tecnologias usadas e desejadas
    df_usada = df_all.dropna(subset=["tech_usada"]).copy()
    df_usada["tech"] = df_usada["tech_usada"].str.split(";")
    df_usada = df_usada.explode("tech")
    df_usada["tech"] = df_usada["tech"].str.strip()
    df_usada = df_usada[df_usada["tech"].isin(MAPA_TECNOLOGIAS)].copy()
    df_usada["nome_tecnologia"] = df_usada["tech"].map(lambda x: MAPA_TECNOLOGIAS[x][0])
    df_usada["categoria"] = df_usada["tech"].map(lambda x: MAPA_TECNOLOGIAS[x][1])

    agg_usada = df_usada.groupby(["ano", "nome_tecnologia", "categoria", "pais", "tipo_dev", "escolaridade"], as_index=False).agg(
        qtd_profissionais_ativos=("ano", "count"),
        media_salarial_usd=("salario_usd", "mean"),
    )

    df_desejo = df_all.dropna(subset=["tech_desejada"]).copy()
    df_desejo["tech"] = df_desejo["tech_desejada"].str.split(";")
    df_desejo = df_dese.explode("tech")
    df_desejo["tech"] = df_desejo["tech"].str.strip()
    df_desejo = df_desejo[df_dese["tech"].isin(MAPA_TECNOLOGIAS)].copy()
    df_desejo["nome_tecnologia"] = df_desejo["tech"].map(lambda x: MAPA_TECNOLOGIAS[x][0])

    agg_desejo = df_desejo.groupby(["ano", "nome_tecnologia", "pais", "tipo_dev", "escolaridade"], as_index=False).agg(
        qtd_profissionais_desejam_aprender=("ano", "count")
    )

    survey_final = pd.merge(
        agg_usada,
        agg_desejo,
        on=["ano", "nome_tecnologia", "pais", "tipo_dev", "escolaridade"],
        how="left",
    )
    survey_final["qtd_profissionais_desejam_aprender"] = survey_final["qtd_profissionais_desejam_aprender"].fillna(0).astype(int)
    survey_final["media_salarial_usd"] = survey_final["media_salarial_usd"].round(2)
    survey_final.head(5).to_csv(PASTA_STAGING / "amostra_depois_survey.csv", index=False)
    return survey_final


# ==========================================
# 5. CARGA NO POSTGRESQL (CONSTELAÇÃO DE FATOS)
# ==========================================
def carregar_dw(gh_mensal: pd.DataFrame, sede_mensal: pd.DataFrame, survey_anual: pd.DataFrame):
    print("\n[LOAD] Criando Constelação de Fatos e carregando no PostgreSQL...")

    # Integra Fato Mensal (GH + SEDE)
    fato_mensal = pd.merge(sede_mensal, gh_mensal, on=["ano", "mes", "nome_tecnologia", "categoria"], how="outer")
    cols_int = [
        "qtd_repositorios_ativos", "qtd_eventos_github", "qtd_pull_requests",
        "qtd_releases", "qtd_stars", "vol_perguntas_sede",
        "qtd_usuarios_unicos_sede", "vol_respostas_sede", "vol_views_sede"
    ]
    for c in cols_int:
        fato_mensal[c] = fato_mensal[c].fillna(0).astype(int)
    fato_mensal["tempo_medio_resposta_horas"] = fato_mensal["tempo_medio_resposta_horas"].round(2)
    fato_mensal.head(5).to_csv(PASTA_STAGING / "amostra_depois_mensal.csv", index=False)

    ddl = """
    DROP TABLE IF EXISTS fato_atividade_mensal CASCADE;
    DROP TABLE IF EXISTS fato_pesquisa_anual CASCADE;
    DROP TABLE IF EXISTS dim_tempo CASCADE;
    DROP TABLE IF EXISTS dim_tecnologia CASCADE;
    DROP TABLE IF EXISTS dim_geografia CASCADE;
    DROP TABLE IF EXISTS dim_perfil CASCADE;

    CREATE TABLE dim_tempo (
        id_tempo INTEGER PRIMARY KEY,
        ano INTEGER NOT NULL,
        semestre INTEGER NOT NULL,
        trimestre INTEGER NOT NULL,
        bimestre INTEGER NOT NULL,
        mes INTEGER NOT NULL,
        nome_mes VARCHAR(20) NOT NULL
    );

    CREATE TABLE dim_tecnologia (
        id_tecnologia SERIAL PRIMARY KEY,
        nome_tecnologia VARCHAR(100) UNIQUE NOT NULL,
        categoria VARCHAR(50) NOT NULL
    );

    CREATE TABLE dim_geografia (
        id_geografia SERIAL PRIMARY KEY,
        pais VARCHAR(120) UNIQUE NOT NULL
    );

    CREATE TABLE dim_perfil (
        id_perfil SERIAL PRIMARY KEY,
        tipo_dev VARCHAR(150) NOT NULL,
        escolaridade VARCHAR(150) NOT NULL,
        UNIQUE (tipo_dev, escolaridade)
    );

    CREATE TABLE fato_atividade_mensal (
        id_tempo INTEGER NOT NULL REFERENCES dim_tempo(id_tempo),
        id_tecnologia INTEGER NOT NULL REFERENCES dim_tecnologia(id_tecnologia),
        qtd_repositorios_ativos INTEGER,
        qtd_eventos_github INTEGER,
        qtd_pull_requests INTEGER,
        qtd_releases INTEGER,
        qtd_stars INTEGER,
        vol_perguntas_sede INTEGER,
        qtd_usuarios_unicos_sede INTEGER,
        vol_respostas_sede INTEGER,
        vol_views_sede BIGINT,
        tempo_medio_resposta_horas DOUBLE PRECISION,
        PRIMARY KEY (id_tempo, id_tecnologia)
    );

    CREATE TABLE fato_pesquisa_anual (
        id_tempo_anual INTEGER NOT NULL REFERENCES dim_tempo(id_tempo),
        id_tecnologia INTEGER NOT NULL REFERENCES dim_tecnologia(id_tecnologia),
        id_geografia INTEGER NOT NULL REFERENCES dim_geografia(id_geografia),
        id_perfil INTEGER NOT NULL REFERENCES dim_perfil(id_perfil),
        qtd_profissionais_ativos INTEGER,
        qtd_profissionais_desejam_aprender INTEGER,
        media_salarial_usd DOUBLE PRECISION
    );
    """
    with engine.begin() as conn:
        conn.execute(text(ddl))

    # 1. Dim_Tempo (garante todos os meses de 2015 a 2025, onde mes=1 serve também como âncora anual)
    grid_tempo = pd.MultiIndex.from_product([range(2015, 2026), range(1, 13)], names=["ano", "mes"]).to_frame().reset_index(drop=True)
    grid_tempo["id_tempo"] = grid_tempo["ano"] * 100 + grid_tempo["mes"]
    grid_tempo["semestre"] = (grid_tempo["mes"] - 1) // 6 + 1
    grid_tempo["trimestre"] = (grid_tempo["mes"] - 1) // 3 + 1
    grid_tempo["bimestre"] = (grid_tempo["mes"] - 1) // 2 + 1
    meses_pt = {
        1: "Janeiro", 2: "Fevereiro", 3: "Março", 4: "Abril",
        5: "Maio", 6: "Junho", 7: "Julho", 8: "Agosto",
        9: "Setembro", 10: "Outubro", 11: "Novembro", 12: "Dezembro"
    }
    grid_tempo["nome_mes"] = grid_tempo["mes"].map(meses_pt)
    grid_tempo.to_sql("dim_tempo", engine, if_exists="append", index=False)

    # 2. Dim_Tecnologia (conformada entre as 3 bases)
    techs = pd.DataFrame(list(set(MAPA_TECNOLOGIAS.values())), columns=["nome_tecnologia", "categoria"]).sort_values("nome_tecnologia")
    techs.to_sql("dim_tecnologia", engine, if_exists="append", index=False)
    df_tech_db = pd.read_sql("SELECT id_tecnologia, nome_tecnologia FROM dim_tecnologia", engine)

    # 3. Carga da Fato_Atividade_Mensal
    fm = fato_mensal.merge(grid_tempo[["id_tempo", "ano", "mes"]], on=["ano", "mes"]).merge(df_tech_db, on="nome_tecnologia")
    cols_fm = [
        "id_tempo", "id_tecnologia", "qtd_repositorios_ativos", "qtd_eventos_github",
        "qtd_pull_requests", "qtd_releases", "qtd_stars", "vol_perguntas_sede",
        "qtd_usuarios_unicos_sede", "vol_respostas_sede", "vol_views_sede",
        "tempo_medio_resposta_horas"
    ]
    fm[cols_fm].to_sql("fato_atividade_mensal", engine, if_exists="append", index=False)

    # 4. Dim_Geografia, Dim_Perfil e Fato_Pesquisa_Anual (se houver CSVs da Survey)
    if not survey_anual.empty:
        dim_geo = survey_anual[["pais"]].drop_duplicates().sort_values("pais")
        dim_geo.to_sql("dim_geografia", engine, if_exists="append", index=False)
        df_geo_db = pd.read_sql("SELECT id_geografia, pais FROM dim_geografia", engine)

        dim_perf = survey_anual[["tipo_dev", "escolaridade"]].drop_duplicates().sort_values(["tipo_dev", "escolaridade"])
        dim_perf.to_sql("dim_perfil", engine, if_exists="append", index=False)
        df_perf_db = pd.read_sql("SELECT id_perfil, tipo_dev, escolaridade FROM dim_perfil", engine)

        fa = survey_anual.copy()
        fa["id_tempo_anual"] = fa["ano"] * 100 + 1  # Âncora anual (AAA01)
        fa = (
            fa.merge(df_tech_db, on="nome_tecnologia")
            .merge(df_geo_db, on="pais")
            .merge(df_perf_db, on=["tipo_dev", "escolaridade"])
        )
        cols_fa = [
            "id_tempo_anual", "id_tecnologia", "id_geografia", "id_perfil",
            "qtd_profissionais_ativos", "qtd_profissionais_desejam_aprender", "media_salarial_usd"
        ]
        fa[cols_fa].to_sql("fato_pesquisa_anual", engine, if_exists="append", index=False)

    # Validação final
    with engine.connect() as conn:
        for tabela in ["dim_tempo", "dim_tecnologia", "dim_geografia", "dim_perfil", "fato_atividade_mensal", "fato_pesquisa_anual"]:
            qtd = conn.execute(text(f"SELECT COUNT(*) FROM {tabela}")).scalar()
            print(f"  -> {tabela}: {qtd} registros")


if __name__ == "__main__":
    gh = processar_github()
    sede = processar_sede()
    survey = processar_survey()
    carregar_dw(gh, sede, survey)
    print("\nPipeline ETL (3 fontes -> Constelação de Fatos) finalizado com sucesso!")