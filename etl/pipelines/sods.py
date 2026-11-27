import glob
import os
import re
import numpy as np
import pandas as pd
from etl.config.settings import (
    PASTA_SODS,
    PASTA_STAGING,
    ANO_INICIO,
    ANO_FIM,
    resolver_tecnologias,
)

MAPA_BUG_EXCEL_EXP = {
    "41310": "2-5 years",
    "41435": "6-10 years",
    "40944": "2-5 years",
    "41070": "6-10 years",
    "2/5/2013": "2-5 years",
    "6/10/2013": "6-10 years",
    "2/5/2014": "2-5 years",
    "6/10/2014": "6-10 years",
}

MAPA_FAIXA_SALARIAL = {
    "<$20,000": 15000.0,
    "$20,000 - $40,000": 30000.0,
    "$40,000 - $60,000": 50000.0,
    "$60,000 - $80,000": 70000.0,
    "$80,000 - $100,000": 90000.0,
    "$100,000 - $120,000": 110000.0,
    "$120,000 - $140,000": 130000.0,
    ">$140,000": 160000.0,
}


def _normalizar_pais(serie: pd.Series) -> pd.Series:
    return (
        serie.fillna("Não Informado")
        .astype(str)
        .str.strip()
        .replace({
            "United States of America": "United States",
            "United Kingdom of Great Britain and Northern Ireland": "United Kingdom",
            "Russian Federation": "Russia",
            "Iran, Islamic Republic of...": "Iran",
            "Venezuela, Bolivarian Republic of...": "Venezuela",
            "nan": "Não Informado",
            "": "Não Informado",
        })
    )


def _normalizar_experiencia(serie: pd.Series) -> pd.Series:
    s = serie.fillna("Não Informado").astype(str).str.strip()
    s = s.replace(MAPA_BUG_EXCEL_EXP)
    s = s.replace({"Less than 1 year": "0", "More than 50 years": "51"})

    def classificar(val: str) -> str:
        if val in ("Não Informado", "nan", ""):
            return "Não Informado"
        if "year" in val.lower() or "-" in val:
            return val
        try:
            num = float(val)
            if num < 2:
                return "0-1 years"
            if num <= 5:
                return "2-5 years"
            if num <= 10:
                return "6-10 years"
            return "11+ years"
        except ValueError:
            return val

    return s.map(classificar)


