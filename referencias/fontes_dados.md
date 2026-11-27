# Fontes de Dados Oficiais

Este documento registra as **três fontes públicas oficiais** integradas no projeto de Business Intelligence **Evolução e Valorização das Tecnologias no Desenvolvimento de Software (2011–2025)** (COM11075 – Tópicos Especiais em BD II, UFES).

---

## 1. GH Archive

- **Link oficial:** https://www.gharchive.org/
- **Formato e periodicidade:** Arquivos NDJSON (`.json` / `.json.gz`) contendo a linha do tempo horária de eventos públicos do GitHub.
- **Recorte local utilizado:** **179 arquivos mensais** (**55,39 GB** brutos), amostrados sistematicamente no **dia 15 de cada mês às 14h UTC**, cobrindo de **`2011-02` a `2025-12`** *(o mês `2011-01` não existe historicamente no GH Archive, cujo acervo se iniciou em 12/02/2011)*.
- **Papel analítico:** Mede atividade real de desenvolvimento e adoção comunitária em repositórios públicos (`PushEvent`, `PullRequestEvent`, `WatchEvent`, `ForkEvent`, `CreateEvent`, `IssuesEvent`, `ReleaseEvent`), diferenciando contribuições humanas de automações (`[bot]`).
- **Particularidade técnica:** Apresenta 4 eras estruturais de schema (`repository` vs. `repo`, `actor` string vs. objeto e enxugamento de payloads em Out/2025), tratadas via `Repo_Language_Registry` em dois passes no ETL.

---

## 2. Stack Exchange Data Explorer (SEDE)

- **Link oficial:** https://data.stackexchange.com/stackoverflow/query/new
- **Formato e periodicidade:** Extração estruturada em CSV (`QueryResults-SEDE.csv`) obtida via consulta SQL direta sobre a base pública do Stack Overflow.
- **Recorte local utilizado:** **1 arquivo CSV** (**5,61 MB**, **44.741 perguntas**, `post_type_id = 1`), cobrindo **180 meses completos** de **`2011-01` a `2025-12`**, filtrado **exatamente na mesma janela amostral do GH Archive (dia 15 de cada mês, das 14h00 às 14h59 UTC)**.
- **Papel analítico:** Mede demanda por suporte e **atrito técnico** por tecnologia (volume e *share* de perguntas, autores únicos, visualizações, taxa de resolução com resposta aceita, taxa de perguntas sem resposta e **tempo mediano até resposta aceita**).
- **Particularidade técnica:** Tags armazenadas no formato `<tag1><tag2>` (*lowercase*, 14.242 tags brutas distintas) exigem mapeamento canônico e deduplicação por `(post_id, tecnologia)`. Também evidencia a queda estrutural de volume pós-LLMs (de 4.458 perguntas em 2016 para 202 em 2025 na janela amostral), tornando essencial o uso de participação relativa (%) e medianas.

---

## 3. Stack Overflow Developer Survey (SODS)

- **Portal oficial:** https://survey.stackoverflow.co/
- **Repositório oficial:** https://github.com/StackExchange/Survey
- **Formato e periodicidade:** Pesquisas anuais estruturadas em CSV (`SODS_results_AAAA.csv`).
- **Recorte local utilizado:** **15 arquivos anuais** (**1,25 GB** brutos), cobrindo de **2011 a 2025** e somando **872.667 respondentes** (e 1.602 colunas brutas somadas entre as 15 edições).
- **Papel analítico:** Fornece a dimensão de **mercado de trabalho e valorização profissional** — adoção declarada (`WorkedWith`), interesse futuro (`WantToWorkWith`), admiração/retenção (`Admired`), perfil profissional (`DevType`, `EdLevel`, experiência/senioridade), distribuição geográfica (`Country`) e remuneração anual padronizada em USD (`mediana`, `P25` e `P75`).
- **Particularidade técnica:** Atravessa 5 gerações de *Schema Drift* (cabeçalhos duplos *wide* e bug de datas do Excel em 2011–2014; colunas multivaloradas separadas por `;` e variações de nomes de salário e tecnologia de 2016 a 2025), todas harmonizadas pelo pipeline [`etl/pipelines/sods.py`](../etl/pipelines/sods.py).

---

> **Aviso sobre armazenamento local:** Os conjuntos de dados baixados dessas três fontes devem ser armazenados localmente em `dados/raw/`. Esses arquivos (bem como `dados/processed/`, `dados/staging/` e bancos locais) são ignorados pelo Git via `.gitignore` e não devem ser versionados no repositório remoto.
