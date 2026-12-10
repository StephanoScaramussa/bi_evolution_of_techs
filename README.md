# Evolução e Valorização das Tecnologias no Desenvolvimento de Software

- **Disciplina:** COM11075 – Tópicos Especiais em BD II
- **Instituição:** Universidade Federal do Espírito Santo (UFES)
- **Autores:** Pedro Alonso e Stephano Scaramussa

## Contextualização, Problema de Negócio e Objetivo Analítico

O ecossistema de desenvolvimento de software passa por transformações contínuas, com o surgimento, consolidação e substituição de linguagens, frameworks e ferramentas em ritmos distintos. Para profissionais, equipes de engenharia e pesquisadores, acompanhar apenas tendências pontuais não é suficiente para distinguir movimentos passageiros de mudanças estruturais no mercado.

- **Problema de negócio:** Compreender como diferentes tecnologias evoluem em termos de adoção pela comunidade, intensidade de uso em projetos públicos, atrito técnico e valorização profissional no mercado de trabalho ao longo do tempo.
- **Objetivo analítico:** Construir um Data Warehouse e painéis de Business Intelligence cobrindo o histórico de **2011 a 2025**, integrando sinais contínuos mensais de atividade de código (GH Archive) e dúvidas técnicas (SEDE) com indicadores anuais de adoção, desejo e remuneração de desenvolvedores (Stack Overflow Developer Survey).
- **Tecnologias empregadas:** Python 3 (`pandas`, `numpy`, `SQLAlchemy`, `psycopg2-binary`), **PostgreSQL** (Data Warehouse em Constelação de Fatos + índices + views analíticas SQL) e **Power BI Desktop** (modelagem dimensional, 39 medidas DAX/TMDL e 6 dashboards interativos).

> Para uma visão consolidada ponta a ponta do projeto (Etapas 1, 2 e 3), consulte [`documentacao/documentacao_completa.md`](documentacao/documentacao_completa.md).

## Fontes de Dados

O projeto integra **três fontes públicas complementares**, documentadas em [`referencias/fontes_dados.md`](referencias/fontes_dados.md):

1. **GH Archive (Mensal — 179 arquivos, 55,39 GB):** Registro histórico de eventos públicos do GitHub amostrados no dia 15 às 14h UTC (`2011-02` a `2025-12`), capturando atividade real de desenvolvimento (`PushEvent`, `PullRequestEvent`, `CreateEvent`, `ReleaseEvent`) e interesse da comunidade (`WatchEvent`, `ForkEvent`).
2. **Stack Exchange Data Explorer — SEDE (Mensal — 1 arquivo, 5,61 MB, 44.741 perguntas):** Extração SQL alinhada **exatamente à mesma janela amostral do GH Archive** (dia 15 às 14h UTC, 180 meses completos de `2011-01` a `2025-12`), medindo volume de dúvidas, taxa de resolução, abandono e tempo mediano até resposta aceita.
3. **Stack Overflow Developer Survey — SODS (Anual — 15 arquivos, 1,25 GB, 872.667 respondentes):** Pesquisas anuais (`2011` a `2025`) sobre tecnologias utilizadas, desejadas e admiradas, perfil profissional, experiência, geografia e remuneração anual em USD.

---

## Arquitetura do Data Warehouse (Constelação de Fatos)

O Data Warehouse (`dw_tecnologias`, em PostgreSQL) utiliza o modelo de **Constelação de Fatos (*Galaxy Schema*)**, com **4 dimensões conformadas** e **3 tabelas fato** preservando o grão natural de cada fonte (comprimindo **56,65 GB brutos** em **~321 MB** estruturados):

