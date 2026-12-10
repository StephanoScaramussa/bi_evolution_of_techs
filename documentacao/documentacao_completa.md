# Documentação Completa do Projeto — Evolução e Valorização das Tecnologias (2011–2025)

- **Disciplina:** COM11075 – Tópicos Especiais em BD II
- **Instituição:** Universidade Federal do Espírito Santo (UFES) — CCENS / DCOMP
- **Autores:** Pedro Alonso e Stephano Scaramussa
- **Objetivo deste documento:** Consolidar, em uma única referência ponta a ponta, todas as decisões arquiteturais, entregas implementadas nas **Etapas 1, 2 e 3** (incluindo os **6 dashboards concluídos no Power BI** e os **principais resultados analíticos obtidos**), sem substituir os documentos técnicos especializados do repositório.

---

## 1. Mapa da Documentação do Repositório

Cada documento do projeto cumpre um papel específico e complementar:

| Documento | Papel no Projeto |
| :--- | :--- |
| [`README.md`](../README.md) | Porta de entrada do repositório: visão geral, KPIs, estrutura de pastas e comandos de execução. |
| [`documentacao/documentacao_completa.md`](documentacao_completa.md) | **Este arquivo:** consolidação completa do projeto (Etapas 1, 2 e 3 + principais resultados dos dashboards). |
| [`documentacao/diagnostico_schema_e_integracao.md`](diagnostico_schema_e_integracao.md) | *Data profiling* detalhado, tabelas completas de *Schema Drift* (2011–2025), matriz de presença de `language` no GH Archive e estratégia original de integração. |
| [`documentacao/relatorio_ETL.md`](relatorio_ETL.md) | Evidências estatísticas do ETL (compressão 56,65 GB → 321 MB), gráficos de volume, detalhamento técnico de limpeza e prova do JOIN multi-granularidade. |
| [`referencias/fontes_dados.md`](../referencias/fontes_dados.md) | Registro oficial das 3 fontes públicas, links, recortes amostrais e política de dados locais. |
| [`data_warehouse/ddl_dw.sql`](../data_warehouse/ddl_dw.sql) | DDL de referência das 4 dimensões e 3 tabelas fato em PostgreSQL. |
| [`data_warehouse/views_bi.sql`](../data_warehouse/views_bi.sql) | Camada analítica SQL: 6 índices de performance + 5 views prontas para consumo no Power BI. |
| [`data_warehouse/dax_medidas.md`](../data_warehouse/dax_medidas.md) | Documentação das medidas DAX, relacionamentos do modelo semântico e hierarquias para o Power BI. |
| [`data_warehouse/medidas_powerbi.tmdl`](../data_warehouse/medidas_powerbi.tmdl) | Script TMDL validado no Power BI Desktop contendo as **39 medidas DAX** formatadas em 5 pastas de exibição (incluindo `05 Volumetria DW`). |
| [`dashboards/especificacao_dashboards_powerbi.md`](../dashboards/especificacao_dashboards_powerbi.md) | Projeto visual e analítico dos **6 dashboards** implementados na Etapa 3. |
| [`dashboards/evolucao_tecnologias_bi.pbix`](../dashboards/evolucao_tecnologias_bi.pbix) | Arquivo final do Power BI Desktop (**28,5 MB**, modo *Importação*, 100% navegável offline) com os **6 dashboards** implementados. |
| [`apresentacoes/roteiro_apresentacao_etapa3.md`](../apresentacoes/roteiro_apresentacao_etapa3.md) | Roteiro de apresentação ao vivo explicando cada um dos 6 dashboards, cada gráfico, números reais e perguntas prováveis da banca. |

---

## 2. Arquitetura Ponta a Ponta da Solução de BI

