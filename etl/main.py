import argparse
import os
import time
from pathlib import Path

RAIZ_PROJETO = Path(__file__).resolve().parent.parent


def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Executa o pipeline ETL (GH Archive + SEDE + SODS -> PostgreSQL)."
    )
    parser.add_argument(
        "--source",
        choices=["raw", "sample"],
        default="raw",
        help=(
            "Origem dos dados: 'raw' (base completa local -> dw_tecnologias) ou "
            "'sample' (amostra versionada em dados/sample -> dw_tecnologias_SAMPLE)."
        ),
    )
    parser.add_argument(
        "--sample",
        action="store_true",
        help="Atalho para --source sample (usa o banco dw_tecnologias_SAMPLE).",
    )
    parser.add_argument(
        "--no-load",
        action="store_true",
        help="Executa apenas extração e transformação sem gravar no PostgreSQL.",
    )
    parser.add_argument(
        "--views-only",
        action="store_true",
        help="Aplica apenas os índices e views analíticas de BI (data_warehouse/views_bi.sql) no banco já carregado.",
    )
    return parser.parse_args()


def main():
    args = _parse_args()
    fonte = "sample" if args.sample else args.source

    os.environ["ETL_SOURCE"] = fonte
    if fonte == "sample":
        os.environ["RAW_DATA_DIR"] = str(RAIZ_PROJETO / "dados" / "sample")
    elif not os.getenv("RAW_DATA_DIR"):
        os.environ.pop("RAW_DATA_DIR", None)

    # Imports após definir ETL_SOURCE/RAW_DATA_DIR para que settings.py inicialize caminhos e banco corretos
    from etl.config.settings import DB_NAME, PASTA_RAW
    from etl.pipelines.gh_archive import executar_pipeline_github
    from etl.pipelines.sede import executar_pipeline_sede
    from etl.pipelines.sods import executar_pipeline_sods
    from etl.warehouse.loader import aplicar_camada_bi, carregar_data_warehouse, validar_contagens

    inicio = time.time()
    if args.views_only:
        print(f"=== APLICANDO CAMADA ANALÍTICA BI (PostgreSQL/{DB_NAME}) ===")
        aplicar_camada_bi()
        validar_contagens()
        duracao = time.time() - inicio
        print(f"\n=== CAMADA BI ({DB_NAME}) ATUALIZADA EM {duracao:.1f} SEGUNDOS ===")
        return

    destino = "NO-LOAD" if args.no_load else f"PostgreSQL/{DB_NAME}"
    print(f"=== INICIANDO PIPELINE ETL ({fonte.upper()}: {PASTA_RAW} -> {destino}) ===")

    df_gh = executar_pipeline_github()
    df_sede = executar_pipeline_sede()
    df_sods = executar_pipeline_sods()

    if args.no_load:
        print(
            f"\n[NO-LOAD] Carga no PostgreSQL ignorada | "
            f"GH={len(df_gh)} linhas, SEDE={len(df_sede)} linhas, SODS={len(df_sods)} linhas"
        )
    else:
        carregar_data_warehouse(df_gh, df_sede, df_sods)

    duracao = time.time() - inicio
    print(f"\n=== PIPELINE ({fonte.upper()}) CONCLUÍDO COM SUCESSO EM {duracao:.1f} SEGUNDOS ===")


if __name__ == "__main__":
    main()