def _parse_geracao_wide(caminho: str, ano: int) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Trata 2011-2015 (cabeçalho duplo de 2 linhas e colunas esparsas one-hot)."""
    df_raw = pd.read_csv(caminho, header=[0, 1], encoding="utf-8-sig", low_memory=False)
    n = len(df_raw)
    base = pd.DataFrame({"ano": ano, "respondent_id": range(1, n + 1)})

    pais_col, sal_col, exp_col, dev_col = None, None, None, None
    cols_worked = []
    cols_want = []

    for col_tuple in df_raw.columns:
        h0 = str(col_tuple[0]).strip()
        h1 = str(col_tuple[1]).strip()
        h0_low = h0.lower()
        h1_low = h1.lower()

        if "country" in h0_low or h1_low == "country":
            pais_col = col_tuple
        elif "compensation: midpoint" in h0_low or "compensation: midpoint" in h1_low:
            sal_col = col_tuple
        elif not sal_col and ("annual compensation in usd" in h0_low or h0_low == "compensation"):
            sal_col = col_tuple
        elif "experience" in h0_low and ("years" in h0_low or "it/programming" in h0_low):
            exp_col = col_tuple
        elif "describes your occupation" in h0_low or h0_low == "occupation":
            dev_col = col_tuple

        # Tecnologias usadas vs desejadas
        if ano in (2011, 2012) and "proficient in" in h0_low:
            cols_worked.append(col_tuple)
        elif ano in (2013, 2014):
            if "proficient in" in h0_low:
                cols_worked.append(col_tuple)
            elif "excited about" in h0_low:
                cols_want.append(col_tuple)
        elif ano == 2015:
            if h0_low.startswith("current lang & tech"):
                cols_worked.append(col_tuple)
            elif h0_low.startswith("future lang & tech"):
                cols_want.append(col_tuple)

    base["pais"] = _normalizar_pais(df_raw[pais_col]) if pais_col else "Não Informado"
    base["senioridade"] = _normalizar_experiencia(df_raw[exp_col]) if exp_col else "Não Informado"
    base["escolaridade"] = "Não Informado"
    base["dev_type"] = (
        df_raw[dev_col].fillna("Não Informado").astype(str).str.split(";").str[0].str.strip()
        if dev_col else "Não Informado"
    )

    if sal_col:
        s_raw = df_raw[sal_col].astype(str).str.strip()
        s_num = pd.to_numeric(s_raw, errors="coerce")
        s_mapped = s_raw.map(MAPA_FAIXA_SALARIAL)
        sal = s_num.fillna(s_mapped)
        base["salario_anual_usd"] = sal.where((sal >= 1000) & (sal <= 1_000_000))
    else:
        base["salario_anual_usd"] = np.nan

    # Unpivot das colunas de tecnologia
    registros_tech = []
    for tipo_rel, lista_cols in [("WorkedWith", cols_worked), ("WantToWorkWith", cols_want)]:
        for c in lista_cols:
            nome_celula = str(c[1]).strip()
            if nome_celula.lower().startswith("unnamed") or nome_celula.lower() == "response":
                # Pega valor não nulo da própria coluna
                vals = df_raw[c].dropna()
                if vals.empty:
                    continue
                nome_celula = str(vals.iloc[0]).strip()
            canonicas = resolver_tecnologias(nome_celula)
            if not canonicas:
                continue
            marcados = df_raw[c].notna() & (df_raw[c].astype(str).str.strip() != "")
            ids_marcados = base.loc[marcados, "respondent_id"]
            for tech_c in canonicas:
                for rid in ids_marcados:
                    registros_tech.append((rid, tech_c, tipo_rel))

    df_tech = pd.DataFrame(registros_tech, columns=["respondent_id", "nome_tecnologia", "tipo_relacao"]).drop_duplicates()
    return base, df_tech


def _parse_geracao_longa(caminho: str, ano: int) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Trata 2016-2025 (1 linha de cabeçalho e colunas delimitadas por ';')."""
    df_raw = pd.read_csv(caminho, encoding="utf-8-sig", low_memory=False)
    n = len(df_raw)
    base = pd.DataFrame({"ano": ano, "respondent_id": range(1, n + 1)})

    # País
    col_pais = next((c for c in ["Country", "country"] if c in df_raw.columns), None)
    base["pais"] = _normalizar_pais(df_raw[col_pais]) if col_pais else "Não Informado"

    # Salário USD (ordem de prioridade por geração)
    col_sal = next(
        (c for c in ["ConvertedCompYearly", "ConvertedComp", "ConvertedSalary", "salary_midpoint", "Salary"] if c in df_raw.columns),
        None,
    )
    if col_sal:
        sal = pd.to_numeric(df_raw[col_sal], errors="coerce")
        base["salario_anual_usd"] = sal.where((sal >= 1000) & (sal <= 1_000_000))
    else:
        base["salario_anual_usd"] = np.nan

    # Experiência / Senioridade
    col_exp = next(
        (c for c in ["YearsCodePro", "YearsCodingProf", "YearsCodedJob", "WorkExp", "experience_midpoint", "YearsCode"] if c in df_raw.columns),
        None,
    )
    base["senioridade"] = _normalizar_experiencia(df_raw[col_exp]) if col_exp else "Não Informado"

    # Escolaridade
    col_ed = next((c for c in ["EdLevel", "FormalEducation", "education"] if c in df_raw.columns), None)
    base["escolaridade"] = (
        df_raw[col_ed].fillna("Não Informado").astype(str).str.split("(").str[0].str.strip()
        if col_ed else "Não Informado"
    )

    # Papel profissional
    col_dev = next((c for c in ["DevType", "DeveloperType", "occupation"] if c in df_raw.columns), None)
    base["dev_type"] = (
        df_raw[col_dev].fillna("Não Informado").astype(str).str.split(";").str[0].str.strip()
        if col_dev else "Não Informado"
    )

    # Mapeamento de colunas de tecnologia por relação
    cols_worked = [
        c for c in df_raw.columns
        if any(p in c for p in ["HaveWorkedWith", "WorkedWith", "HaveWorked"]) or c == "tech_do"
    ]
    cols_want = [
        c for c in df_raw.columns
        if any(p in c for p in ["WantToWorkWith", "DesireNextYear", "WantWork"]) or c == "tech_want"
    ]
    cols_admired = [c for c in df_raw.columns if c.endswith("Admired")]

    partes_tech = []
    for tipo_rel, cols in [("WorkedWith", cols_worked), ("WantToWorkWith", cols_want), ("Admired", cols_admired)]:
        for col in cols:
            s = df_raw[col].dropna().astype(str)
            if s.empty:
                continue
            df_tmp = pd.DataFrame({"respondent_id": s.index + 1, "raw": s.str.split(";")})
            df_tmp = df_tmp.explode("raw")
            df_tmp["canon"] = df_tmp["raw"].map(resolver_tecnologias)
            df_tmp = df_tmp.explode("canon").dropna(subset=["canon"])
            if not df_tmp.empty:
                df_tmp["tipo_relacao"] = tipo_rel
                partes_tech.append(df_tmp[["respondent_id", "canon", "tipo_relacao"]].rename(columns={"canon": "nome_tecnologia"}))

    if partes_tech:
        df_tech = pd.concat(partes_tech, ignore_index=True).drop_duplicates()
    else:
        df_tech = pd.DataFrame(columns=["respondent_id", "nome_tecnologia", "tipo_relacao"])

    return base, df_tech


