# Documentação Completa do Projeto — Evolução e Valorização das Tecnologias (2011–2025)

- **Disciplina:** COM11075 – Tópicos Especiais em BD II
- **Instituição:** Universidade Federal do Espírito Santo (UFES) — CCENS / DCOMP
- **Autores:** Pedro Alonso e Stephano Scaramussa
- **Objetivo deste documento:** Consolidar, em uma única referência ponta a ponta, todas as decisões arquiteturais, entregas já implementadas (**Etapas 1, 2 e preparação da Etapa 3**) e o roteiro de execução final no **Power BI Desktop**, sem substituir os documentos técnicos especializados do repositório.

---

## 1. Mapa da Documentação do Repositório

Cada documento do projeto cumpre um papel específico e complementar:

| Documento | Papel no Projeto |
| :--- | :--- |
| [`README.md`](../README.md) | Porta de entrada do repositório: visão geral, KPIs, estrutura de pastas e comandos de execução. |
| [`documentacao/documentacao_completa.md`](documentacao_completa.md) | **Este arquivo:** consolidação completa do projeto (Etapas 1, 2 e 3 + próximos passos no Power BI). |
| [`documentacao/diagnostico_schema_e_integracao.md`](diagnostico_schema_e_integracao.md) | *Data profiling* detalhado, tabelas completas de *Schema Drift* (2011–2025), matriz de presença de `language` no GH Archive e estratégia original de integração. |
| [`documentacao/relatorio_ETL.md`](relatorio_ETL.md) | Evidências estatísticas do ETL (compressão 56,65 GB → 321 MB), gráficos de volume, detalhamento técnico de limpeza e prova do JOIN multi-granularidade. |
| [`referencias/fontes_dados.md`](../referencias/fontes_dados.md) | Registro oficial das 3 fontes públicas, links, recortes amostrais e política de dados locais. |
| [`data_warehouse/ddl_dw.sql`](../data_warehouse/ddl_dw.sql) | DDL de referência das 4 dimensões e 3 tabelas fato em PostgreSQL. |
| [`data_warehouse/views_bi.sql`](../data_warehouse/views_bi.sql) | Camada analítica SQL: 6 índices de performance + 5 views prontas para consumo no Power BI. |
| [`data_warehouse/dax_medidas.md`](../data_warehouse/dax_medidas.md) | Biblioteca de medidas DAX, relacionamentos do modelo semântico e hierarquias para o Power BI. |
| [`dashboards/especificacao_dashboards_powerbi.md`](../dashboards/especificacao_dashboards_powerbi.md) | Projeto visual e analítico dos 5 dashboards obrigatórios da Etapa 3. |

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
        MODEL["Modelo Semântico (Import)<br/>Relacionamentos + Hierarquias + DAX"]
        DASH["5 Dashboards Interativos<br/>Evolução | Hype | Atrito |<br/>Mercado & Geo | Pós-LLMs"]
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

## 5. Etapa 3 — Camada Analítica, Power BI e Dashboards

### 5.1. O que Já Foi Implementado para a Etapa 3
1. **DDL de Referência ([`data_warehouse/ddl_dw.sql`](../data_warehouse/ddl_dw.sql)):** documentação SQL limpa de toda a Constelação de Fatos.
2. **Índices e Views Analíticas ([`data_warehouse/views_bi.sql`](../data_warehouse/views_bi.sql)):** aplicados automaticamente por `loader.py` (e validados nos bancos `dw_tecnologias` e `dw_tecnologias_SAMPLE`):
   - **6 índices** nas colunas de junção/filtro das tabelas fato (especialmente `fato_mercado_sods`).
   - **`vw_dim_ano`:** dimensão anual limpa (`ano`, `sk_tempo_anual`, `data_ano`).
   - **`vw_mensal_gh_sede`:** cruzamento mensal 1:1 entre GitHub (humanos vs. bots) e SEDE com shares percentuais, razão interesse/produção e índice de atrito relativo.
   - **`vw_tri_fonte_anual`:** visão consolidada anual das 3 fontes sem *fan-out*, incluindo salários ponderados por respondentes, crescimento YoY (`LAG`) e classificação automática de `estagio_ciclo_vida`.
   - **`vw_mercado_geografia_sods`:** visão agregada por país × ano × tecnologia para renderização rápida de mapas no Power BI.
   - **`vw_efeito_pos_llms`:** comparativo direto pré-LLM (`2021–2022`) vs. pós-LLM (`2024–2025`) entre queda de perguntas SEDE e atividade de código no GitHub.