```mermaid
flowchart LR
    subgraph FONTES["1. Fontes Públicas (2011–2025)"]
        GH["GH Archive<br/>179 JSONs (55,39 GB)<br/>Dia 15, 14h UTC"]
        SEDE["SEDE / Stack Overflow<br/>1 CSV (5,61 MB | 44.741 posts)<br/>Dia 15, 14h UTC"]
        SODS["Stack Overflow Survey<br/>15 CSVs (1,25 GB | 872.667 resp.)<br/>Anual"]
    end

    subgraph ETL["2. Pipeline ETL Modular (Python)"]
        CFG["Governança Semântica<br/>settings.py + tech_synonyms.json<br/>(57 tecnologias canônicas)"]
        PIPE["Pipelines<br/>gh_archive.py | sede.py | sods.py"]
        LOAD["Carga + Camada BI<br/>loader.py + main.py"]
    end

    subgraph DW["3. Data Warehouse (PostgreSQL)"]
        SCHEMA["Constelação de Fatos<br/>4 Dimensões + 3 Fatos<br/>(dw_tecnologias / _SAMPLE)"]
        BI_SQL["Camada Analítica SQL<br/>6 Índices + 5 Views (views_bi.sql)"]
    end

    subgraph PBI["4. Business Intelligence (Power BI Desktop)"]
        MODEL["Modelo Semântico (Import)<br/>Relacionamentos + Hierarquias + 39 DAX"]
        DASH["6 Dashboards Interativos<br/>Evolução | Hype | Atrito |<br/>Mercado & Geo | Pós-LLMs | Volumetria DW"]
    end

    GH --> PIPE
    SEDE --> PIPE
    SODS --> PIPE
    CFG -.-> PIPE
    PIPE --> LOAD
    LOAD --> SCHEMA
    SCHEMA --> BI_SQL
    SCHEMA --> MODEL
    BI_SQL --> MODEL
    MODEL --> DASH
```

### Tecnologias Empregadas
- **Linguagem e ETL:** Python 3 (`pandas`, `numpy`, `SQLAlchemy`, `psycopg2-binary`).
- **Armazenamento Analítico (DW):** PostgreSQL (`dw_tecnologias` para base completa e `dw_tecnologias_SAMPLE` para amostra versionada).
- **Business Intelligence:** Power BI Desktop (modo **Importação**, modelagem em Constelação de Fatos e biblioteca DAX).
- **Versionamento e Documentação:** Git/GitHub com convenção semântica de commits (*Conventional Commits*) e diagramação Mermaid.

---

## 3. Etapa 1 — Problema de Negócio, Fontes de Dados e KPIs

### 3.1. Problema de Negócio e Objetivo Analítico
O mercado de tecnologia evolui em ciclos rápidos, dificultando separar entusiasmo passageiro (*hype*) de adoção produtiva sustentável e valorização real de carreira. A solução integra **15 anos de histórico (2011–2025)** cruzando três perspectivas complementares:
1. **Produção real de código (GH Archive):** o que desenvolvedores efetivamente constroem e mantêm em repositórios públicos.
2. **Atrito técnico e suporte (SEDE):** onde desenvolvedores enfrentam dúvidas, quão rápido a comunidade responde e como isso mudou após o advento de LLMs.
3. **Mercado de trabalho e percepção (SODS):** o que profissionais declaram usar, desejar e admirar, segmentado por país, senioridade, escolaridade, papel e salário anual em USD.

### 3.2. Resumo das Fontes e Desafios de Qualidade (*Profiling*)
*(Detalhamento completo em [`diagnostico_schema_e_integracao.md`](diagnostico_schema_e_integracao.md) e [`referencias/fontes_dados.md`](../referencias/fontes_dados.md).)*

| Fonte | Periodicidade | Recorte Bruto | Amostra Versionada (`dados/sample/`) | Principais Desafios Identificados no Profiling |
| :--- | :---: | :--- | :--- | :--- |
| **GH Archive** | Mensal (`2011-02`..`2025-12`) | 179 JSONs (~55,39 GB) | 17 `.json.gz` estratificados | Ausência histórica de `2011-01`; 4 eras de schema (`repository` vs. `repo`, `actor` string vs. objeto); perda de `language` em `Push`/`Watch` após 2015 e em `PR` em Out/2025; ruído de bots (`[bot]`). |
| **SEDE** | Mensal (`2011-01`..`2025-12`) | 1 CSV (5,61 MB; 44.741 posts) | 1 CSV estratificado | Janela 100% espelhada com GH Archive (dia 15, 14h UTC); colunas vazias/constantes (`favorite_count` 100% nula, `owner_display_name` 97,85% nula); tags versionadas duplicadas (`<python><python-3.x>`); queda de -95,5% pós-LLMs exigindo métricas relativas. |
| **SODS** | Anual (`2011`..`2025`) | 15 CSVs (1,25 GB; 872.667 resp.) | 15 CSVs (80 resp./ano, 100% colunas) | 5 gerações de *Schema Drift* (1.602 colunas somadas); cabeçalho duplo *wide* em 2011–2015; encoding `cp1252`/`latin-1`; bug de datas do Excel em experiência (`41310`, `2/5/2013`); outliers extremos de salário USD; tecnologias compostas (`HTML/CSS`). |

