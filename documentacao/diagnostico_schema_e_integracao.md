# Diagnóstico Técnico de Esquema (Data Profiling) e Estratégia de Integração

**Projeto:** Evolução e Valorização das Tecnologias no Desenvolvimento de Software (2011–2025)  
**Escopo:** Análise exploratória, mapeamento de *Schema Drift*, curadoria da camada *Silver/Trusted* e arquitetura de integração entre GH Archive, Stack Exchange Data Explorer (SEDE) e Stack Overflow Developer Survey (SODS).

---

## 1. Inventário Real dos Dados Brutos Locais

A inspeção direta nos arquivos locais do workspace (armazenados em `./dados/raw/`, ignorados pelo Git conforme política do repositório) revelou o seguinte inventário consolidado:

| Fonte | Caminho Local | Arquivos | Volume Total | Registros / Granularidade | Achados Estruturais Críticos |
| :--- | :--- | :---: | :---: | :--- | :--- |
| **GH Archive** | `dados/raw/github/AAAA-MM-15-14.json` | **179** *(falta `2011-01`)* | ~58 GB (NDJSON) | 1 hora amostral/mês (dia 15, 14h–15h UTC), de `2011-02` a `2025-12` | `2011-01` não existe historicamente no GH Archive (início em 12/02/2011). **4 eras de schema**, com quebra severa em `2025-10` (queda de tamanho de ~674 MB para ~195 MB e remoção de `language` em `PullRequestEvent`). |
| **Stack Overflow Survey (SODS)** | `dados/raw/SODS_results/SODS_results_AAAA.csv` | **15** | ~1,24 GB (CSV UTF-8-SIG) | **872.667** respondentes acumulados (de 2.813 em 2011 a 98.855 em 2018; 49.191 em 2025) | **2011–2015:** cabeçalho em **2 linhas** + codificação *wide* (one-hot) + bug de datas do Excel em experiência. **2016–2025:** 1 linha de cabeçalho + colunas multivaloradas separadas por `;`. Campos de texto livre excedem 128 KB (exige `csv.field_size_limit`). |
| **Stack Exchange Data Explorer (SEDE)** | `dados/raw/QueryResults-SEDE.csv` | **1** | 5,61 MB (CSV UTF-8-SIG) | **44.741** perguntas (`post_type_id = 1`), **180 meses completos** (`2011-01` a `2025-12`) | **100% alinhado à janela amostral do GH Archive** (todos os 44.741 registros são do dia 15, entre 14h00 e 14h59 UTC). Forte queda pós-LLMs: 4.458 perguntas/ano em 2016 vs. 202 em 2025 (-95,5%). |

---

## 2. Mapeamento Completo de Schema Drift (2011 a 2025)

### 2.1. Stack Overflow Developer Survey (`SODS_results_2011.csv` a `2025.csv`)

A pesquisa anual passou por **cinco grandes gerações de esquema** ao longo de 15 anos:

1. **Geração 1 (2011–2014) — Formato *Wide* com Cabeçalho Duplo e Bugs de Planilha:**
   - **Estrutura:** 2 linhas de cabeçalho (linha 1 = texto da pergunta; linha 2 = opção de resposta). Perguntas de múltipla escolha (tecnologias) são espalhadas em dezenas de colunas esparsas onde a célula contém o nome da tecnologia quando marcada ou vazio caso contrário.
   - **Anomalia de Experiência (Bug Excel):** Em 2011–2012, as faixas `"2-5"` e `"6-10"` foram corrompidas pelo Excel em números seriais de data (`41310`, `41435`, `40944`, `41070`). Em 2013–2014, aparecem como datas literais (`2/5/2013`, `6/10/2013`, `2/5/2014`, `6/10/2014`). O ETL precisará de uma regra explícita de reversão dessas datas/seriais para faixas de anos.
   - **Tecnologias:** Em 2011–2012 há apenas tecnologias usadas (*proficient in*), sem pergunta de desejo. Em 2013–2014 surge o bloco *"Which technologies are you excited about?"* (proxy de desejo). Não há separação entre linguagens, bancos de dados, frameworks e plataformas.
   - **Escolaridade:** Ausente entre 2011 e 2014.
   - **Salário:** Faixas categóricas já em USD (`<$20,000`, `$20,000 - $40,000`, ..., `>$140,000`).

2. **Geração 2 (2015–2016) — Transição para *Midpoints* e Colunas Multivaloradas:**
   - **2015:** Ainda usa cabeçalho duplo e formato *wide* (222 colunas!), com blocos `Current Lang & Tech: <X>` (43 colunas) e `Future Lang & Tech: <X>` (43 colunas), misturando linguagens, bancos, frameworks e cloud. Introduz `Compensation: midpoint` (valor numérico em USD) e bloco `Training & Education: <X>` (multi-coluna).
   - **2016:** Primeira edição com **1 linha de cabeçalho** (`snake_case`) e **campos multivalorados delimitados por `;`** (`tech_do`, `tech_want`), mantendo ainda todas as categorias misturadas. Traz `salary_midpoint` (USD) e `experience_midpoint` (anos numéricos).

3. **Geração 3 (2017–2018) — Segregação por Categoria Tecnológica e Conversão Monetária:**
   - **2017:** Separa tecnologias em 4 pares de colunas (`HaveWorked*` / `WantWork*`): `Language`, `Database`, `Framework`, `Platform`. Salário deixa de ser faixa e vira numérico (`Salary`, preenchimento de apenas 28,6%, contendo notação científica como `13e4`). Surge `FormalEducation` e `YearsProgram` / `YearsCodedJob` (em faixas).
   - **2018:** Renomeia pares de tecnologia para `*WorkedWith` / `*DesireNextYear`. Introduz **`ConvertedSalary`** (USD anualizado), acompanhado de `Salary`, `SalaryType` (`Weekly`/`Monthly`/`Yearly`), `Currency` e `CurrencySymbol`. `DeveloperType` vira `DevType` (multivalorado por `;`).

4. **Geração 4 (2019–2020) — Divisão de Frameworks Web vs. Misc e Experiência Numérica:**
   - `Framework*` é dividido em `WebFrame*` (`Webframe*` em 2020 — *case-sensitive!*) e `MiscTech*`.
   - `ConvertedSalary` vira **`ConvertedComp`** (acompanhado de `CompTotal`, `CompFreq`, `CurrencySymbol`).
   - `FormalEducation` vira `EdLevel`; `YearsCoding`/`YearsCodingProf` viram `YearsCode`/`YearsCodePro` (numéricos com extremos textuais `"Less than 1 year"` e `"More than 50 years"`).

