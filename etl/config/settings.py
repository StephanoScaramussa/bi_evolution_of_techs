import csv
import json
import os
from pathlib import Path

# Aumenta limite de campo CSV para evitar erro nos textos livres do SODS (>128 KB)
csv.field_size_limit(10 * 1024 * 1024)

RAIZ_PROJETO = Path(__file__).resolve().parent.parent.parent
PASTA_RAW = Path(os.getenv("RAW_DATA_DIR", RAIZ_PROJETO / "dados" / "raw"))
PASTA_GITHUB = Path(os.getenv("GH_ARCHIVE_DIR", PASTA_RAW / "github"))
PASTA_SODS = Path(os.getenv("SODS_DIR", PASTA_RAW / "SODS_results"))
ARQUIVO_SEDE = Path(os.getenv("SEDE_FILE", PASTA_RAW / "QueryResults-SEDE.csv"))

PASTA_STAGING = RAIZ_PROJETO / "dados" / "staging"
PASTA_STAGING.mkdir(parents=True, exist_ok=True)

DB_URL = os.getenv(
    "DATABASE_URL",
    "postgresql+psycopg2://postgres:postgres@127.0.0.1:5432/dw_tecnologias"
)

ANO_INICIO = 2011
ANO_FIM = 2025


def carregar_governanca_tecnologias():
    caminho_json = Path(__file__).resolve().parent / "tech_synonyms.json"
    with open(caminho_json, "r", encoding="utf-8") as f:
        dados = json.load(f)

    alias_para_canonico = {}
    meta_tecnologias = {}

    for nome_canonico, info in dados["tecnologias"].items():
        meta_tecnologias[nome_canonico] = {
            "categoria": info["categoria"],
            "disponivel_github": info["disponivel_github"],
        }
        alias_para_canonico[nome_canonico.lower()] = nome_canonico
        for alias in info["aliases"]:
            alias_para_canonico[alias.strip().lower()] = nome_canonico

    expansoes = {k.lower(): v for k, v in dados["expansoes_compostas"].items()}
    return alias_para_canonico, meta_tecnologias, expansoes


ALIAS_MAP, TECH_META, EXPANSOES_COMPOSTAS = carregar_governanca_tecnologias()


def resolver_tecnologias(valor_bruto: str) -> list[str]:
    """Normaliza uma string de tecnologia e retorna lista de nomes canônicos (suporta compostos como HTML/CSS)."""
    if not valor_bruto or not isinstance(valor_bruto, str):
        return []
    chave = valor_bruto.strip().lower()
    if chave in EXPANSOES_COMPOSTAS:
        return EXPANSOES_COMPOSTAS[chave]
    if chave in ALIAS_MAP:
        return [ALIAS_MAP[chave]]
    return []