### 3.3. Catálogo Oficial de KPIs

| Código | KPI | Pergunta Analítica | Fontes | Dashboard |
| :---: | :--- | :--- | :--- | :---: |
| **KPI-01** | Atividade Humana & Share % de PRs | Quais linguagens lideram a produção real de código open-source? | GH Archive | D1 |
| **KPI-02** | Taxa de Automação (Bots %) | Quanto dos eventos do GitHub provém de bots automatizados? | GH Archive | D1 |
| **KPI-03** | Volume e Share % de Perguntas | Como varia a demanda relativa por suporte técnico por tecnologia? | SEDE | D1, D3 |
| **KPI-04** | Taxa de Adoção Anual (`% Uso`) | Qual proporção dos desenvolvedores usa cada tecnologia? | SODS | D1, D2, D4 |
| **KPI-05** | Índice de Hype vs. Adoção Real | O entusiasmo (`WantToWorkWith`, `Admired`, `Watch+Fork`) supera o uso produtivo (`WorkedWith`, `Push+PR`)? | SODS + GH Archive | D2 |
| **KPI-06** | Índice de Atrito Relativo | Quais tecnologias geram mais dúvidas por unidade de Pull Request produzido? | SEDE + GH Archive | D3 |
| **KPI-07** | Maturidade de Suporte Comunitário | Qual a taxa de resolução, taxa de abandono e tempo mediano até resposta aceita? | SEDE | D3 |
| **KPI-08** | Mediana Salarial USD & Dispersão (`P25`/`P75`/`IQR`) | Quanto o mercado paga e qual a amplitude salarial por país e perfil? | SODS | D4 |
| **KPI-09** | Prêmio Salarial por Escassez | Quais tecnologias pagam acima da mediana global devido à menor oferta de profissionais? | SODS + GH Archive | D4 |
| **KPI-10** | Crescimento YoY & Ciclo de Vida | Quais tecnologias são emergentes, consolidadas, legadas ou em declínio? | GH + SEDE + SODS | D5 |
| **KPI-11** | Efeito Pós-LLMs (`2021–2022` vs. `2024–2025`) | Como a adoção de LLMs reduziu dúvidas no Stack Overflow frente à atividade no GitHub? | SEDE + GH Archive | D5 |
| **KPI-12** | Auditoria & Volumetria do DW (`COUNTROWS`) | Quantos registros das tabelas fato sustentam cada visão e como esse total reage aos filtros? | GH + SEDE + SODS | D6 |

---

## 4. Etapa 2 — Processo de ETL e Data Warehouse

*(Provas estatísticas completas, gráficos de compressão e exemplos SQL estão em [`relatorio_ETL.md`](relatorio_ETL.md).)*

### 4.1. Governança Semântica (`etl/config/tech_synonyms.json`)
Todas as três fontes passam pela função `resolver_tecnologias()` em [`etl/config/settings.py`](../etl/config/settings.py):
- **57 tecnologias canônicas** organizadas em categorias (`Linguagem`, `Framework Web`, `Runtime / Web`, `Banco de Dados`, `Cloud / DevOps`, `Dados / Streaming`).
- **Flag `disponivel_github`:** distingue tecnologias identificáveis como linguagem/extensão no GitHub Linguist (evitando zeros artificiais em KPIs tri-fonte para frameworks, bancos e nuvens).
- **Expansões compostas:** desdobra automaticamente entradas fundidas da Survey (`HTML/CSS` → `HTML` + `CSS`; `Bash/Shell/PowerShell` → `Shell / Bash` + `PowerShell`).