5. **Geração 5 (2021–2025) — Padronização `*HaveWorkedWith` / `*WantToWorkWith` / `*Admired` e Era IA:**
   - **2021–2025:** Colunas de tecnologia adotam o padrão `*HaveWorkedWith` e `*WantToWorkWith`. Salário anualizado em USD fixa-se como **`ConvertedCompYearly`**. `Currency` passa a concatenar código ISO + tab/espaço + nome (ex.: `BRL\tBrazilian real`, `EUR European Euro`).
   - **2021–2024:** Introduz `ToolsTech*` (Docker, Kubernetes, npm, Terraform).
   - **2022–2025:** Introduz `WorkExp` (experiência profissional total, não apenas codando).
   - **2023–2025:** `CompFreq` é **removida** (`CompTotal` passa a ser sempre anual). Surgem colunas de IA (`AISearch*`, `AIDev*`, `AISelect`, `AISent`).
   - **2024–2025:** Introduz colunas **`*Admired`** (interseção de quem usou e deseja continuar usando).
   - **Quebras específicas de 2025:** `ToolsTech*` e `MiscTech*` são **extintas** e seus itens (Docker, Kubernetes, npm, Pip, Terraform) são **absorvidos por `PlatformHaveWorkedWith`**. Além disso, **`YearsCodePro` é removida** (permanecendo apenas `YearsCode` e `WorkExp`), e surgem blocos dedicados a modelos e agentes de IA (`AIModels*`, `AIAgents`).

#### Tabela De/Para Consolidada do SODS (2011–2025) — Dicionário Base do ETL

| Ano | Linhas | Linguagens (Usadas / Desejadas) | Bancos de Dados (Usados / Desejados) | Frameworks & Libs (Usados / Desejados) | Plataformas / Cloud / Tools | Remuneração (USD / Bruta / Moeda / Freq) | Geografia | Perfil (`DevType` / `EdLevel` / Experiência) |
| :---: | :---: | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **2011** | 2.813 | *Wide* cols `[30..42]`: `Which languages are you proficient in?` / *(N/A)* | *(Misturado em SQL / Other)* | *(N/A)* | *(N/A)* | Faixa USD: `Including bonus, what is your annual compensation in USD?` *(sem moeda/freq)* | `What Country or Region do you live in?` | `Which of the following best describes your occupation?` / *(EdLevel N/A)* / `How many years of IT/Programming experience...` *(bug Excel)* |
| **2012** | 6.243 | *Wide* cols `[22..36]`: `Which languages are you proficient in?` / *(N/A)* | *(Misturado em SQL / Other)* | *(N/A)* | *(N/A)* | Faixa USD: `Including bonus, what is your annual compensation in USD?` | `What Country or Region do you live in?` | `Which of the following best describes your occupation?` / *(EdLevel N/A)* / `How many years of IT/Programming experience...` *(bug Excel)* |
| **2013** | 9.742 | *Wide* cols `[56..69]` (usadas) / `[70..80]` (*excited about*) | *(Misturado nos blocos wide: SQL, Redis, MongoDB)* | *(Misturado: jQuery, Node.js, PhoneGap)* | *(Misturado: WinRT)* | Faixa USD: `Including bonus, what is your annual compensation in USD?` | `What Country or Region do you live in?` | `Which of the following best describes your occupation?` / *(EdLevel N/A)* / `How many years of IT/Programming experience...` *(bug Excel `2/5/2013`)* |
| **2014** | 7.643 | *Wide* cols `[42..53]` (usadas) / `[54..66]` (*excited about*) | *(Misturado: SQL, Redis, MongoDB)* | *(Misturado: Node.js, AngularJS, Hadoop, Cordova)* | *(Misturado: Arduino / Raspberry Pi)* | Faixa USD: `Including bonus, what is your annual compensation in USD?` | `What Country do you live in?` | `Which of the following best describes your occupation?` / *(EdLevel N/A)* / `How many years of IT/Programming experience...` *(bug Excel `2/5/2014`)* |
| **2015** | 26.086 | *Wide* cols `[8..50]` (`Current Lang & Tech: *`) / `[51..93]` (`Future Lang & Tech: *`) | *(Misturado no bloco wide: SQL Server, MongoDB, Redis, Cassandra)* | *(Misturado: AngularJS, Node.js, Spark, Hadoop, Cordova)* | *(Misturado: Cloud (AWS, GAE, Azure...), Android, iOS)* | `Compensation` (faixa USD) + **`Compensation: midpoint`** (numérico USD) | `Country` *(linha 2)* | `Occupation` / *Wide* cols `[94..104]` (`Training & Education: *`) / `Years IT / Programming Experience` |
| **2016** | 56.030 | `tech_do` / `tech_want` *(multivalorado `;`, categorias misturadas)* | *(Misturado em `tech_do` / `tech_want`)* | *(Misturado em `tech_do` / `tech_want`)* | *(Misturado em `tech_do` / `tech_want`)* | `salary_range` (faixa USD) + **`salary_midpoint`** (numérico USD) | `country`, `un_subregion`, `so_region` | `occupation`, `occupation_group` / `education` / `experience_range`, `experience_midpoint` |
| **2017** | 51.392 | `HaveWorkedLanguage` / `WantWorkLanguage` | `HaveWorkedDatabase` / `WantWorkDatabase` | `HaveWorkedFramework` / `WantWorkFramework` | `HaveWorkedPlatform` / `WantWorkPlatform` | **`Salary`** (USD numérico; 28,6% fill; notação `13e4`) + `Currency` | `Country` | `DeveloperType`, `WebDeveloperType` / `FormalEducation` / `YearsProgram`, `YearsCodedJob` |
| **2018** | 98.855 | `LanguageWorkedWith` / `LanguageDesireNextYear` | `DatabaseWorkedWith` / `DatabaseDesireNextYear` | `FrameworkWorkedWith` / `FrameworkDesireNextYear` | `PlatformWorkedWith` / `PlatformDesireNextYear` | **`ConvertedSalary`** (USD/ano) + `Salary` + `Currency`/`CurrencySymbol` + `SalaryType` | `Country` | `DevType` / `FormalEducation` / `YearsCoding`, `YearsCodingProf` |
| **2019** | 88.883 | `LanguageWorkedWith` / `LanguageDesireNextYear` | `DatabaseWorkedWith` / `DatabaseDesireNextYear` | `WebFrameWorkedWith` / `WebFrameDesireNextYear` + `MiscTech*` | `PlatformWorkedWith` / `PlatformDesireNextYear` | **`ConvertedComp`** (USD/ano) + `CompTotal` + `CurrencySymbol` + `CompFreq` | `Country` | `DevType` / `EdLevel` / `YearsCode`, `YearsCodePro` |
| **2020** | 64.461 | `LanguageWorkedWith` / `LanguageDesireNextYear` | `DatabaseWorkedWith` / `DatabaseDesireNextYear` | `WebframeWorkedWith` / `WebframeDesireNextYear` *(f minúsculo)* + `MiscTech*` | `PlatformWorkedWith` / `PlatformDesireNextYear` | **`ConvertedComp`** (USD/ano) + `CompTotal` + `CurrencySymbol` + `CompFreq` | `Country` | `DevType` / `EdLevel` / `YearsCode`, `YearsCodePro` |
| **2021** | 83.439 | `LanguageHaveWorkedWith` / `LanguageWantToWorkWith` | `DatabaseHaveWorkedWith` / `DatabaseWantToWorkWith` | `WebframeHaveWorkedWith` / `WebframeWantToWorkWith` + `MiscTech*` | `Platform*` + `ToolsTech*` | **`ConvertedCompYearly`** (USD/ano) + `CompTotal` + `Currency` + `CompFreq` | `Country` | `DevType` / `EdLevel` / `YearsCode`, `YearsCodePro` |
| **2022** | 73.268 | `LanguageHaveWorkedWith` / `LanguageWantToWorkWith` | `DatabaseHaveWorkedWith` / `DatabaseWantToWorkWith` | `WebframeHaveWorkedWith` / `WebframeWantToWorkWith` + `MiscTech*` | `Platform*` + `ToolsTech*` | **`ConvertedCompYearly`** (USD/ano) + `CompTotal` + `Currency` + `CompFreq` | `Country` | `DevType` / `EdLevel` / `YearsCode`, `YearsCodePro`, `WorkExp` |
| **2023** | 89.184 | `LanguageHaveWorkedWith` / `LanguageWantToWorkWith` | `DatabaseHaveWorkedWith` / `DatabaseWantToWorkWith` | `WebframeHaveWorkedWith` / `WebframeWantToWorkWith` + `MiscTech*` | `Platform*` + `ToolsTech*` | **`ConvertedCompYearly`** (USD/ano) + `CompTotal` *(anual)* + `Currency` *(sem `CompFreq`)* | `Country` | `DevType` / `EdLevel` / `YearsCode`, `YearsCodePro`, `WorkExp` |
| **2024** | 65.437 | `LanguageHaveWorkedWith` / `LanguageWantToWorkWith` / `LanguageAdmired` | `DatabaseHaveWorkedWith` / `DatabaseWantToWorkWith` / `DatabaseAdmired` | `Webframe*` + `MiscTech*` *(todos com `Admired`)* | `Platform*` + `ToolsTech*` + `Embedded*` | **`ConvertedCompYearly`** (USD/ano) + `CompTotal` *(anual)* + `Currency` | `Country` | `DevType` / `EdLevel` / `YearsCode`, `YearsCodePro`, `WorkExp` |
| **2025** | 49.191 | `LanguageHaveWorkedWith` / `LanguageWantToWorkWith` / `LanguageAdmired` | `DatabaseHaveWorkedWith` / `DatabaseWantToWorkWith` / `DatabaseAdmired` | `Webframe*` *(sem `MiscTech*`)* | `Platform*` *(absorveu `ToolsTech*`)* + `AIModels*` | **`ConvertedCompYearly`** (USD/ano) + `CompTotal` *(anual)* + `Currency` | `Country` | `DevType` / `EdLevel` / `YearsCode`, `WorkExp` *(sem `YearsCodePro`)* |

