import time
from etl.pipelines.gh_archive import executar_pipeline_github
from etl.pipelines.sede import executar_pipeline_sede
from etl.pipelines.sods import executar_pipeline_sods
from etl.warehouse.loader import carregar_data_warehouse


def main():
    inicio = time.time()
    print("=== INICIANDO PIPELINE ETL COMPLETO (2011–2025) ===")

    df_gh = executar_pipeline_github()
    df_sede = executar_pipeline_sede()
    df_sods = executar_pipeline_sods()

    carregar_data_warehouse(df_gh, df_sede, df_sods)

    duracao = time.time() - inicio
    print(f"\n=== PIPELINE CONCLUÍDO COM SUCESSO EM {duracao:.1f} SEGUNDOS ===")


if __name__ == "__main__":
    main()