### 4.2. Transformações Realizadas por Pipeline
1. **GH Archive ([`etl/pipelines/gh_archive.py`](../etl/pipelines/gh_archive.py)):**
   - Algoritmo em **2 passes**: o Passe 1 constrói o `Repo_Language_Registry` (`repo_id` e `repo_name_lower` → linguagem canônica); o Passe 2 propaga a linguagem retroativa e prospectivamente para eventos sem `language` explícita.
   - Normaliza 4 eras de schema, gera hash MD5 determinístico onde `event_id` não existe (Era 2), classifica `is_bot` (`[bot]` / `-bot`) e agrega por `(ano, mes, tecnologia, event_type, is_bot)`.
2. **SEDE ([`etl/pipelines/sede.py`](../etl/pipelines/sede.py)):**
   - Remove colunas nulas/constantes, extrai tags via regex `<([^>]+)>`, normaliza sinônimos e deduplica pares `(post_id, nome_tecnologia)`.
   - Calcula métricas robustas a outliers (`taxa_resolucao`, `taxa_sem_resposta` e mediana de `tempo_resposta_aceita_min`).
3. **SODS ([`etl/pipelines/sods.py`](../etl/pipelines/sods.py)):**
   - Fallback de encoding (`utf-8-sig` → `cp1252` → `latin-1`).
   - Parser *wide* com cabeçalho duplo e *unpivot* para `2011–2015`; parser multivalorado (`;`) para `2016–2025` (incluindo `Admired` em `2024–2025`).
   - Reversão do bug de datas do Excel em experiência, higienização de salários (`$1.000` a `$1.000.000` USD) e cálculo de `mediana`, `p25` e `p75` por célula.

### 4.3. Modelo Dimensional em Constelação de Fatos (`etl/warehouse/loader.py`)
- **4 Dimensões:** `dim_tempo` (180 meses, `201101`..`202512`), `dim_tecnologia` (57 tecnologias), `dim_geografia` (países normalizados) e `dim_perfil_dev` (`senioridade × escolaridade × dev_type`).
- **3 Tabelas Fato:** `fato_atividade_github` (mensal), `fato_interacao_sede` (mensal) e `fato_mercado_sods` (anual, ancorada em `sk_tempo_anual = ano * 100 + 1`).
- **Resolução de Granularidades Diferentes:** GH Archive e SEDE cruzam 1:1 no grão mensal (`sk_tempo_mes`), enquanto cruzamentos com SODS agregam primeiro as métricas mensais por `dim_tempo.ano` — evitando *fan-out* (multiplicação por 12×) e preservando sazonalidade e precisão salarial.
- **Isolamento de Ambientes e Robustez:**
  - `python -m etl.main` carrega `dados/raw/` em `dw_tecnologias` (compressão medida de **56,65 GB → ~321 MB**).
  - `python -m etl.main --sample` carrega `dados/sample/` em `dw_tecnologias_SAMPLE`.
  - Criação automática do banco no PostgreSQL com tratamento explícito de `UnicodeDecodeError` (`cp1252` no Windows PT-BR) e opção `--views-only` para atualizar a camada analítica sem reprocessar o ETL.

---

## 5. Etapa 3 — Camada Analítica, Power BI e Dashboards Implementados

### 5.1. Artefatos Implementados e Validados
1. **DDL de Referência ([`data_warehouse/ddl_dw.sql`](../data_warehouse/ddl_dw.sql)):** documentação SQL limpa de toda a Constelação de Fatos.
2. **Índices e Views Analíticas ([`data_warehouse/views_bi.sql`](../data_warehouse/views_bi.sql)):** aplicados automaticamente por `loader.py` e validados na base completa **`dw_tecnologias`** (57 tecnologias canônicas):
   - **6 índices** nas colunas de junção/filtro das tabelas fato (especialmente `fato_mercado_sods`, com `4.164.519` registros).
   - **`vw_dim_ano` (`15` registros):** dimensão anual limpa (`ano`, `sk_tempo_anual`, `data_ano`).
   - **`vw_mensal_gh_sede` (`8.304` registros):** cruzamento mensal 1:1 entre GitHub (humanos vs. bots) e SEDE com shares percentuais, razão interesse/produção e índice de atrito relativo.
   - **`vw_tri_fonte_anual` (`808` registros):** visão consolidada anual das 3 fontes sem *fan-out*, incluindo salários ponderados por respondentes, crescimento YoY (`LAG`) e classificação automática de `estagio_ciclo_vida`.
   - **`vw_mercado_geografia_sods` (`148.785` registros):** visão agregada por país × ano × tecnologia para renderização rápida de mapas no Power BI.
   - **`vw_efeito_pos_llms` (`57` registros):** comparativo direto pré-LLM (`2021–2022`) vs. pós-LLM (`2024–2025`) entre queda de perguntas SEDE e atividade de código no GitHub.