---

### 2.2. GH Archive (`dados/raw/github/AAAA-MM-15-14.json`)

A inspeção amostral (15.000 eventos/arquivo em 25 meses estratégicos + varredura das fronteiras mensais de 2011–2012 e 2025) revelou **quatro eras estruturais distintas** (e não apenas três):

| Era | Período Exato | Chaves Top-Level | Objeto Repositório | Objeto Ator (`actor`) | Onde existe `language`? |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **Era 1A (Legado Inicial)** | `2011-02` a `2011-09` | `id`, `type`, `actor`, `repo`, `payload`, `public`, `created_at`, `org` | `repo` (`id`, `name`, `url` — **sem `language`**) | Objeto (`id`, `login`, `url`, `avatar_url`) | **Ausente (0%) em todos os eventos.** |
| **Era 1B (Transição 2011/12)** | `2011-10` a `2012-02` | `id`, `type`, `actor`, `repo`, `payload`, `public`, `created_at`, `org` | `repo` (`id`, `name`, `url` — **sem `language`**) | Objeto (`id`, `login`, ...) | `PullRequestEvent` (`payload.pull_request.base.repo.language` ~88–96%) e `ForkEvent` (`payload.forkee.language` ~84–95%). |
| **Era 2 (Schema Enriquecido)** | `2012-03` a `2014-12` | `type`, **`repository`**, `created_at`, **`actor_attributes`**, `actor`, `public`, `payload`, **`url`** *(sem `id`!)* | **`repository`** (objeto rico: `name`, `owner`, `language`, `watchers`, `forks`, `size`, `description`) | `actor` é **string** (login) + objeto `actor_attributes` | **`repository.language` presente em ~83–98% de quase todos os eventos** (`PushEvent`, `WatchEvent`, `ForkEvent`, `PullRequestEvent`, `IssuesEvent`, `ReleaseEvent`; ~45% em `CreateEvent`). |
| **Era 3 (API v3 Padrão)** | `2015-01` a `2025-09` | `id`, `type`, `actor`, **`repo`**, `payload`, `public`, `created_at`, `org` | `repo` enxuto (`id`, `name`, `url` — **sem `language`**) | Objeto (`id`, `login`, `display_login`, `url`) | **Apenas `PullRequestEvent`** (`payload.pull_request.base.repo.language` e `head.repo.language`: **87–94%**). Em `ForkEvent`, `payload.forkee.language` cai de 16% (2015) para **0%** (2017–2025-09). `PushEvent`, `WatchEvent`, `CreateEvent`, `IssuesEvent`: **0%**. |
| **Era 4 (Payload Slimming Out/2025)** | `2025-10` a `2025-12` | `id`, `type`, `actor`, `repo`, `payload`, `public`, `created_at`, `org` | `repo` enxuto (`id`, `name`, `url`) | Objeto (`id`, `login`, `display_login`, `url`) | **QUEBRA CRÍTICA:** GitHub enxugou `PullRequestEvent` (`base.repo`/`head.repo` agora só têm `id`, `url`, `name` — **`PR_lang = 0,0%`**) e `PushEvent` (removeu `commits` e `size`). Apenas `ForkEvent` ainda traz `payload.forkee.language` residual (3,6%–10,4%). |

