import glob
import gzip
import hashlib
import json
import os
from pathlib import Path
import pandas as pd
from etl.config.settings import PASTA_GITHUB, PASTA_STAGING, resolver_tecnologias

EVENTOS_ALVO = {
    "PushEvent",
    "WatchEvent",
    "ForkEvent",
    "PullRequestEvent",
    "CreateEvent",
    "IssuesEvent",
    "ReleaseEvent",
}


def as_dict(val) -> dict:
    return val if isinstance(val, dict) else {}


def listar_arquivos_github() -> list[str]:
    """Evita ler duplicado quando .json e .json.gz coexistem na mesma pasta."""
    jsons = sorted(glob.glob(str(PASTA_GITHUB / "*.json")))
    if jsons:
        return jsons
    return sorted(glob.glob(str(PASTA_GITHUB / "*.json.gz")))


def _extrair_campos_evento(ev: dict) -> dict | None:
    """Normaliza as 4 eras estruturais do GH Archive (2011-02 a 2025-12)."""
    tipo = ev.get("type")
    if tipo not in EVENTOS_ALVO:
        return None

    created_at = ev.get("created_at")
    if not created_at or len(created_at) < 7:
        return None

    ano_mes = created_at[:7]  # YYYY-MM
    payload = as_dict(ev.get("payload"))

    # Era 2 (2012-03 a 2014-12): usa 'repository' rico e 'actor' como string
    if "repository" in ev and isinstance(ev.get("repository"), dict):
        repo_obj = ev["repository"]
        repo_id = repo_obj.get("id")
        owner = repo_obj.get("owner") or ""
        name = repo_obj.get("name") or ""
        repo_full_name = f"{owner}/{name}" if owner and name else name
        actor_raw = ev.get("actor")
        actor_login = actor_raw if isinstance(actor_raw, str) else as_dict(actor_raw).get("login")
        lang_direta = repo_obj.get("language")
        lang_source = "direct_repo" if lang_direta else None
    else:
        # Eras 1, 3 e 4 (2011-02..2012-02 e 2015-01..2025-12)
        repo_obj = as_dict(ev.get("repo"))
        repo_id = repo_obj.get("id")
        repo_full_name = repo_obj.get("name") or ""
        actor_login = as_dict(ev.get("actor")).get("login")

        pr = as_dict(payload.get("pull_request"))
        pr_base_lang = as_dict(as_dict(pr.get("base")).get("repo")).get("language")
        pr_head_lang = as_dict(as_dict(pr.get("head")).get("repo")).get("language")
        forkee_lang = as_dict(payload.get("forkee")).get("language")

        if pr_base_lang or pr_head_lang:
            lang_direta = pr_base_lang or pr_head_lang
            lang_source = "pr_payload"
        elif forkee_lang:
            lang_direta = forkee_lang
            lang_source = "forkee_payload"
        else:
            lang_direta = None
            lang_source = None

    # ID do evento (Era 2 não tem 'id', gera hash determinístico)
    event_id = ev.get("id")
    if not event_id:
        base_hash = f"{ano_mes}|{created_at}|{tipo}|{repo_full_name}|{actor_login}"
        event_id = hashlib.md5(base_hash.encode("utf-8")).hexdigest()

    actor_str = str(actor_login or "")
    is_bot = actor_str.endswith("[bot]") or actor_str.endswith("-bot")

    # Filtro de CreateEvent: contar criação de repositório ou geral
    ref_type = payload.get("ref_type") if tipo == "CreateEvent" else None

    return {
        "event_id": str(event_id),
        "ano_mes": ano_mes,
        "event_type": tipo,
        "ref_type": ref_type,
        "repo_id": repo_id,
        "repo_name_lower": repo_full_name.strip().lower(),
        "actor_login": actor_str,
        "is_bot": is_bot,
        "lang_direta": lang_direta,
        "lang_source": lang_source,
    }