3. **Modelo Semântico e Medidas DAX ([`data_warehouse/medidas_powerbi.tmdl`](../data_warehouse/medidas_powerbi.tmdl) e [`data_warehouse/dax_medidas.md`](../data_warehouse/dax_medidas.md)):**
   - **39 medidas DAX** aplicadas diretamente via **Exibição TMDL** do Power BI Desktop na tabela `_Medidas` (organizadas em **5 pastas**: `01 GitHub`, `02 SEDE`, `03 SODS`, `04 KPIs Compostos` e `05 Volumetria DW`), usando o prefixo nativo `'public ...'` das tabelas PostgreSQL e proteção `HASONEVALUE` nas taxas de adoção/desejo.
   - Relacionamentos em Constelação de Fatos (`1:*` direção única), coluna `Data Mes`, categoria geográfica `País/Região` em `dim_geografia[pais]` e hierarquias de *drill-down* **`Hierarquia Tempo`** (`ano → semestre → trimestre → nome_mes`) e **`Hierarquia Tecnologia`** (`categoria → nome_canonico`).
4. **Arquivo Final do Power BI ([`dashboards/evolucao_tecnologias_bi.pbix`](../dashboards/evolucao_tecnologias_bi.pbix) — `28,5 MB`):**
   - Conectado ao banco completo `dw_tecnologias` em modo **Importação** (compressão VertiPaq de **56,65 GB brutos → ~350 MB Postgres → 28,5 MB `.pbix`**, ~2.000× menor), permitindo abrir, filtrar, fazer *drill-down* e apresentar os **6 dashboards** **100% offline** em qualquer máquina com Power BI Desktop.
   - **6 páginas implementadas** conforme [`dashboards/especificacao_dashboards_powerbi.md`](../dashboards/especificacao_dashboards_powerbi.md):
     1. **`1. Panorama Temporal`** — KPIs globais, evolução do share % de PRs (Top 8 linguagens com *drill-down* temporal), humanos vs. bots, dúvidas por categoria (*drill-down* tecnológico) e tabela executiva com barras de dados.
     2. **`2. Hype vs. Adoção`** — Quadrante de dispersão (Uso Produtivo × Desejo com linha `Y = 1,0`), Top 10 Adoção/Desejo/Admiração (2024–2025), GitHub Interesse vs. Produção (barras 100%) e série histórica da razão Desejo/Uso (`2013–2025`).
     3. **`3. Atrito e Maturidade`** — Ranking do Índice de Atrito Relativo (`Share % SEDE ÷ Share % PRs`), dispersão de maturidade de suporte (Tempo de Resposta × Taxa de Resolução), série temporal Resolução vs. Sem Resposta e tabela diagnóstica.
     4. **`4. Mercado e Geografia`** — Mapa coroplético salarial por país, dispersão de Prêmio Salarial por Escassez (Adoção × Salário USD), Top 15 faixas salariais (`P25`/`Mediana`/`P75`) e colunas por `senioridade` com segmentação por `dev_type`.
     5. **`5. Ciclo de Vida e Pós-LLMs`** — Gráfico de eixo duplo SEDE vs. GitHub com marco vertical em `2022` (ChatGPT), barras comparativas de variação pós-LLMs por linguagem, Mapa de Árvore (*Treemap*) do Ciclo de Vida 2025 e painel executivo de decisão.
     6. **`6. Volumetria do DW`** — Auditoria transparente do total de registros em todas as visualizações: 5 cartões de volumetria (`DW Total Registros Fatos` = `4.212.848`, cada tabela fato e `872.667` respondentes únicos), colunas anuais da `fato_mercado_sods`, colunas empilhadas mensais de GitHub + SEDE com rótulos de total, barras por categoria (`Hierarquia Tecnologia`) e tabela de auditoria por tecnologia batendo 100% no último dígito com o PostgreSQL.