#### Matriz Empírica de Presença de `language` (%) por Tipo de Evento

| Mês Amostrado | `PushEvent` | `WatchEvent` | `ForkEvent` | `PullRequestEvent` | `CreateEvent` | `IssuesEvent` | `ReleaseEvent` |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| `2011-02` / `2011-06` | 0,0% | 0,0% | 0,0% | 0,0% | 0,0% | 0,0% | N/A |
| `2011-12` | 0,0% | 0,0% | **94,9%** | **87,6%** | 0,0% | 0,0% | N/A |
| `2012-03` a `2014-12` | **83,3–92,3%** | **93,3–94,9%** | **79,3–97,2%** | **93,9–97,7%** | **42,8–48,1%** | **76,2–95,9%** | **95,0–100%** |
| `2015-01` a `2016-06` | 0,0% | 0,0% | 7,6–16,3% | **90,2–94,3%** | 0,0% | 0,0% | 0,0% |
| `2017-06` a `2025-09` | 0,0% | 0,0% | 0,0% | **87,0–92,9%** | 0,0% | 0,0% | 0,0% |
| `2025-10` a `2025-12` | 0,0% | 0,0% | 3,6–10,4% | **0,0%** | 0,0% | 0,0% | 0,0% |

#### Estratégia Recomendada para Extração Consistente de Tecnologia no GH Archive

Sem tratamento específico, contar eventos com `language IS NOT NULL` diretamente geraria **duas distorções catastróficas**: (i) uma falsa explosão de volume em 2012–2014 seguida de queda artificial em 2015 quando `PushEvent`/`WatchEvent` perdem `language`, e (ii) uma queda a zero em outubro de 2025.

Para garantir integridade analítica na série 2011–2025, o ETL deve adotar uma **estratégia em duas camadas**:
1. **Tabela de Lookup Histórico de Repositórios (`Repo_Language_Registry`):**
   - **Passo 1 (Passe de Descoberta):** Varrer os 179 arquivos construindo um dicionário persistente `(repo_id, repo_name_lower) -> language` a partir de todas as fontes internas onde `language` aparece: `repository.language` (2012–2014), `payload.pull_request.base.repo.language` / `head.repo.language` (2011-10 a 2025-09) e `payload.forkee.language` (2011-10 a 2016 e 2025-10..12).
   - **Passo 2 (Propagação Retroativa e Prospectiva):** Ao processar os eventos (`PushEvent`, `WatchEvent`, `ForkEvent`, `PullRequestEvent`, `CreateEvent`, `IssuesEvent`), fazer *lookup* da linguagem via `repo_id` (ou `repo_name` para Era 2, onde `repo.id` não existe e é composto por `repository.owner + "/" + repository.name`). Isso recupera automaticamente a linguagem de repositórios ativos em `2011-02..2011-09`, em `Push/Watch/Issues` de `2015..2025`, e em parte dos repositórios recorrentes de `2025-10..2025-12`.
2. **Controle Metodológico de Viés e Enriquecimento Opcional:**
   - **Métrica de Série Pura (Sem Viés de Cobertura):** Para comparações percentuais puras (*market share* de linguagens no GitHub de `2011-10` a `2025-09`), usar **`PullRequestEvent`** como indicador-âncora, pois mantém cobertura estável (~90%) durante 14 anos ininterruptos.
   - **Cobertura de `2025-10` a `2025-12`:** Para os repositórios novos de Out–Dez/2025 ausentes no `Repo_Language_Registry`, recomenda-se ou (a) enriquecer os *top-N* repositórios por volume de eventos via GitHub GraphQL API (lotes de 100 repositórios por chamada), ou (b) sinalizar via flag `cobertura_linguagem_parcial` no DW e truncar a série de `PullRequestEvent` puro em `2025-09`, mantendo `2025-10..12` enriquecidos apenas para o subconjunto resolvido.
   - **Normalização de `actor` e `repo` entre Eras:**
     - `repo_full_name`: `repo.name` (Eras 1, 3, 4) ou `f"{repository.owner}/{repository.name}"` (Era 2).
     - `actor_login`: `actor.login` (Eras 1, 3, 4) ou `actor` string (Era 2).
     - **Filtro de Bots:** Identificar e flaggar `is_bot` quando `actor_login` termina em `[bot]` (ex.: `dependabot[bot]`, `github-actions[bot]`, `swa-runner-app[bot]`) para evitar inflação artificial de `PushEvent` e `PullRequestEvent` a partir de 2019.

---

### 2.3. Stack Exchange Data Explorer (`dados/raw/QueryResults-SEDE.csv`)

O arquivo possui **44.741 linhas** e **15 colunas**, cobrindo **exatamente os 180 meses** de `2011-01` a `2025-12`, **100% restritos ao dia 15 às 14h UTC** (espelho temporal perfeito do GH Archive).