3. **Biblioteca de Medidas DAX ([`data_warehouse/dax_medidas.md`](../data_warehouse/dax_medidas.md)):** todas as fórmulas DAX prontas para colar na tabela `_Medidas` no Power BI Desktop, além do mapa de relacionamentos e hierarquias (`Hierarquia Tempo` e `Hierarquia Tecnologia`).
4. **Projeto Completo dos 5 Dashboards ([`dashboards/especificacao_dashboards_powerbi.md`](../dashboards/especificacao_dashboards_powerbi.md)):** especificação página por página cobrindo todos os critérios obrigatórios do enunciado:
   - **D1 — Panorama Geral & Evolução Temporal (2011–2025)**
   - **D2 — Hype vs. Adoção Real (*Hype-to-Reality*)**
   - **D3 — Atrito Técnico & Maturidade do Ecossistema**
   - **D4 — Mercado de Trabalho, Geografia & Prêmio Salarial**
   - **D5 — Ciclo de Vida Tecnológico & Efeito Pós-LLMs (2022–2025)**

### 5.2. O que Será Feito na Sequência (Roteiro de Execução no Power BI)

| Fase | Atividade Pendente | Entregável Esperado |
| :-: | :--- | :--- |
| **1** | Garantir que o banco final `dw_tecnologias` esteja carregado com a base completa (`python -m etl.main` sobre `dados/raw/`), mantendo `dw_tecnologias_SAMPLE` para testes rápidos. | Instância PostgreSQL completa com 7 tabelas + 5 views populadas. |
| **2** | Conectar o **Power BI Desktop** ao PostgreSQL (`127.0.0.1:5432/dw_tecnologias`) em modo **Importação**, validar relacionamentos (`1:*`), configurar a coluna `Data Mes` e criar as hierarquias de Tempo e Tecnologia. | Modelo semântico validado no Power BI. |
| **3** | Criar a tabela `_Medidas` no Power BI Desktop e inserir as medidas DAX de [`data_warehouse/dax_medidas.md`](../data_warehouse/dax_medidas.md), validando os números contra consultas SQL diretas no PostgreSQL. | Camada de KPIs auditada e sem distorções de granularidade. |
| **4** | Construir visualmente as **5 páginas de dashboard** conforme [`dashboards/especificacao_dashboards_powerbi.md`](../dashboards/especificacao_dashboards_powerbi.md), configurar segmentadores sincronizados, navegação entre páginas e categoria geográfica (`País/Região`) no mapa do Dashboard 4. | Arquivo final `dashboards/evolucao_tecnologias_bi.pbix`. |
| **5** | Extrair a síntese dos principais resultados obtidos com os dashboards reais (tendências, rankings, anomalias e achados pós-LLMs) e preparar a demonstração interativa ao vivo da Entrega 3. | Relatório de resultados + slides finais em `apresentacoes/`. |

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

> **Nota sobre resultados da carga:** os números completos da carga de 56,65 GB estão registrados em [`documentacao/relatorio_ETL.md`](relatorio_ETL.md). Na validação com `--sample` (57 tecnologias canônicas), o pipeline gera 180 registros em `dim_tempo`, 57 em `dim_tecnologia`, 87 em `dim_geografia`, 444 em `dim_perfil_dev`, 342 em `fato_atividade_github`, 1.038 em `fato_interacao_sede`, 14.324 em `fato_mercado_sods`, além das 5 views analíticas (`vw_dim_ano`: 15; `vw_mensal_gh_sede`: 1.216; `vw_tri_fonte_anual`: 644; `vw_mercado_geografia_sods`: 8.576; `vw_efeito_pos_llms`: 57).