5. **Roteiro de Apresentação ([`apresentacoes/roteiro_apresentacao_etapa3.md`](../apresentacoes/roteiro_apresentacao_etapa3.md)):** guia estruturado para demonstração ao vivo dos 6 dashboards, explicando cada gráfico, interações e respostas a perguntas técnicas.

### 5.2. Principais Resultados Analíticos Obtidos (Base Completa `dw_tecnologias`)

| Dashboard | Principais Achados Empíricos (2011–2025) |
| :--- | :--- |
| **1. Panorama Temporal** | • **2.730.572** eventos humanos, **775.319** PRs humanos e **39.117** perguntas SEDE.<br>• **Virada no Share % de PRs (2015 → 2025):** em 2015 lideravam JavaScript (`19,5%`), Python (`13,7%`), Java (`12,0%`), Ruby (`9,9%`) e PHP (`9,8%`); em 2025 **TypeScript assume a liderança (`19,95%`)**, seguido de Python (`14,70%`), JavaScript (`12,70%`), HTML (`10,74%`), Java (`7,96%`) e Go (`5,18%`), com Ruby e PHP saindo do Top 8.<br>• **Explosão de Bots no GitHub:** participação automatizada salta de **`2,70%` (2018)** para **`24,62%` (2025)** — quase 1 em cada 4 eventos públicos. |
| **2. Hype vs. Adoção** | • **Mais Admiradas (2024–2025):** **Rust (`77,3%`)**, Elixir (`71,4%`), **Docker (`70,5%`)**, **PostgreSQL (`70,0%`)**, Zig (`69,0%`), Clojure (`68,4%`), Kubernetes (`65,2%`) e TypeScript (`63,8%`).<br>• **Maior Tração/Hype (`Desejo ÷ Uso > 1,0`):** **Zig (`4,54×`)**, F# (`2,48×`), Elixir (`2,24×`), Erlang (`2,18×`), **Rust (`2,12×`)** e Go (`1,56×`) — contrastando com líderes consolidados como Docker (`40,0%` adoção | `0,80×`) e PostgreSQL (`34,3%` | `0,88×`). |
| **3. Atrito e Maturidade** | • **Métricas globais SEDE:** `52,38%` de resolução (resposta aceita), `14,17%` sem resposta e mediana de **`39,47 min`** até resposta aceita.<br>• **Menor Atrito Relativo (`< 1,0`):** **Go (`0,08`)**, **TypeScript (`0,13`)**, Ruby (`0,27`), Kotlin (`0,46`), Shell/Bash (`0,51`) e JavaScript (`0,78`).<br>• **Maior Atrito Relativo (`> 1,0`):** R (`8,62`), Objective-C (`6,02`), C# (`2,99`), Docker (`2,47`) e Swift (`2,14`). *(Nota crítica: `SQL` apresenta índice extremo porque quase não figura como linguagem principal de repositório no GitHub Linguist.)* |
| **4. Mercado e Geografia** | • **Prêmio Salarial por Escassez (USD/ano, 2021–2025):** linguagens de nicho/funcionais lideram o topo salarial com baixa oferta — **Erlang (`$123.541` | `0,87%` adoção)**, **Clojure (`$120.554` | `1,42%`)**, **OCaml (`$114.990` | `0,68%`)**, **Scala (`$114.346` | `2,37%`)**, **Terraform (`$114.208` | `8,55%`)** e **Elixir (`$113.910` | `1,94%`)**.<br>• **Liderança Geográfica (2021–2025):** Estados Unidos (`$147.251`), Suíça (`$121.159`), Israel (`$119.602`), Irlanda (`$110.670`), Singapura (`$103.460`) e Austrália (`$98.927`). |
| **5. Ciclo de Vida e Pós-LLMs** | • **Desintermediação por IA (`2021–22` vs. `2024–25`):** perguntas no Stack Overflow caem **`-85,30%`**, enquanto eventos humanos no GitHub **crescem `+5,14%`**.<br>• **Divergência por linguagem:** **TypeScript** (`SEDE -83,1%` vs. `GH +43,1%`), **Python** (`-87,7%` vs. `+14,2%`) e **Go** (`-76,0%` vs. `+8,9%`) mantêm expansão de código; já **Ruby** (`-94,4%` vs. `-35,7%`) e **PHP** (`-86,8%` vs. `-16,0%`) caem nas duas bases (declínio estrutural).<br>• **Ciclo de Vida 2025:** 8 *Consolidadas em Expansão* (Python, Docker, PostgreSQL, TypeScript, AWS, React, C#, C++), 13 *Emergentes / Alta Tração* (Kubernetes, Go, Rust, Kotlin, Elixir, Zig, etc.), 9 *Legadas em Manutenção*, 18 *Nicho Estável* e 3 *Em Declínio* (PHP, Oracle, VB.NET). |
| **6. Volumetria do DW** | • **Conciliação exata Power BI ↔ PostgreSQL (`SELECT COUNT(*)`):** **`4.212.848`** registros totais nas 3 fatos (`4.164.519` SODS + `42.545` GitHub + `5.784` SEDE), cobrindo **`3.210.260`** eventos GitHub (humanos + bots), **`39.117`** perguntas SEDE e **`872.667`** respondentes acumulados.<br>• **Líderes em densidade de registros no DW:** JavaScript (`200.750`), Python (`187.336`), SQL (`177.728`), HTML (`152.854`), CSS (`152.315`), Java (`140.233`), Node.js (`138.310`), MySQL (`136.946`) e PostgreSQL (`134.448`). |

### 5.3. Checklist Final de Entrega
- [x] ETL modular reexecutável (`dados/raw/` → `dw_tecnologias` e `dados/sample/` → `dw_tecnologias_SAMPLE`).
- [x] Constelação de Fatos carregada no PostgreSQL + 6 índices + 5 views analíticas BI (`views_bi.sql`).
- [x] 39 medidas DAX versionadas em TMDL (`medidas_powerbi.tmdl`) e aplicadas no Power BI Desktop.
- [x] 6 dashboards interativos concluídos e salvos em `dashboards/evolucao_tecnologias_bi.pbix` (28,5 MB, offline).
- [x] Roteiro de apresentação ao vivo criado em `apresentacoes/roteiro_apresentacao_etapa3.md`.
- [ ] Apresentação interativa final da Etapa 3 diretamente no Power BI Desktop.

---

## 6. Guia Rápido de Execução e Reprodução

```powershell
# 1. Ativar ambiente virtual Python (Windows PowerShell)
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt

# 2. Carregar amostra versionada no banco dw_tecnologias_SAMPLE (~6 segundos)
python -m etl.main --sample

# 3. Carregar base completa local (dados/raw/) no banco dw_tecnologias
python -m etl.main

# 4. (Opcional) Reaplicar apenas índices e views analíticas de BI sem rodar o ETL
python -m etl.main --views-only
python -m etl.main --sample --views-only
```

> **Nota sobre volumes finais carregados (57 tecnologias canônicas):** na carga completa (`dw_tecnologias`), o banco possui `180` registros em `dim_tempo`, `57` em `dim_tecnologia`, `267` em `dim_geografia`, `6.947` em `dim_perfil_dev`, **`42.545`** em `fato_atividade_github`, **`5.784`** em `fato_interacao_sede` e **`4.164.519`** em `fato_mercado_sods`, além das 5 views (`vw_dim_ano`: 15; `vw_mensal_gh_sede`: 8.304; `vw_tri_fonte_anual`: 808; `vw_mercado_geografia_sods`: 148.785; `vw_efeito_pos_llms`: 57), compactados pelo Power BI em apenas **28,49 MB** no arquivo [`dashboards/evolucao_tecnologias_bi.pbix`](../dashboards/evolucao_tecnologias_bi.pbix). Na carga leve (`--sample`, `dw_tecnologias_SAMPLE`), o pipeline executa em ~6 segundos com 14.324 células SODS para validação rápida.