| Coluna | Tipo Inferido | Nulos (%) | Distintos | Min / Max (ou Amostra) | Observações Técnicas |
| :--- | :--- | :---: | :---: | :--- | :--- |
| `post_id` | `INTEGER` | 0,00% | 44.741 | `4699949` / `79847773` | Chave primária natural (100% única). |
| `post_type_id` | `INTEGER` | 0,00% | 1 | `1` / `1` | Constante (`1` = Pergunta). Zero variância. |
| `raw_creation_date` | `DATETIME` | 0,00% | 42.898 | `2011-01-15 14:00:28` / `2025-12-15 14:54:17` | 100% dia 15, hora 14 UTC. Base para `Dim_Tempo`. |
| `raw_closed_date` | `DATETIME` | 95,43% | 2.043 | `2011-01-15 14:38:09` / `2026-10-12 19:57:10` | Preenchido apenas se fechada (~4,57% taxa de fechamento). Pode ocorrer anos após a criação. |
| `score` | `INTEGER` | 0,00% | 185 | `-31` / `1252` (média `2,87`, med. `1`) | Qualidade/relevância percebida da pergunta. |
| `view_count` | `INTEGER` | 0,00% | 7.872 | `8` / `3.113.677` | Atenção: métrica cumulativa (perguntas de 2011 acumulam muito mais views que de 2025 — normalizar por idade do post!). |
| `answer_count` | `INTEGER` | 0,00% | 31 | `0` / `51` | Permite calcular taxa de perguntas sem resposta (`answer_count = 0`). |
| `comment_count` | `INTEGER` | 0,00% | 30 | `0` / `33` | Proxy de ambiguidade ou discussão técnica. |
| `favorite_count` | `EMPTY` | **100,00%** | 0 | `NULL` | Descontinuado pelo Stack Overflow (substituído por Bookmarks). **Descartar.** |
| `owner_user_id` | `INTEGER` | 2,08% | 41.509 | `169` / `32056650` | Nulo apenas quando a conta do autor foi deletada. |
| `owner_display_name` | `STRING` | **97,85%** | 913 | Nomes legados | Só existe para contas deletadas. **Descartar.** |
| `raw_tags_string` | `STRING` | 0,00% | 33.713 | `<jquery><css>`, `<sql><mysql><wordpress>` | 100% no formato `<tag1><tag2>...` (0 erros de parse). Média **2,98 tags/post** (máx. 5). |
| `accepted_answer_id` | `INTEGER` | 48,91% | 22.857 | `4699988` / `79833830` | **51,09%** das perguntas possuem resposta aceita. |
| `accepted_answer_creation_date` | `DATETIME` | 48,91% | 22.707 | `2011-01-15 14:08:03` / `2025-11-30 10:55:48` | Zero diffs negativos vs. `raw_creation_date`. **Mediana = 38,38 min** (P25 = 10,1 min; P75 = 415,7 min; média = 18.852 min devido a outliers). |
| `accepted_answer_score` | `INTEGER` | 48,91% | 190 | `-20` / `3017` | Qualidade da solução aceita. |

**Padrão de Nomenclatura das Tags e Alertas Analíticos do SEDE:**
- **14.242 tags individuais distintas**, **100% em minúsculas (`lowercase`)**, usando hífens para espaços (`sql-server`, `ruby-on-rails`, `oracle-database`) e preservando caracteres especiais (`c#`, `c++`, `node.js`, `asp.net`, `.net`).
- **Ruído Semântico:** Entre o Top 50 há tags de **conceitos genéricos** (`arrays`, `json`, `regex`, `string`, `database`, `ajax`) e **tags versionadas** (`python-3.x`, `angularjs`). Na explosão (*unnest*) para `Dim_Tecnologia`, deve-se aplicar um dicionário de mapeamento controlado e **deduplicar por `(post_id, sk_tecnologia)`** para que um post com `<python><python-3.x>` não conte duas vezes para Python.
- **Efeito Pós-LLMs (2023–2025):** O volume anual na amostra cai de **4.458 (2016)** e **3.576 (2020)** para **1.433 (2023)**, **828 (2024)** e **202 (2025)**. Por isso, qualquer análise longitudinal no SEDE deve priorizar **participação relativa (`% das perguntas do mês`)** e **taxas/medianas** (taxa de resolução, mediana do tempo de resposta), e não apenas volume bruto.

---

## 3. Seleção de Colunas para a Camada *Silver/Trusted*

### 3.1. Stack Overflow Developer Survey (SODS)

| Classificação | Colunas (Nomes Canônicos na Silver) | Valor Analítico / Perguntas de Negócio |
| :--- | :--- | :--- |
| **Manter (Core)** | `ano_pesquisa`, `respondent_id` (sintético por ano), `pais`, `dev_type`, `ed_level`, `anos_experiencia_codigo`, `anos_experiencia_pro`, `salario_anual_usd`, `moeda_original`, `faixa_etaria`, `porte_empresa`, `modalidade_emprego` | Permite segmentar **valorização salarial (mediana USD)** por tecnologia, país, senioridade e papel profissional, controlando viés geográfico e de experiência. |
| **Manter (Tecnologias — Normalizadas em tabela ponte/longa)** | `tecnologia_nome_raw`, `categoria_tech` (`Language`, `Database`, `Webframe`, `Platform`, `MiscTech`, `ToolsTech`, `AIModels`), `tipo_relacao` (`WorkedWith`, `WantToWorkWith`, `Admired`) | Mede **adoção declarada**, **intenção futura (desejo)** e **taxa de retenção/admiração** (`Admired / WorkedWith`), essenciais para detectar tecnologias emergentes vs. legadas. |
| **Manter (Contexto 2023–2025)** | `usa_ia` (`AISelect`), `sentimento_ia` (`AISent`) | Explica a migração de comportamento nos anos recentes (cruzamento com queda no SEDE). |
| **Descartar** | Perguntas de humor/cultura pontuais (`Tabs or Spaces`, `star_wars_vs_star_trek`, `dogs_vs_cats`, `aliens`, `caffeinated beverages`), blocos de publicidade/anúncios (`agree_adblocker`, `What advertisers do you remember...`, 2011–2018), compras de eletrônicos pessoais (`iPhone`, `Wii`, `PS3`, `Kindle`, 2011–2014), texto livre de baixíssimo preenchimento (`*Entry`, `*_TEXT` com <10% fill), colunas 100% nulas (`VCHostingPersonal use` em 2022) e `CompTotal` sem conversão quando `ConvertedCompYearly` já existe. | Eliminam mais de **75% da largura** dos arquivos (reduzindo de 172–222 colunas para ~18 atributos canônicos), removendo ruído, alta nulidade e zero comparabilidade histórica. |

