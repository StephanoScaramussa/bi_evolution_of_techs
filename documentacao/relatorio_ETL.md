# Relatório Técnico do Processo de ETL e Validação Estatística

**Projeto:** Evolução e Valorização das Tecnologias no Desenvolvimento de Software (2011–2025)  
**Disciplina:** COM11075 – Tópicos Especiais em BD II (UFES)  
**Pipeline:** [`etl/main.py`](../etl/main.py) → PostgreSQL (`dw_tecnologias`)

---

## 1. Visão Geral da Arquitetura de ETL

O processo de **Extração, Transformação e Carga (ETL)** foi implementado de forma modular em Python (`pandas`, `numpy`, `SQLAlchemy`, `psycopg2`), integrando três fontes heterogêneas com formatos, esquemas e granularidades distintas em um **Data Warehouse em Constelação de Fatos (*Galaxy Schema*)** no PostgreSQL.

```mermaid
flowchart LR
    subgraph RAW["Camada Raw (56,65 GB locais)"]
        GH["GH Archive<br/>179 JSONs (55,39 GB)<br/>Dia 15, 14h UTC (2011-02..2025-12)"]
        SEDE["SEDE<br/>1 CSV (5,61 MB | 44.741 linhas)<br/>Dia 15, 14h UTC (2011-01..2025-12)"]
        SODS["Stack Overflow Survey<br/>15 CSVs (1,25 GB | 872.667 resp.)<br/>Anual (2011..2025)"]
    end

    subgraph ETL["Pipeline Modular (etl/)"]
        CFG["Governança Semântica<br/>tech_synonyms.json + settings.py"]
        PGH["gh_archive.py<br/>2 Passes + Repo_Language_Registry<br/>+ Filtro de Bots"]
        PSEDE["sede.py<br/>Regex Tags + Deduplicação<br/>+ Tempo Resposta (Mediana)"]
        PSODS["sods.py<br/>5 Gerações Schema Drift<br/>+ Bug Excel + Outliers USD"]
    end

    subgraph DW["PostgreSQL: dw_tecnologias (321 MB)"]
        DIMS["4 Dimensões Conformadas<br/>dim_tempo | dim_tecnologia<br/>dim_geografia | dim_perfil_dev"]
        FATS["3 Tabelas Fato<br/>fato_atividade_github (Mensal)<br/>fato_interacao_sede (Mensal)<br/>fato_mercado_sods (Anual)"]
    end

    GH --> PGH
    SEDE --> PSEDE
    SODS --> PSODS
    CFG -.-> PGH
    CFG -.-> PSEDE
    CFG -.-> PSODS
    PGH --> FATS
    PSEDE --> FATS
    PSODS --> FATS
    DIMS <--> FATS
```

---

## 2. Evidências Estatísticas da Utilidade do ETL

Os números abaixo foram coletados diretamente dos arquivos brutos em `dados/raw/` e da instância carregada no PostgreSQL (`dw_tecnologias`), comprovando o impacto do ETL em **compressão analítica, limpeza de ruído, padronização semântica e viabilidade para BI**.

### 2.1. Redução de Volume Físico e Largura de Esquema

| Fonte / Tabela | Entrada Bruta (`dados/raw/`) | Saída no DW (`dw_tecnologias`) | Redução / Ganho Analítico |
| :--- | :--- | :--- | :--- |
| **GH Archive** → `fato_atividade_github` | **55,39 GB** (179 JSONs; ~60–150+ campos aninhados/evento) | **4,07 MB** (**31.291 linhas** agregadas) | **-99,993%** em disco (~13.900× menor); >90% dos campos descartados |
| **SEDE** → `fato_interacao_sede` | **5,61 MB** (44.741 perguntas; 15 colunas; 14.242 tags brutas) | **616 kB** (**4.949 linhas** agregadas) | **-89,3%** em disco; **1.042 duplicatas** de tags eliminadas (`38.525 → 37.483`) |
| **SODS** → `fato_mercado_sods` + dims perfil/geo | **1,25 GB** (15 CSVs; 872.667 resp.; **1.602 colunas** somadas) | **308,7 MB** (**3.743.422 células** + 267 países + 6.937 perfis) | **-75,9%** em disco; **~1.250+ colunas** de ruído evitadas (~78–85%/ano) |
| **Total Consolidado** | **56,65 GB** (195 arquivos heterogêneos) | **321,36 MB** (7 tabelas relacionais indexadas) | **-99,45%** em volume total (~180× de compressão analítica) |

