import numpy as np
import pandas as pd
from etl.config.settings import (
    ARQUIVO_SEDE,
    PASTA_STAGING,
    ANO_INICIO,
    ANO_FIM,
    resolver_tecnologias,
)


def executar_pipeline_sede() -> pd.DataFrame:
    print(f"\n[SEDE] Lendo e tratando {ARQUIVO_SEDE}...")
    df_raw = pd.read_csv(ARQUIVO_SEDE, encoding="utf-8-sig")
    df_raw.head(5).to_csv(PASTA_STAGING / "amostra_antes_sede.csv", index=False)

    # Descarta colunas 100% nulas ou constantes apontadas no profiling
    cols_descartar = ["favorite_count", "owner_display_name", "post_type_id"]
    df = df_raw.drop(columns=[c for c in cols_descartar if c in df_raw.columns]).copy()
    df = df.drop_duplicates(subset=["post_id"])

    # Derivação temporal e filtro 2011-2025
    dt_criacao = pd.to_datetime(df["raw_creation_date"], errors="coerce")
    dt_resposta = pd.to_datetime(df["accepted_answer_creation_date"], errors="coerce")
    df["ano"] = dt_criacao.dt.year
    df["mes"] = dt_criacao.dt.month
    df = df[(df["ano"] >= ANO_INICIO) & (df["ano"] <= ANO_FIM)].copy()

    # Flags e métricas derivadas
    df["is_closed"] = df["raw_closed_date"].notna()
    df["has_accepted_answer"] = df["accepted_answer_id"].notna()
    df["sem_resposta"] = pd.to_numeric(df["answer_count"], errors="coerce").fillna(0) == 0

    diff_min = (dt_resposta - dt_criacao).dt.total_seconds() / 60.0
    df["tempo_resposta_aceita_min"] = diff_min.where(diff_min >= 0)

    for col in ["score", "view_count", "answer_count", "comment_count"]:
        df[col] = pd.to_numeric(df[col], errors="coerce").fillna(0)

    # Extração via regex <([^>]+)> e mapeamento canônico
    df["tags_lista"] = df["raw_tags_string"].fillna("").str.findall(r"<([^>]+)>")
    df = df.explode("tags_lista")
    df["tecnologias_canonicas"] = df["tags_lista"].map(resolver_tecnologias)
    df = df.explode("tecnologias_canonicas").dropna(subset=["tecnologias_canonicas"])
    df = df.rename(columns={"tecnologias_canonicas": "nome_tecnologia"})

    # Deduplicação crítica: evita dupla contagem de <python><python-3.x> no mesmo post
    antes_dedup = len(df)
    df = df.drop_duplicates(subset=["post_id", "nome_tecnologia"]).copy()
    print(f"  -> Deduplicação pós-mapeamento de tags: {antes_dedup} -> {len(df)} pares (post, tecnologia)")

    # Agregação mensal
    df_sede = (
        df.groupby(["ano", "mes", "nome_tecnologia"], as_index=False)
        .agg(
            qtd_perguntas=("post_id", "nunique"),
            autores_distintos=("owner_user_id", "nunique"),
            total_respostas=("answer_count", "sum"),
            total_views=("view_count", "sum"),
            score_medio=("score", "mean"),
            taxa_resolucao=("has_accepted_answer", "mean"),
            taxa_sem_resposta=("sem_resposta", "mean"),
            mediana_tempo_resposta_min=("tempo_resposta_aceita_min", "median"),
        )
    )

    df_sede["score_medio"] = df_sede["score_medio"].round(2)
    df_sede["taxa_resolucao"] = (df_sede["taxa_resolucao"] * 100).round(2)
    df_sede["taxa_sem_resposta"] = (df_sede["taxa_sem_resposta"] * 100).round(2)
    df_sede["mediana_tempo_resposta_min"] = df_sede["mediana_tempo_resposta_min"].round(2)

    df_sede.head(10).to_csv(PASTA_STAGING / "amostra_depois_sede.csv", index=False)
    return df_sede