### 3.2. GH Archive

| Classificação | Colunas (Nomes Canônicos na Silver) | Valor Analítico / Perguntas de Negócio |
| :--- | :--- | :--- |
| **Manter (Core)** | `event_id` (ou hash sintético na Era 2), `created_at_utc` (`ano_mes`), `event_type`, `repo_id`, `repo_full_name`, `actor_login`, `is_bot`, `org_login`, `language_raw`, `language_source` (`direct_repo`, `pr_payload`, `forkee_payload`, `lookup_registry`) | Mede **intensidade de desenvolvimento ativo** (`PushEvent`, `PullRequestEvent`), **interesse/adoção comunitária** (`WatchEvent`/stars, `ForkEvent`), **nascimento de novos projetos** (`CreateEvent`) e **manutenção/problemas** (`IssuesEvent`, `ReleaseEvent`). |
| **Manter (Métricas de Payload)** | `pr_action` (`opened`/`closed`), `pr_merged` (booleano, quando disponível até 2025-09), `ref_type` (`repository`/`branch`/`tag` em `CreateEvent`), `issue_action` (`opened`/`closed`) | Diferencia criação de **novos repositórios** (`ref_type='repository'`) de simples criação de branches; mede taxa de fechamento/merge. |
| **Descartar** | `actor.avatar_url`, `actor.gravatar_id`, `actor.url`, `repo.url`, `payload.commits[].message` / `author.email` (enormes em volume e removidos em Out/2025), `payload.issue.body`, `payload.comment.body`, `payload.pull_request.body`, `payload.pull_request._links`, `actor_attributes` detalhados (2012–2014). | Reduz em **>95% o tamanho em disco** (de ~58 GB de JSON bruto para poucas centenas de MB em Parquet/tabelas agregadas), eliminando texto não estruturado, PII (e-mails de commit) e metadados de UI. |

### 3.3. Stack Exchange Data Explorer (SEDE)

| Classificação | Colunas (Nomes Canônicos na Silver) | Valor Analítico / Perguntas de Negócio |
| :--- | :--- | :--- |
| **Manter (Core)** | `post_id`, `creation_date_utc` (`ano_mes`), `score`, `view_count`, `answer_count`, `comment_count`, `is_closed` (derivado de `raw_closed_date IS NOT NULL`), `has_accepted_answer` (derivado de `accepted_answer_id IS NOT NULL`), `tempo_resposta_aceita_min` (derivado de `accepted_answer_creation_date - raw_creation_date`), `accepted_answer_score`, `owner_user_id` | Mede **volume de dúvidas/atrito técnico**, **taxa de resolução** (`has_accepted_answer`), **velocidade de suporte da comunidade** (mediana de `tempo_resposta_aceita_min`), **taxa de abandono** (`answer_count = 0`) e **qualidade/relevância** (`score`, `view_count` normalizado por idade). |
| **Manter (Explodida)** | `tag_raw` (extraída de `raw_tags_string` via regex `<([^>]+)>`, deduplicada após mapeamento canônico) | Chave de junção com `Dim_Tecnologia`. |
| **Descartar** | `favorite_count` (**100% nulo**), `owner_display_name` (**97,85% nulo**), `post_type_id` (constante = `1`), `accepted_answer_id` (após derivar flag `has_accepted_answer`). | Zero poder informativo ou redundantes após derivação de flags. |

---

## 4. Estratégias de Integração e Cruzamento entre as 3 Bases

### 4.1. Padronização da Chave de Tecnologia (`Dim_Tecnologia`)

O profiling revelou divergências sistemáticas entre as 3 fontes (e intra-fonte no SODS). A tabela abaixo documenta os **casos reais encontrados** e a regra de normalização canônica:

| Tecnologia Canônica (`nome_canonico`) | Categoria (`tipo_tecnologia`) | GH Archive (`language`) | SEDE (`tag`) | SODS (2011–2025) | Regra de Tratamento no ETL |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **Shell / Bash** | Linguagem | `Shell` | `bash`, `shell`, `sh`, `zsh` | `Bash/Shell` (2018, 21–22), `Bash/Shell/PowerShell` (2019–20), `Bash/Shell (all shells)` (2023–25) | Mapear variantes de Shell/Bash para `Shell / Bash`. Em 2019–2020 (SODS), desdobrar `Bash/Shell/PowerShell` com flag de fusão ou mapear para `Shell / Bash` + `PowerShell` (documentando a quebra). |
| **HTML** / **CSS** | Linguagem / Markup | `HTML`, `CSS` *(separados)* | `html`, `html5`, `css`, `css3` *(separados)* | `CSS` (2011–12), `HTML5` (2012), `HTML` e `CSS` (2018), **`HTML/CSS` fundidos** (2019–25) | Manter `HTML` e `CSS` separados na `Dim_Tecnologia` (para preservar fidelidade no GitHub/SEDE) e, no SODS 2019–2025, **expandir `HTML/CSS`** em duas entradas (`HTML` e `CSS`) ou criar um nó-pai `HTML/CSS` em hierarquia para análises cross-base. |
| **Python** | Linguagem | `Python` *(e `Jupyter Notebook` separado)* | `python`, `python-3.x`, `python-2.7` | `Python`, `MicroPython` (2024–25) | Mapear `python`, `python-3.x`, `python-2.7` -> `Python` e aplicar `DISTINCT (post_id, sk_tecnologia)` para evitar dupla contagem. Manter `Jupyter Notebook` como ferramenta/ecossistema associado. |
| **C#** | Linguagem | `C#` | `c#` | `C#` | Case-folding + lookup exato (`c#` -> `C#`). |
| **C++** | Linguagem | `C++` | `c++`, `c++11` | `C++`, `C++11` (2013–15) | Unificar `C++11` -> `C++` com deduplicação por respondente/post. |
| **Visual Basic .NET** | Linguagem | `Visual Basic`, `Visual Basic .NET` | `vb.net`, `visual-basic` | `Visual Basic` (2015–16), `VB.NET` (2017–18), `Visual Basic (.Net)` (2023–25) | Unificar em `Visual Basic .NET` (mantendo `VBA` separado). |
| **React** | Framework Web | *(N/A — repos JS/TS)* | `reactjs`, `react-hooks` | `ReactJS` (2016), `React` (2017–18, 23–25), `React.js` (2019–22) | Unificar todas as variantes em `React` (mantendo `React Native` separado). |
| **Vue.js** | Framework Web | `Vue` | `vue.js`, `vuejs2`, `vuejs3` | `Vue.js` | Unificar em `Vue.js`. |
| **Node.js** | Runtime / Web | *(N/A — repos JS/TS)* | `node.js` | `Node.js` *(migra entre `tech_do`, `Framework`, `MiscTech`, `Language` em 2021 e `Webframe` em 2022–25)* | Classificar consistentemente na `Dim_Tecnologia` (ex.: `Runtime / Web`), ignorando a mudança de coluna de origem no SODS. |
| **ASP.NET Core** | Framework Web | *(N/A)* | `asp.net-core` | `ASP.NET Core`, `'ASP.NET Core '` *(trailing space 2022)*, `ASP.NET CORE` (2023–24) | Aplicar `.strip()` + case-folding antes do lookup -> `ASP.NET Core`. |
| **Microsoft SQL Server** | Banco de Dados | *(N/A)* | `sql-server` | `SQL Server` (2015–18), `Microsoft SQL Server` (2020–25) | Unificar em `Microsoft SQL Server`. |
| **AWS** / **Google Cloud** | Plataforma Cloud | *(N/A)* | `amazon-web-services`, `google-cloud-platform` | `AWS` / `Amazon Web Services (AWS)`; `Google Cloud Platform` / `Google Cloud` | Unificar em `AWS` e `Google Cloud`. |
| **Outras Normalizações** | Linguagem | `Matlab`, `OCaml`, `Dockerfile`, `HCL` | `matlab`, `ocaml`, `docker`, `terraform` | `Matlab`/`MATLAB`, `Ocaml`/`OCaml`, `Cobol`/`COBOL`, `LISP`/`Lisp`, `Delphi/Object Pascal`/`Delphi`, `.NET (5+) ` | Pipeline canônico: `trim()` → `lowercase()` → tabela de sinônimos (`tech_synonyms.json` versionada em `etl/config/`) → atribuição de `sk_tecnologia` + hierarquia (`categoria`, `ecossistema_pai`). Tags genéricas do SEDE (`arrays`, `json`, `string`, `regex`) ficam fora do escopo ou marcadas como `is_tecnologia_alvo = FALSE`. |