```mermaid
erDiagram
    dim_tempo {
        int sk_tempo_mes PK "YYYYMM (201101..202512)"
        int ano
        int semestre
        int trimestre
        int bimestre
        int mes
        varchar nome_mes
    }

    dim_tecnologia {
        int sk_tecnologia PK
        varchar nome_canonico UK
        varchar categoria
        boolean disponivel_github
    }

    dim_geografia {
        int sk_geografia PK
        varchar pais UK
    }

    dim_perfil_dev {
        int sk_perfil PK
        varchar senioridade
        varchar escolaridade
        varchar dev_type
    }

    fato_atividade_github {
        int sk_tempo_mes PK, FK
        int sk_tecnologia PK, FK
        varchar event_type PK
        boolean is_bot PK
        int qtd_eventos
        int repos_distintos
        int atores_distintos
        int qtd_novos_repos
    }

    fato_interacao_sede {
        int sk_tempo_mes PK, FK
        int sk_tecnologia PK, FK
        int qtd_perguntas
        int autores_distintos
        int total_respostas
        bigint total_views
        float score_medio
        float taxa_resolucao
        float taxa_sem_resposta
        float mediana_tempo_resposta_min
    }

    fato_mercado_sods {
        int sk_tempo_anual FK "Âncora anual (YYYY01)"
        int sk_tecnologia FK
        int sk_geografia FK
        int sk_perfil FK
        varchar tipo_relacao "WorkedWith | WantToWorkWith | Admired"
        int qtd_respondentes
        int total_respondentes_ano
        float mediana_salario_usd
        float p25_salario_usd
        float p75_salario_usd
    }

    dim_tempo ||--o{ fato_atividade_github : "mensal (sk_tempo_mes)"
    dim_tempo ||--o{ fato_interacao_sede : "mensal (sk_tempo_mes)"
    dim_tempo ||--o{ fato_mercado_sods : "anual (sk_tempo_anual = YYYY01)"
    dim_tecnologia ||--o{ fato_atividade_github : "conforma"
    dim_tecnologia ||--o{ fato_interacao_sede : "conforma"
    dim_tecnologia ||--o{ fato_mercado_sods : "conforma"
    dim_geografia ||--o{ fato_mercado_sods : "segmenta"
    dim_perfil_dev ||--o{ fato_mercado_sods : "segmenta"
```

---

## Como foi feito o JOIN entre Granularidades Diferentes (e qual o Impacto)

As três bases possuem granularidades distintas: **GH Archive** e **SEDE** são **mensais** (180 meses sincronizados no dia 15 às 14h UTC), enquanto o **SODS** é **anual** (15 edições).

- **Como o JOIN funciona:**
  1. **GH Archive × SEDE (Mensal 1:1):** Cruzam diretamente por `sk_tempo_mes` (`YYYYMM`) e `sk_tecnologia`, permitindo análises mensais de sazonalidade, atrito técnico e tendências contínuas.
  2. **Mensais × SODS (Anual via `dim_tempo.ano`):** A `fato_mercado_sods` é armazenada em seu grão **anual** apontando para a chave âncora **`sk_tempo_anual = ano * 100 + 1`** (ex.: `202401` → 2024) em `dim_tempo`. Para cruzamentos tri-fonte (SQL ou Power BI), as métricas mensais de GitHub e SEDE são **agregadas por `dim_tempo.ano`** antes do JOIN com o SODS.
- **Qual o impacto dessa decisão:**
  - **Evita *fan-out* e duplicação de somas:** Não replica respondentes da Survey pelos 12 meses (o que inflaria totais em 12×).
  - **Preserva a precisão estatística dos salários:** `mediana_salario_usd`, `p25` e `p75` permanecem fiéis ao levantamento anual, sem interpolações artificiais.
  - **Mantém a granularidade mensal intacta:** Não sacrifica a resolução mensal do GH Archive e do SEDE para caber na Survey.
  - **Respeita o escopo de cada fonte:** O atributo `dim_tecnologia.disponivel_github` impede que frameworks/bancos ausentes no GitHub Linguist gerem zeros artificiais em KPIs tri-fonte.

Mais detalhes técnicos, provas estatísticas do ETL e consultas SQL de exemplo estão em [`documentacao/relatorio_ETL.md`](documentacao/relatorio_ETL.md), [`documentacao/diagnostico_schema_e_integracao.md`](documentacao/diagnostico_schema_e_integracao.md) e [`documentacao/documentacao_completa.md`](documentacao/documentacao_completa.md).

---

## KPIs e Perguntas Analíticas

Os indicadores abaixo orientam a camada semântica ([`data_warehouse/views_bi.sql`](data_warehouse/views_bi.sql) e [`data_warehouse/dax_medidas.md`](data_warehouse/dax_medidas.md)) e os **5 dashboards interativos no Power BI**:

| # | KPI | Pergunta Analítica Respondida | Fontes | Fórmula / Lógica de Cálculo | Dashboard |
| :-: | :--- | :--- | :--- | :--- | :-: |
| **1** | **Atividade Humana & Share % de PRs** | Quais linguagens concentram a produção real de código open-source ao longo de 2011–2025? | GH Archive | `SUM(qtd_eventos)` com `is_bot = FALSE`; `Share % PRs = PRs_tech / Total_PRs_periodo` | D1 |
| **2** | **Taxa de Automação (Bots %)** | Quanto da atividade pública do GitHub é impulsionada por bots (`dependabot`, `github-actions`)? | GH Archive | `Eventos(is_bot = TRUE) / Total_Eventos` | D1 |
| **3** | **Volume e Share % de Dúvidas Técnicas** | Como evolui a participação relativa de cada tecnologia na demanda por suporte da comunidade? | SEDE | `SUM(qtd_perguntas)` e `Perguntas_tech / Total_Perguntas_periodo` | D1, D3 |
| **4** | **Taxa de Adoção Anual (% Uso)** | Qual parcela dos desenvolvedores declara utilizar a tecnologia profissionalmente a cada ano? | SODS | `Respondentes(WorkedWith) / total_respondentes_ano` | D1, D2, D4 |
| **5** | **Índice de Hype vs. Adoção Real** | Quais tecnologias têm entusiasmo acima do uso real (*hype*) vs. domínio consolidado em produção? | SODS + GH Archive | `Razão Desejo/Uso = WantToWorkWith / WorkedWith`; `Taxa de Admiração = Admired / WorkedWith`; `Interesse/Produção GH = (Watch+Fork) / (Push+PR)` | D2 |
| **6** | **Índice de Atrito Relativo** | Quais tecnologias geram mais dúvidas no Stack Overflow por unidade de código no GitHub? | SEDE + GH Archive | `Share % Perguntas SEDE / Share % Pull Requests GitHub` (para `disponivel_github = TRUE`) | D3 |
| **7** | **Maturidade de Suporte Comunitário** | Quão eficaz e rápida é a comunidade para resolver dúvidas técnicas de cada ecossistema? | SEDE | `Taxa de Resolução (%)`, `Taxa sem Resposta (%)` e `Mediana de Tempo até Resposta Aceita (min)` | D3 |
| **8** | **Remuneração Mediana USD & Dispersão (IQR)** | Quanto o mercado remunera cada tecnologia e qual a variação entre quartis por país e perfil? | SODS | Mediana salarial USD ponderada por respondentes (`WorkedWith`), `P25`, `P75` e `IQR = P75 - P25` | D4 |
| **9** | **Prêmio Salarial por Escassez** | Quais tecnologias pagam acima da mediana de mercado devido à baixa oferta de especialistas? | SODS + GH Archive | `(Salario_Mediano_Tech - Salario_Mediano_Mercado) / Salario_Mediano_Mercado` cruzado com `% Adoção` | D4 |
| **10** | **Crescimento YoY e Estágio do Ciclo de Vida** | Quais tecnologias são emergentes, consolidadas, legadas em manutenção ou em declínio? | GH Archive + SEDE + SODS | Variação YoY de `PullRequestEvent`, `qtd_novos_repos` e `% Adoção` combinada à `Razão Desejo/Uso` | D5 |
| **11** | **Efeito Pós-LLMs (2022 → 2025)** | Como a adoção de LLMs impactou as dúvidas no Stack Overflow em comparação à atividade de código no GitHub? | SEDE + GH Archive | Contraste da variação % média pré-LLM (`2021–2022`) vs. pós-LLM (`2024–2025`) em perguntas SEDE vs. eventos humanos no GitHub | D5 |
| **12** | **Volumetria & Auditoria de Registros no DW** | Quantos registros das tabelas fato sustentam cada visão analítica e como esse total reage aos filtros? | GH Archive + SEDE + SODS | `COUNTROWS()` por tabela fato (`DW Total Registros Fatos` = `4.212.848`), `GH Eventos Total` (`3.210.260`) e `SODS Base Respondentes Ano` (`872.667`) | D6 |

---

## Business Intelligence e Dashboards (Etapa 3 — Power BI)

A camada de BI conecta o **Power BI Desktop** (modo **Importação**) diretamente ao PostgreSQL, utilizando as tabelas da Constelação de Fatos e **5 views analíticas** criadas automaticamente pelo pipeline ([`data_warehouse/views_bi.sql`](data_warehouse/views_bi.sql)):