def executar_pipeline_sods() -> pd.DataFrame:
    arquivos = sorted(glob.glob(str(PASTA_SODS / "*.csv")))
    if not arquivos:
        print(f"\n[SODS] AVISO: Nenhum CSV encontrado em {PASTA_SODS}.")
        return pd.DataFrame()

    print(f"\n[SODS] Processando {len(arquivos)} edições anuais (2011–2025)...")
    resultados_anuais = []

    for idx, caminho in enumerate(arquivos, 1):
        match = re.search(r"(20\d{2})", os.path.basename(caminho))
        if not match:
            continue
        ano = int(match.group(1))
        if ano < ANO_INICIO or ano > ANO_FIM:
            continue

        if idx == 1:
            pd.read_csv(caminho, nrows=5, encoding="utf-8-sig").iloc[:, :10].to_csv(
                PASTA_STAGING / "amostra_antes_sods.csv", index=False
            )

        if ano <= 2015:
            base, df_tech = _parse_geracao_wide(caminho, ano)
        else:
            base, df_tech = _parse_geracao_longa(caminho, ano)

        total_respondentes_ano = len(base)
        df_merged = df_tech.merge(base, on="respondent_id", how="inner")

        agg = (
            df_merged.groupby(
                ["ano", "nome_tecnologia", "pais", "senioridade", "escolaridade", "dev_type", "tipo_relacao"],
                as_index=False,
            )
            .agg(
                qtd_respondentes=("respondent_id", "nunique"),
                mediana_salario_usd=("salario_anual_usd", "median"),
                p25_salario_usd=("salario_anual_usd", lambda s: s.quantile(0.25)),
                p75_salario_usd=("salario_anual_usd", lambda s: s.quantile(0.75)),
            )
        )
        agg["total_respondentes_ano"] = total_respondentes_ano
        resultados_anuais.append(agg)
        print(f"  -> Ano {ano}: {total_respondentes_ano} respondentes | {len(agg)} células agregadas")

    if not resultados_anuais:
        return pd.DataFrame()

    df_sods_final = pd.concat(resultados_anuais, ignore_index=True)
    for col_sal in ["mediana_salario_usd", "p25_salario_usd", "p75_salario_usd"]:
        df_sods_final[col_sal] = df_sods_final[col_sal].round(2)

    df_sods_final.head(10).to_csv(PASTA_STAGING / "amostra_depois_sods.csv", index=False)
    return df_sods_final