> **Nota sobre a `dim_tecnologia`:** A carga medida acima utilizou o conjunto inicial de **39 tecnologias canônicas** (77 aliases). O arquivo de governança [`etl/config/tech_synonyms.json`](../etl/config/tech_synonyms.json) já foi expandido para **57 tecnologias e 101 aliases** (incluindo linguagens de nicho e alto prêmio salarial como `Erlang`, `Elixir`, `Clojure`, `F#`, `OCaml`, `Haskell`, `Zig`, `COBOL`, `Terraform`, `Apache Spark` e `Apache Kafka`), pronto para a próxima carga sem alterar código Python.

```mermaid
xychart-beta
    title "Compressão de Volume: Dados Brutos vs. Data Warehouse (MB - Escala Real)"
    x-axis ["GH Archive Raw", "SODS Raw", "DW Total (Postgres)", "SEDE Raw", "Fato GitHub (DW)", "Fato SEDE (DW)"]
    y-axis "Tamanho (MB)" 0 --> 58000
    bar [56719, 1280, 321, 5.6, 4.1, 0.6]
```

### 2.2. Inventário das Tabelas Carregadas no PostgreSQL

| Tabela no DW | Papel | Registros | Tamanho em Disco | Grão |
| :--- | :--- | :---: | :---: | :--- |
| `dim_tempo` | Dimensão Conformada | `180` | 64 kB | Mês (`201101` a `202512`) |
| `dim_tecnologia` | Dimensão Conformada | `39` *(57 no JSON atual)* | 40 kB | Tecnologia canônica |
| `dim_geografia` | Dimensão (SODS) | `267` | 80 kB | País padronizado |
| `dim_perfil_dev` | Dimensão (SODS) | `6.937` | 1,62 MB | Senioridade × Escolaridade × Papel |
| `fato_atividade_github` | Fato Mensal | `31.291` | 4,07 MB | Mês × Tecnologia × Tipo Evento × `is_bot` |
| `fato_interacao_sede` | Fato Mensal | `4.949` | 616 kB | Mês × Tecnologia |
| `fato_mercado_sods` | Fato Anual | `3.743.422` | 307 MB | Ano × Tecnologia × País × Perfil × Relação |

### 2.3. Controle de Schema Drift: Colunas Brutas Evitadas no SODS (2011–2025)

Ao longo de 15 anos, o Stack Overflow Developer Survey oscilou entre **48 colunas (2021)** e **222 colunas (2015)**, somando **1.602 colunas brutas**. O ETL consolidou todo esse histórico em apenas **7 atributos analíticos** (país, salário USD, senioridade, escolaridade, tipo de desenvolvedor + tecnologias normalizadas via *unpivot*), eliminando perguntas pontuais de humor, anúncios, eletrônicos pessoais e campos de texto livre com >90% de nulidade.

```mermaid
xychart-beta
    title "Colunas Brutas por Edição do Stack Overflow Survey (Total: 1.602 -> ~7 Atributos no DW)"
    x-axis ["2011","2012","2013","2014","2015","2016","2017","2018","2019","2020","2021","2022","2023","2024","2025"]
    y-axis "Nº de Colunas no CSV Bruto" 0 --> 240
    bar [65, 75, 128, 120, 222, 66, 154, 129, 85, 61, 48, 79, 84, 114, 172]
```

### 2.4. Resultados Extraídos das Fontes Mensais (Top 10 e Efeito Pós-LLMs)

```mermaid
xychart-beta
    title "Top 10 Tecnologias no GH Archive (Eventos Acumulados 2011–2025, em milhares)"
    x-axis ["JS", "TS", "Python", "Java", "HTML", "Go", "PHP", "C++", "Ruby", "C#"]
    y-axis "Eventos (milhares)" 0 --> 620
    bar [587, 440, 430, 291, 177, 165, 144, 136, 135, 122]
```

```mermaid
xychart-beta
    title "Evolução Anual de Perguntas na Amostra SEDE (2011–2025) — Efeito Pós-LLMs (-95,5% vs. Pico)"
    x-axis ["2011","2012","2013","2014","2015","2016","2017","2018","2019","2020","2021","2022","2023","2024","2025"]
    y-axis "Perguntas (Dia 15, 14h UTC)" 0 --> 4800
    line [2337, 2929, 3794, 3969, 4266, 4458, 3922, 3607, 3494, 3576, 3299, 2627, 1433, 828, 202]
```

---

## 3. Detalhamento Técnico das Transformações por Fonte