- `vw_dim_ano` — Dimensão anual auxiliar para cruzamentos anuais sem *fan-out*.
- `vw_mensal_gh_sede` — Cruzamento mensal 1:1 (GH Archive × SEDE) com shares percentuais e índice de atrito.
- `vw_tri_fonte_anual` — Visão anual consolidada das 3 fontes com crescimento YoY e classificação de ciclo de vida.
- `vw_mercado_geografia_sods` — Agregação por país, ano e tecnologia para mapas geográficos e salários.
- `vw_efeito_pos_llms` — Comparativo pré-IA (`2021–2022`) vs. pós-IA (`2024–2025`) por tecnologia.

### Dashboards Implementados no Power BI ([`dashboards/evolucao_tecnologias_bi.pbix`](dashboards/evolucao_tecnologias_bi.pbix) — 28,5 MB)

Todos os **6 dashboards interativos** estão prontos em modo **Importação** (100% navegáveis offline no Power BI Desktop, sem necessidade de PostgreSQL ou dos 56 GB brutos na máquina de apresentação), detalhados em [`dashboards/especificacao_dashboards_powerbi.md`](dashboards/especificacao_dashboards_powerbi.md) e com roteiro de apresentação ao vivo em [`apresentacoes/roteiro_apresentacao_etapa3.md`](apresentacoes/roteiro_apresentacao_etapa3.md):

1. **`1. Panorama Temporal`:** séries temporais (2011–2025) com *drill-down* (`Ano → Semestre → Trimestre → Mês`), ascensão de TypeScript/Python, automação de bots (`2,7%` em 2018 → `24,6%` em 2025) e comparação por categoria (`Categoria → Tecnologia`).
2. **`2. Hype vs. Adoção`:** quadrante de dispersão Desejo × Uso Real (`Y = 1,0`), Top 10 Admiração (`Rust 77,3%`, `Elixir 71,4%`, `Docker 70,5%`, `PostgreSQL 70,0%`), GitHub Interesse vs. Produção e série histórica `2013–2025`.
3. **`3. Atrito e Maturidade`:** ranking de Atrito Relativo (`Go 0,08` e `TypeScript 0,13` entre os menores atritos), dispersão Tempo de Resposta × Taxa de Resolução (`52,4%` resolução global; mediana `39,5 min`) e séries de abandono.
4. **`4. Mercado e Geografia`:** mapa coroplético salarial por país (`EUA $147k`, `Suíça $121k`, `Israel $120k`), dispersão de Prêmio por Escassez (`Erlang $123,5k`, `Clojure $120,6k`, `Scala $114,3k`, `Terraform $114,2k`), faixas `P25`/`Mediana`/`P75` e segmentação por `senioridade`/`dev_type`.
5. **`5. Ciclo de Vida e Pós-LLMs`:** contraste empírico pré vs. pós-ChatGPT (`SEDE -85,3%` vs. `GH Humanos +5,1%`, com linha em `2022`), variação por linguagem, Mapa de Árvore do Ciclo de Vida 2025 e painel executivo de decisão.
6. **`6. Volumetria do DW`:** auditoria transparente do total de registros em todas as visualizações (`4.212.848` registros nas 3 tabelas fato, `3.210.260` eventos GitHub totais, `39.117` perguntas SEDE e `872.667` respondentes), com evolução temporal, distribuição por categoria e tabela conciliada 100% com o PostgreSQL.

---

## Execução do Pipeline ETL e Camada Analítica

1. Crie/ative o ambiente virtual Python (64-bit) e instale as dependências:
   ```powershell
   # Caso o PowerShell bloqueie scripts locais, libere na sessão atual:
   Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
   .\.venv\Scripts\Activate.ps1
   pip install -r requirements.txt
   ```
2. Garanta que o PostgreSQL esteja em execução (os bancos `dw_tecnologias` e `dw_tecnologias_SAMPLE` são criados automaticamente caso ainda não existam; você também pode configurar `DATABASE_URL` e/ou `DATABASE_URL_SAMPLE`).
3. Execute o pipeline modular a partir da raiz do repositório (a carga já aplica automaticamente os índices e as views analíticas de [`data_warehouse/views_bi.sql`](data_warehouse/views_bi.sql)):
   - **Base completa local (`dados/raw/` → banco `dw_tecnologias`):**
     ```powershell
     python -m etl.main
     ```
   - **Amostra leve versionada (`dados/sample/`, ~3,2 MB, todas as colunas e eras de 2011–2025 → banco `dw_tecnologias_SAMPLE`):**
     ```powershell
     python -m etl.main --sample
     # equivalente a: python -m etl.main --source sample
     ```
   - **Atualizar apenas índices e views analíticas de BI** (sem reprocessar o ETL):
     ```powershell
     python -m etl.main --views-only          # aplica em dw_tecnologias
     python -m etl.main --sample --views-only # aplica em dw_tecnologias_SAMPLE
     ```
   - *(Opcional)* Para testar extração e transformação sem sobrescrever o PostgreSQL:
     ```powershell
     python -m etl.main --sample --no-load
     ```