> **Escopo de Interseção das 3 Bases:** Note que o GH Archive identifica primariamente **linguagens de programação/marcação** (e algumas ferramentas com extensão própria como `Vue`, `Dockerfile`, `HCL`/`Terraform`, `Jupyter Notebook`), enquanto SEDE e SODS cobrem também **bancos de dados, frameworks e cloud**. A `Dim_Tecnologia` deve conter o atributo booleano `disponivel_github` para que dashboards filtrem automaticamente o universo comparável nas análises tri-fonte (linguagens) sem perder a riqueza de frameworks/bancos/cloud nas análises bi-fonte (SEDE + SODS).

---

### 4.2. Alinhamento de Granularidade Temporal (`Dim_Tempo`)

O maior erro de modelagem em projetos com fontes de granularidades mistas (mensal vs. anual) é tentar forçar tudo em uma única tabela fato (replicando os dados anuais do Survey em 12 meses ou dividindo respondentes por 12), o que causa **fan-out, duplicação de somas e distorção de médias ponderadas**.

**Arquitetura Recomendada: Constelação de Fatos (*Galaxy Schema / Fact Constellation*)**

```mermaid
flowchart LR
    DT["Dim_Tempo<br/>(Grão: Mensal YYYY-MM<br/>Hierarquia: Ano → Trimestre → Mês)"]
    DTech["Dim_Tecnologia<br/>(Chave Canônica + Categoria +<br/>Ecossistema + flag disponivel_github)"]
    DGeo["Dim_Geografia<br/>(País + Região ONU/SO)"]
    DPerf["Dim_Perfil_Dev<br/>(Senioridade + Escolaridade + Papel)"]

    FGH["Fato_Atividade_GitHub<br/>Grão: Mês × Tecnologia × Tipo Evento × is_bot<br/>Métricas: qtd_eventos, repos_distintos, atores_distintos"]
    FSEDE["Fato_Interacao_SEDE<br/>Grão: Mês × Tecnologia<br/>Métricas: qtd_perguntas, taxa_resolucao,<br/>mediana_tempo_resposta_min, score_medio"]
    FSODS["Fato_Mercado_SODS<br/>Grão: Ano × Tecnologia × País × Perfil × Tipo Relação<br/>Métricas: qtd_respondentes, pct_adocao,<br/>mediana_salario_usd, p25/p75_salario_usd"]

    DT -->|ano_mes| FGH
    DT -->|ano_mes| FSEDE
    DT -.->|"ano (Bridge / Dim_Ano<br/>ou mês-âncora Maio)"| FSODS

    DTech --> FGH
    DTech --> FSEDE
    DTech --> FSODS
    DGeo --> FSODS
    DPerf --> FSODS
```

**Regras de Ouro para Junção Temporal no DW e no BI (Power BI / SQL):**
1. **Séries Mensais (GH Archive × SEDE):** Cruzam diretamente 1:1 pela chave `sk_tempo_mes` (`YYYYMM`), pois ambas foram extraídas exatamente na **mesma janela amostral (dia 15 às 14h UTC)**.
2. **Integração com a Série Anual (SODS):**
   - Criar uma visão/tabela de dimensão **`Dim_Ano`** (ou relacionamento no nível `ano` via *snowflake* `Dim_Tempo -> Dim_Ano`), conectando `Fato_Mercado_SODS` ao grão **anual**.
   - Em análises que cruzam as 3 bases (ex.: salário anual do SODS vs. atividade do GitHub e dúvidas do SEDE), **agregar o GH Archive e o SEDE para o nível anual** (soma ou média mensal do ano) antes de cruzar com o SODS — garantindo consistência matemática absoluta em somas, medianas e proporções.
   - Nunca somar `qtd_respondentes` ou `mediana_salario_usd` ao longo de múltiplos meses; no Power BI/DAX, proteger medidas do SODS para operarem no contexto de `Dim_Ano[ano]`.

---