### 3.1. GH Archive (`etl/pipelines/gh_archive.py`)
- **Tratamento de 4 Eras de Schema (2011–2025):** Normaliza diferenças estruturais entre `repository` (2012–2014, onde `actor` é *string*) e `repo` (2011 e 2015–2025, onde `actor` é objeto).
- **Algoritmo em 2 Passes (`Repo_Language_Registry`):** Como `PushEvent`, `WatchEvent`, `IssuesEvent` e `CreateEvent` perderam o campo `language` a partir de 2015 (e `PullRequestEvent` perdeu em Out/2025), o **Passe 1** varreu os 179 arquivos construindo um dicionário histórico com **460.224 `repo_id`s e 476.246 `repo_full_name`s mapeados** para suas linguagens canônicas. O **Passe 2** propagou essas linguagens para todos os eventos alvo, recuperando milhões de eventos que seriam perdidos sem o ETL.
- **Identificação de Automação (`is_bot`):** Separa atividade humana de bots (`[bot]`, ex.: `dependabot[bot]`, `github-actions[bot]`), evitando inflação artificial em `PushEvent` e `PullRequestEvent`.
- **Deduplicação intra-arquivo:** Gera `event_id` (ou hash MD5 na Era 2, onde `id` não existia) para eliminar eventos duplicados.

### 3.2. Stack Exchange Data Explorer (`etl/pipelines/sede.py`)
- **Descarte de Colunas Sem Valor:** Remoção direta de `favorite_count` (**100% nula**), `owner_display_name` (**97,85% nula**) e `post_type_id` (constante `= 1`).
- **Parse e Deduplicação de Tags:** Extração via regex `<([^>]+)>`, normalização via `tech_synonyms.json` e deduplicação por `(post_id, nome_tecnologia)`, reduzindo `38.525 → 37.483` pares (**1.042 duplicatas removidas**, ex.: posts marcados simultaneamente com `<python><python-3.x>`).
- **Métricas Robustas a Outliers:** Cálculo de `taxa_resolucao`, `taxa_sem_resposta` e **mediana** do tempo até resposta aceita (`mediana_tempo_resposta_min`, global de **38,38 min** vs. média distorcida de 18.852 min por outliers de anos).

### 3.3. Stack Overflow Developer Survey (`etl/pipelines/sods.py`)
- **Fallback Automático de Encoding:** Tratamento de bytes `cp1252`/`latin-1` presentes nos CSVs de 2011–2015 que quebravam leitura estrita em `utf-8-sig`.
- **Unificação de 5 Gerações de Schema:**
  - *2011–2015:* Parser *wide* com cabeçalho duplo (`header=[0, 1]`), *forward-fill* do nível 0 para colunas `Unnamed` e *unpivot* para formato longo (`WorkedWith`, `WantToWorkWith`).
  - *2016–2025:* Parser de colunas multivaloradas delimitadas por `;` com suporte a expansões compostas (`HTML/CSS` → `HTML` + `CSS`; `Bash/Shell/PowerShell` → `Shell / Bash` + `PowerShell`) e captura de `Admired` (2024–2025).
- **Reversão do Bug de Datas do Excel (2011–2014):** Converte seriais (`41310`, `41435`, `40944`, `41070`) e datas (`2/5/2013`, `6/10/2014`) de volta para as faixas originais de experiência (`2-5 years`, `6-10 years`).
- **Higienização Salarial e Estatísticas Robustas:** Filtro de outliers irreais (`$1.000 ≤ salario_anual_usd ≤ $1.000.000`), agregação vetorizada de **mediana, P25 e P75** (evitando distorção por salários extremos) e padronização de países/perfis dentro dos limites `VARCHAR` do DW.

---

## 4. Integração (JOIN) de Datasets com Granularidades Diferentes e seu Impacto

Um dos principais desafios arquiteturais deste projeto é cruzar **fontes mensais** (`GH Archive` e `SEDE`, ambas amostradas no dia 15 às 14h UTC) com uma **fonte anual** (`Stack Overflow Developer Survey`).

### 4.1. Estratégia Adotada: Constelação de Fatos (*Galaxy Schema*) com Âncora Anual

Em vez de forçar todas as métricas em uma única tabela fato (o que exigiria replicar os dados anuais do Survey pelos 12 meses ou dividir respondentes por 12), o DW adota **três tabelas fato separadas em seus grãos naturais**, conectadas às dimensões conformadas `dim_tempo` e `dim_tecnologia`:

1. **JOIN Mensal (1:1) — GH Archive × SEDE:**
   - Tanto `fato_atividade_github` quanto `fato_interacao_sede` possuem a chave estrangeira `sk_tempo_mes` (`YYYYMM`, de `201101` a `202512`) e `sk_tecnologia`.
   - Por compartilharem exatamente a mesma janela temporal (dia 15 às 14h UTC), podem ser cruzadas diretamente mês a mês para análises de **sazonalidade, atrito técnico e tendências de curto prazo**.
2. **JOIN Anual (N:1 via `dim_tempo.ano`) — Mensais × SODS:**
   - A `fato_mercado_sods` mantém seu grão **anual**, vinculando-se à `dim_tempo` pela chave âncora **`sk_tempo_anual = ano * 100 + 1`** (ex.: `202401` representa o ano de 2024).
   - Sempre que uma consulta ou visual de BI cruza métricas do **SODS** (ex.: mediana salarial ou % de adoção) com **GH Archive** e/ou **SEDE**, as tabelas mensais são **pré-agregadas por `dim_tempo.ano`** antes do JOIN:

```sql
WITH gh_anual AS (
    SELECT t.ano, f.sk_tecnologia,
           SUM(f.qtd_eventos) AS eventos_gh_ano,
           SUM(f.qtd_novos_repos) AS novos_repos_ano
    FROM fato_atividade_github f
    JOIN dim_tempo t ON t.sk_tempo_mes = f.sk_tempo_mes
    WHERE f.is_bot = FALSE
    GROUP BY t.ano, f.sk_tecnologia
),
sede_anual AS (
    SELECT t.ano, f.sk_tecnologia,
           SUM(f.qtd_perguntas) AS perguntas_sede_ano,
           AVG(f.taxa_resolucao) AS taxa_resolucao_media
    FROM fato_interacao_sede f
    JOIN dim_tempo t ON t.sk_tempo_mes = f.sk_tempo_mes
    GROUP BY t.ano, f.sk_tecnologia
),
sods_anual AS (
    SELECT t.ano, f.sk_tecnologia,
           SUM(f.qtd_respondentes) AS respondentes_ativos,
           PERCENTILE_CONT(0.5) WITHIN GROUP (ORDER BY f.mediana_salario_usd) AS salario_mediano_usd
    FROM fato_mercado_sods f
    JOIN dim_tempo t ON t.sk_tempo_mes = f.sk_tempo_anual
    WHERE f.tipo_relacao = 'WorkedWith'
    GROUP BY t.ano, f.sk_tecnologia
)
SELECT d.nome_canonico, s.ano, s.respondentes_ativos, s.salario_mediano_usd,
       g.eventos_gh_ano, q.perguntas_sede_ano
FROM sods_anual s
JOIN dim_tecnologia d ON d.sk_tecnologia = s.sk_tecnologia
LEFT JOIN gh_anual g ON g.ano = s.ano AND g.sk_tecnologia = s.sk_tecnologia
LEFT JOIN sede_anual q ON q.ano = s.ano AND q.sk_tecnologia = s.sk_tecnologia;
```

### 4.2. Qual o Impacto dessa Decisão Arquitetural?

| Risco / Problema Evitado | O que aconteceria em um JOIN direto (Tabela Única) | Impacto Positivo da Constelação de Fatos |
| :--- | :--- | :--- |
| **Multiplicação de Fatos (*Fan-Out*)** | Replicar os dados anuais do SODS para 12 meses multiplicaria `qtd_respondentes` por **12×** ao somar um ano. | **Integridade matemática garantida:** cada respondente e cada evento é contado exatamente uma vez em seu grão real. |
| **Distorção de Salários e Medianas** | Dividir ou interpolar salários anuais mensalmente criaria falsas variações mensais e distorceria médias/quartis. | **Fidelidade estatística:** `mediana_salario_usd`, `p25` e `p75` permanecem exatos no contexto anual. |
| **Perda de Sazonalidade** | Agregar GH Archive e SEDE para anual já no ETL destruiria a visão mensal (180 meses) e o impacto exato de marcos como Out/2025 ou pós-ChatGPT. | **Dupla resolução analítica:** análises de séries temporais operam no grão **mensal** (GH × SEDE), enquanto análises de valorização salarial operam no grão **anual** (GH + SEDE + SODS). |
| **Assimetria de Cobertura (`disponivel_github`)** | Cruzar frameworks/bancos (presentes no SEDE/SODS, mas ausentes como `language` no GitHub) geraria zeros artificiais no GitHub. | A flag `dim_tecnologia.disponivel_github` permite filtrar automaticamente análises **tri-fonte** (linguagens) vs. **bi-fonte** (frameworks, bancos e cloud). |