4. **Abertura / Atualização no Power BI Desktop:**
   - Para **visualizar e apresentar** offline (sem precisar do PostgreSQL): basta abrir [`dashboards/evolucao_tecnologias_bi.pbix`](dashboards/evolucao_tecnologias_bi.pbix) diretamente no Power BI Desktop.
   - Para **recarregar dados ou reaplicar as medidas**: conecte ao PostgreSQL (`127.0.0.1:5432`, banco `dw_tecnologias` ou `dw_tecnologias_SAMPLE`) e utilize [`data_warehouse/medidas_powerbi.tmdl`](data_warehouse/medidas_powerbi.tmdl) na **Exibição TMDL** (documentação completa em [`data_warehouse/dax_medidas.md`](data_warehouse/dax_medidas.md)).

---

## Estrutura do Repositório e Política de Dados Locais

```text
./
├── apresentacoes/
│   └── roteiro_apresentacao_etapa3.md      # Roteiro de apresentação ao vivo (6 dashboards + gráficos)
├── dashboards/
│   ├── evolucao_tecnologias_bi.pbix        # Relatório final Power BI Desktop (28,5 MB, offline, 6 painéis)
│   └── especificacao_dashboards_powerbi.md # Projeto completo dos 6 dashboards Power BI (Etapa 3)
├── data_warehouse/
│   ├── ddl_dw.sql               # DDL de referência da Constelação de Fatos (PostgreSQL)
│   ├── views_bi.sql             # 6 índices analíticos + 5 views SQL prontas para Power BI
│   ├── dax_medidas.md           # Documentação da biblioteca DAX e modelo semântico
│   └── medidas_powerbi.tmdl     # Script TMDL com 39 medidas DAX prontas para o Power BI Desktop
├── dados/
│   ├── raw/                     # [LOCAL - IGNORADO NO GIT] Datasets brutos completos (56,65 GB)
│   ├── sample/                  # [VERSIONADO NO GIT] Amostras estratificadas (~3,2 MB, 100% das colunas)
│   ├── processed/               # [LOCAL - IGNORADO NO GIT] Dados tratados localmente
│   └── staging/                 # [LOCAL - IGNORADO NO GIT] Amostras antes/depois geradas pelo ETL
├── documentacao/
│   ├── documentacao_completa.md            # Documentação consolidada ponta a ponta (Etapas 1, 2 e 3)
│   ├── diagnostico_schema_e_integracao.md  # Data profiling completo e mapa de Schema Drift (2011–2025)
│   └── relatorio_ETL.md                    # Relatório técnico do ETL, estatísticas, gráficos e JOIN
├── etl/
│   ├── config/
│   │   ├── settings.py          # Caminhos, conexão PostgreSQL (raw/sample) e loader de sinônimos
│   │   └── tech_synonyms.json   # Dicionário canônico de 57 tecnologias e expansões compostas
│   ├── pipelines/
│   │   ├── gh_archive.py        # Parser multi-era + Repo_Language_Registry (2 passes) + filtro bots
│   │   ├── sede.py              # Parse de tags, deduplicação e métricas de atrito técnico
│   │   └── sods.py              # Parser 5 gerações (2011–2025), bug Excel e salários USD
│   ├── warehouse/
│   │   └── loader.py            # Criação automática do banco, carga do DW, índices e views BI
│   └── main.py                  # Orquestrador CLI (--source, --sample, --no-load, --views-only)
├── referencias/
│   └── fontes_dados.md          # Documentação oficial das 3 fontes públicas
├── requirements.txt             # Dependências Python do projeto
├── .gitignore                   # Proteção contra versionamento de datasets pesados e bancos locais
└── README.md                    # Documentação principal do projeto
```

> **Política de dados locais:** Os datasets brutos (`dados/raw/`), dados tratados (`dados/processed/`), arquivos temporários (`dados/staging/`) e bancos locais são mantidos exclusivamente na máquina local e bloqueados no versionamento via `.gitignore`.