### 4.3. Cruzamentos Analíticos de Alto Valor (KPIs Tri-Fonte)

A combinação inédita das três bases permite construir indicadores compostos que nenhuma fonte isolada conseguiria responder:

1. **Índice de Hype vs. Adoção Real (*Hype-to-Reality Index*)**
   - **Fontes:** SODS (`WantToWorkWith` / `WorkedWith`) + GH Archive (`WatchEvent` + `ForkEvent` vs. `PushEvent` + `PullRequestEvent`) + SEDE (`share % de perguntas`).
   - **Lógica:** Compara sinais de **entusiasmo/aspiração** (*% de desejo na Survey* + *taxa de stars/forks no GitHub*) contra sinais de **uso produtivo consolidado** (*% de uso profissional na Survey* + *share de Pull Requests/Pushes no GitHub*).
   - **Valor de Negócio:** Identifica tecnologias em fase de bolha/hype (ex.: alto desejo e muitas stars, mas poucos PRs produtivos) vs. tecnologias silenciosas e dominantes em produção (ex.: SQL, C#, Java).

2. **Índice de Atrito Técnico e Maturidade (*Developer Friction Index*)**
   - **Fontes:** GH Archive (`PullRequestEvent` / `PushEvent` / `repos_distintos`) + SEDE (`qtd_perguntas`, `mediana_tempo_resposta_aceita_min`, `taxa_sem_resposta`).
   - **Lógica:** $\text{Atrito Relativo} = \frac{\text{Share \% de Perguntas no SEDE}}{\text{Share \% de Pull Requests no GitHub}}$, combinado com a **mediana do tempo até resposta aceita** e a **taxa de perguntas sem resposta**.
   - **Valor de Negócio:** Revela quais tecnologias geram mais dor de cabeça por unidade de código produzido (alta complexidade ou documentação deficiente) e se a comunidade responde rápido (ecossistema maduro) ou deixa dúvidas abertas (ecossistema imaturo ou em declínio).

3. **Prêmio Salarial por Escassez (*Scarcity & Wage Premium*)**
   - **Fontes:** SODS (`mediana_salario_usd` controlada por país/experiência e `% adoção`) + GH Archive (`share % de atividade open-source`) + SEDE (`share % de demanda por suporte`).
   - **Lógica:** Cruza a **mediana salarial ajustada** da Survey contra o **tamanho da oferta de desenvolvedores** (adoção na Survey + volume de atores distintos no GitHub).
   - **Valor de Negócio:** Distingue tecnologias bem pagas por **escassez estrutural de especialistas em nichos críticos** (ex.: Rust, Go, Scala, Erlang/Elixir, COBOL) de tecnologias de massa com salários comprimidos pela alta oferta de mão de obra (ex.: PHP, HTML/CSS).

4. **Radar de Ciclo de Vida e Obsolescência (*Tech Lifecycle & Obsolescence Radar*)**
   - **Fontes:** GH Archive (tendência YoY de `CreateEvent` de novos repositórios e `PullRequestEvent`) + SEDE (tendência YoY de *share* de perguntas) + SODS (`Taxa de Admiração = Admired / WorkedWith` e `WantToWorkWith / WorkedWith`).
   - **Lógica:** Classifica cada tecnologia em 4 quadrantes ao longo de 2011–2025: **Emergente** (alta admiração + crescimento de novos repos no GitHub), **Consolidada** (alto volume estável nas 3 bases), **Legada em Manutenção** (uso alto na Survey e manutenção no GitHub, mas baixa admiração e queda em novos repos — ex.: jQuery, PHP legado, Objective-C, VBA) e **Obsoleta** (queda sincronizada nas 3 bases — ex.: CoffeeScript, Perl, AngularJS).

5. **Termômetro de Desintermediação por IA (2022–2025) (*AI Shift Index*)**
   - **Fontes:** SEDE (queda de volume de perguntas 2022→2025 por tecnologia) + GH Archive (manutenção ou crescimento de atividade de código no mesmo período) + SODS (`AISelect`, `AISent`, `AIModelsHaveWorkedWith` em 2023–2025).
   - **Lógica:** Contrasta a **retração de perguntas no Stack Overflow (-95,5% na amostra total entre 2016 e 2025)** com a **estabilidade/expansão da atividade de código no GitHub** e a **taxa de adoção de ferramentas de IA na Survey** por tecnologia.
   - **Valor de Negócio:** Demonstra empiricamente quais ecossistemas (ex.: Python, JavaScript/TypeScript) tiveram suas dúvidas triviais mais rapidamente absorvidas por LLMs, e quais nichos de baixo volume de treinamento ainda dependem de fóruns humanos.

---

## 5. Resumo de Riscos de ETL e Checklist Pré-Implementação

Antes de escrever os scripts definitivos de transformação e carga no Data Warehouse, o pipeline deverá contemplar obrigatoriamente:

- [ ] **Parser multi-era no GH Archive:** Tratar as 4 eras (`2011-02..09`, `2011-10..2012-02`, `2012-03..2014-12`, `2015-01..2025-09`, `2025-10..12`), construir o `Repo_Language_Registry` em passe prévio e flaggar bots (`[bot]`).
- [ ] **Tratamento de `2011-01` ausente no GH Archive:** Documentar e exibir lacuna explícita no BI (não interpolar com zero).
- [ ] **Leitor adaptativo do SODS:** Configurar `csv.field_size_limit(10 * 1024 * 1024)`, tratar cabeçalho duplo + *unpivot* de colunas *wide* em 2011–2015, reverter o bug de datas do Excel em experiência (2011–2014), normalizar notação científica em salário (2017) e remover outliers absurdos de `ConvertedCompYearly` (ex.: winsorização ou filtro `< $1.000` e `> $1.000.000` USD/ano, usando **mediana** como métrica principal).
- [ ] **Deduplicação pós-mapeamento:** Tanto no SEDE (`<python><python-3.x>`) quanto no SODS (`C++` + `C++11`), aplicar `DISTINCT` por entidade (`post_id` ou `respondent_id`) após mapear para `sk_tecnologia`.
- [ ] **Arquivo externo de governança semântica:** Versionar `etl/config/tech_synonyms.json` e `etl/config/sods_schema_map.json` para que o mapeamento De/Para seja auditável e extensível sem alterar código.