def construir_registry_linguagens(arquivos: list[str]) -> tuple[dict, dict]:
    """Passe 1: Varre os arquivos para mapear repo_id e repo_name -> language canônica (com cache)."""
    cache_path = PASTA_STAGING / "repo_language_registry.json"
    if cache_path.exists():
        print("[GH ARCHIVE - PASSE 1] Carregando Repo_Language_Registry do cache em staging...")
        with open(cache_path, "r", encoding="utf-8") as f:
            cache = json.load(f)
        by_id = {int(k): v for k, v in cache["by_id"].items()}
        return by_id, cache["by_name"]

    print("[GH ARCHIVE - PASSE 1] Construindo Repo_Language_Registry...")
    by_id = {}
    by_name = {}

    for idx, caminho in enumerate(arquivos, 1):
        opener = gzip.open if caminho.endswith(".gz") else open
        try:
            with opener(caminho, "rt", encoding="utf-8") as f:
                for linha in f:
                    ev = as_dict(json.loads(linha))
                    dados = _extrair_campos_evento(ev)
                    if not dados or not dados["lang_direta"]:
                        continue

                    canonicas = resolver_tecnologias(dados["lang_direta"])
                    if not canonicas:
                        continue
                    lang_canon = canonicas[0]

                    if dados["repo_id"] is not None:
                        by_id[dados["repo_id"]] = lang_canon
                    if dados["repo_name_lower"]:
                        by_name[dados["repo_name_lower"]] = lang_canon
        except OSError as e:
            print(f"  [AVISO I/O] Falha ao ler {os.path.basename(caminho)}: {e}. Pulando arquivo...")

        if idx % 36 == 0 or idx == len(arquivos):
            print(f"  -> Registry: {idx}/{len(arquivos)} arquivos | {len(by_id)} IDs e {len(by_name)} nomes mapeados")

    # Salva cache para não precisar reprocessar o Passe 1
    with open(cache_path, "w", encoding="utf-8") as f:
        json.dump({"by_id": {str(k): v for k, v in by_id.items()}, "by_name": by_name}, f)

    return by_id, by_name


def executar_pipeline_github() -> pd.DataFrame:
    arquivos = listar_arquivos_github()
    if not arquivos:
        raise FileNotFoundError(f"Nenhum arquivo JSON encontrado em {PASTA_GITHUB}")

    registry_id, registry_name = construir_registry_linguagens(arquivos)

    print("\n[GH ARCHIVE - PASSE 2] Extraindo eventos, propagando linguagens e agregando por mês...")
    agregados = {}
    amostra_antes = []

    for idx, caminho in enumerate(arquivos, 1):
        opener = gzip.open if caminho.endswith(".gz") else open
        eventos_vistos_arquivo = set()

        with opener(caminho, "rt", encoding="utf-8") as f:
            for linha in f:
                ev = as_dict(json.loads(linha))
                if len(amostra_antes) < 5:
                    amostra_antes.append({
                        "arquivo": os.path.basename(caminho),
                        "type": ev.get("type"),
                        "created_at": ev.get("created_at"),
                        "repo": str(ev.get("repo") or ev.get("repository"))[:100],
                    })

                dados = _extrair_campos_evento(ev)
                if not dados or dados["event_id"] in eventos_vistos_arquivo:
                    continue
                eventos_vistos_arquivo.add(dados["event_id"])

                # Lookup da linguagem (direta ou via Registry histórico)
                lang_canon = None
                if dados["lang_direta"]:
                    res = resolver_tecnologias(dados["lang_direta"])
                    lang_canon = res[0] if res else None
                if not lang_canon and dados["repo_id"] in registry_id:
                    lang_canon = registry_id[dados["repo_id"]]
                if not lang_canon and dados["repo_name_lower"] in registry_name:
                    lang_canon = registry_name[dados["repo_name_lower"]]

                if not lang_canon:
                    continue

                ano = int(dados["ano_mes"][:4])
                mes = int(dados["ano_mes"][5:7])
                chave = (ano, mes, lang_canon, dados["event_type"], dados["is_bot"])

                if chave not in agregados:
                    agregados[chave] = {
                        "qtd_eventos": 0,
                        "repos": set(),
                        "atores": set(),
                        "qtd_novos_repos": 0,
                    }

                bucket = agregados[chave]
                bucket["qtd_eventos"] += 1
                if dados["repo_name_lower"]:
                    bucket["repos"].add(dados["repo_name_lower"])
                if dados["actor_login"]:
                    bucket["atores"].add(dados["actor_login"])
                if dados["event_type"] == "CreateEvent" and dados["ref_type"] == "repository":
                    bucket["qtd_novos_repos"] += 1

        if idx % 36 == 0 or idx == len(arquivos):
            print(f"  -> Agregação: {idx}/{len(arquivos)} arquivos processados")

    pd.DataFrame(amostra_antes).to_csv(PASTA_STAGING / "amostra_antes_github.csv", index=False)

    linhas_finais = []
    for (ano, mes, tech, tipo_ev, is_bot), vals in agregados.items():
        linhas_finais.append({
            "ano": ano,
            "mes": mes,
            "nome_tecnologia": tech,
            "event_type": tipo_ev,
            "is_bot": is_bot,
            "qtd_eventos": vals["qtd_eventos"],
            "repos_distintos": len(vals["repos"]),
            "atores_distintos": len(vals["atores"]),
            "qtd_novos_repos": vals["qtd_novos_repos"],
        })

    df_gh = pd.DataFrame(linhas_finais)
    df_gh.head(10).to_csv(PASTA_STAGING / "amostra_depois_github.csv", index=False)
    return df_gh