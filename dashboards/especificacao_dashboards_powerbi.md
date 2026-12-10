# Especificação dos Dashboards — Power BI (Etapa 3)

Este documento detalha o projeto visual, analítico e interativo dos **6 dashboards** construídos no **Power BI Desktop** sobre o Data Warehouse PostgreSQL (`dw_tecnologias`), superando o mínimo de 5 painéis exigido na **Etapa 3** da disciplina **COM11075 – Tópicos Especiais em BD II (UFES)**.

- **Arquivo entregue:** `dashboards/evolucao_tecnologias_bi.pbix` (**28,5 MB**, modo *Importação*, 100% offline)
- **Fonte de dados:** PostgreSQL `127.0.0.1:5432/dw_tecnologias` (modo **Importação** para performance instantânea e portabilidade na apresentação)
- **Camada SQL de apoio:** [`data_warehouse/views_bi.sql`](../data_warehouse/views_bi.sql)
- **Biblioteca DAX / TMDL:** [`data_warehouse/dax_medidas.md`](../data_warehouse/dax_medidas.md) e [`data_warehouse/medidas_powerbi.tmdl`](../data_warehouse/medidas_powerbi.tmdl)

---

## Matriz de Cobertura dos Requisitos da Etapa 3

| Requisito Obrigatório (Enunciado) | Como é Atendido nos Dashboards |
| :--- | :--- |
| **Mínimo de 5 dashboards** | **6 páginas temáticas** integradas (5 analíticas + 1 dedicada à auditoria/volumetria de registros do DW) com navegação por botões/abas. |
| **Análise temporal** | Séries mensais (2011–2025, 180 meses) no Dashboard 1 e 3; séries anuais YoY nos Dashboards 1, 2 e 5. |
| **Comparação entre categorias** | Comparativo entre `Linguagem`, `Framework Web`, `Banco de Dados`, `Cloud / DevOps`, `Runtime / Web` e `Dados / Streaming`. |
| **Identificação de tendências** | Linhas de tendência, crescimento YoY de PRs/novos repos e contraste pré vs. pós-LLMs (Dashboard 5). |
| **Análise geográfica** | Mapa coroplético/bolhas por país (`dim_geografia[pais]`) com mediana salarial e adoção no Dashboard 4. |
| **Análise de indicadores (KPIs)** | Cartões de KPI, quadrantes de dispersão (Hype × Produção, Salário × Adoção, Atrito × Resolução) e tabelas classificatórias. |
| **Filtros e segmentações** | Segmentadores sincronizados de Ano/Período, Categoria, Tecnologia, `disponivel_github`, País e Perfil (`senioridade`, `escolaridade`, `dev_type`). |
| **Múltiplos níveis de agregação** | *Drill-down* nativo em **`Hierarquia Tempo`** (`Ano → Semestre → Trimestre → Mês`) e **`Hierarquia Tecnologia`** (`Categoria → Tecnologia`). |

---

## Dashboard 1 — Panorama Geral & Evolução Temporal (2011–2025)

- **Objetivo Analítico / Pergunta de Negócio:** *Como a atividade de desenvolvimento no GitHub, a demanda por suporte no Stack Overflow e a adoção declarada pelos desenvolvedores evoluíram de 2011 a 2025?*
- **Fontes/Views:** `dim_tempo`, `dim_tecnologia`, `fato_atividade_github`, `fato_interacao_sede`, `fato_mercado_sods`, `vw_mensal_gh_sede`.
- **Segmentadores (Slicers):**
  - Intervalo de `dim_tempo[ano]` (`2011`–`2025`)
  - `dim_tecnologia[categoria]`
  - `dim_tecnologia[nome_canonico]` (Top tecnologias / seleção múltipla)
  - `dim_tecnologia[disponivel_github]`
- **Cartões de KPI (topo):**
  1. `GH Eventos Humanos` (com subtítulo `GH % Eventos Bots`)
  2. `GH Pull Requests` (`GH Share % PRs`)
  3. `SEDE Perguntas` (`SEDE Taxa Resolucao %`)
  4. `SODS % Adocao` (no ano mais recente filtrado)
- **Visuais Principais:**
  1. **Gráfico de Linhas (com *drill-down* na `Hierarquia Tempo`):** Evolução do `GH Share % PRs` ao longo de 2011–2025 para as Top 8 linguagens (mostrando ascensão de Python/TypeScript/Go/Rust vs. estabilização/queda de PHP/Ruby/Objective-C).
  2. **Gráfico de Áreas Empilhadas (100% ou absoluto):** Participação de eventos humanos vs. bots (`is_bot`) ao longo dos anos — evidenciando a explosão de automação pós-2019.
  3. **Gráfico de Barras Agrupadas (com *drill-down* `Categoria → Tecnologia`):** Comparativo entre categorias tecnológicas em volume de perguntas SEDE e adoção média no SODS.
  4. **Tabela Resumo Executiva:** Tecnologia, Categoria, `GH Eventos Humanos`, `SEDE Perguntas`, `SODS % Adocao` e `SODS Salario Mediano USD` com formatação condicional em barras de dados.

---

## Dashboard 2 — Hype vs. Adoção Real (*Hype-to-Reality Index*)

- **Objetivo Analítico / Pergunta de Negócio:** *Quais tecnologias vivem um ciclo de hype/entusiasmo e quais possuem domínio efetivo em produção?*
- **Fontes/Views:** `vw_tri_fonte_anual`, `dim_tecnologia`, `fato_atividade_github`, `fato_mercado_sods`.
- **Segmentadores:** `ano` (padrão: `2024–2025`), `categoria`, `disponivel_github`.
- **Cartões de KPI:**
  1. Tecnologia com maior `SODS Razao Desejo vs Uso`
  2. Tecnologia com maior `SODS Taxa Admiracao %` (2024–2025)
  3. Média global de `GH Razao Interesse vs Producao`
- **Visuais Principais:**
  1. **Gráfico de Dispersão (*Scatter Plot* — Quadrante Hype × Produção):**
     - **Eixo X:** `SODS % Adocao` (uso produtivo real)
     - **Eixo Y:** `SODS Razao Desejo vs Uso` (ou `SODS Taxa Admiracao %`)
     - **Tamanho da Bolha:** `GH Eventos Producao` (ou `SODS Respondentes Uso`)
     - **Legenda:** `dim_tecnologia[categoria]`
     - **Linhas constantes:** mediana de X e `Y = 1,0` (dividindo os 4 quadrantes: *Hype/Emergente*, *Líder Admirada*, *Legada/Pragmática*, *Nicho*).
  2. **Gráfico de Barras Divergente / Agrupado:** `GH Eventos Interesse` (`Watch + Fork`) vs. `GH Eventos Producao` (`Push + PR`) para tecnologias disponíveis no GitHub.
  3. **Ranking Top 10 Desejo vs. Admiração:** Comparação lado a lado de `SODS % Adocao`, `SODS % Desejo` e `SODS Taxa Admiracao %`.
  4. **Série Temporal da Razão Desejo/Uso:** Evolução histórica do entusiasmo por tecnologias selecionadas (ex.: Rust, TypeScript, Go, Docker, Kubernetes).

---

## Dashboard 3 — Atrito Técnico & Maturidade do Ecossistema (*Developer Friction*)

- **Objetivo Analítico / Pergunta de Negócio:** *Quais tecnologias geram mais dúvidas por unidade de código produzido e qual é a velocidade/eficácia da comunidade para resolvê-las?*
- **Fontes/Views:** `vw_mensal_gh_sede`, `vw_tri_fonte_anual`, `fato_interacao_sede`, `fato_atividade_github`.
- **Segmentadores:** `ano`, `categoria`, `disponivel_github` (recomendado `TRUE` para o Índice de Atrito Relativo), `nome_canonico`.
- **Cartões de KPI:**
  1. `KPI Indice Atrito Relativo`
  2. `SEDE Taxa Resolucao %`
  3. `SEDE Taxa Sem Resposta %`
  4. `SEDE Mediana Tempo Resposta (min)`
- **Visuais Principais:**
  1. **Gráfico de Barras Horizontais (Ranking):** `KPI Indice Atrito Relativo` (`Share % SEDE / Share % PRs GitHub`) com linha de referência em `1,0`.
  2. **Gráfico de Dispersão (Maturidade de Suporte):**
     - **Eixo X:** `SEDE Mediana Tempo Resposta (min)` (velocidade da comunidade)
     - **Eixo Y:** `SEDE Taxa Resolucao %` (eficácia da resolução)
     - **Tamanho da Bolha:** `SEDE Perguntas`
     - **Legenda:** `dim_tecnologia[categoria]`
  3. **Gráfico de Linhas Combinado (Mensal com *drill-down*):** Evolução mensal de `SEDE Taxa Resolucao %` vs. `SEDE Taxa Sem Resposta %` (2011–2025).
  4. **Matriz de Diagnóstico por Tecnologia:** Tecnologia, `SEDE Perguntas`, `GH Share % PRs`, `SEDE Share % Perguntas`, `KPI Indice Atrito Relativo`, `SEDE Mediana Tempo Resposta (min)` e `SEDE Taxa Sem Resposta %`.

---

## Dashboard 4 — Mercado de Trabalho, Geografia & Prêmio Salarial

- **Objetivo Analítico / Pergunta de Negócio:** *Como varia a remuneração em USD por tecnologia, país e perfil profissional, e onde existe prêmio salarial por escassez?*
- **Fontes/Views:** `fato_mercado_sods`, `vw_mercado_geografia_sods`, `dim_geografia`, `dim_perfil_dev`, `dim_tecnologia`, `dim_tempo`.
- **Segmentadores:**
  - `dim_tempo[ano]`
  - `dim_tecnologia[categoria]` e `dim_tecnologia[nome_canonico]`
  - `dim_perfil_dev[senioridade]`
  - `dim_perfil_dev[escolaridade]`
  - `dim_perfil_dev[dev_type]`
- **Cartões de KPI:**
  1. `SODS Salario Mediano USD`
  2. `SODS Salario P25 USD` e `SODS Salario P75 USD` (ou `SODS Amplitude Salarial IQR`)
  3. `KPI Premio Salarial vs Mercado %`
  4. `SODS Respondentes Uso` (no recorte filtrado)
- **Visuais Principais:**
  1. **Mapa Coroplético / Bolhas (Análise Geográfica):**
     - **Localização:** `dim_geografia[pais]` (definir Categoria de Dados = *País/Região* no Power BI)
     - **Cor / Tamanho:** `SODS Salario Mediano USD` e `SODS Respondentes Uso` (dica de ferramenta com `P25`, `P75` e Top 3 tecnologias do país).
  2. **Gráfico de Dispersão — Prêmio Salarial por Escassez:**
     - **Eixo X:** `SODS % Adocao` (oferta de mão de obra)
     - **Eixo Y:** `SODS Salario Mediano USD` (valorização financeira)
     - **Tamanho:** `SODS Respondentes Uso`
     - Evidencia tecnologias de nicho com alto prêmio salarial (ex.: Erlang, Elixir, Clojure, Scala, Rust, Go) vs. tecnologias de massa.
  3. **Gráfico de Barras com Faixa Salarial (`P25`, `Mediana`, `P75`):** Top 15 tecnologias melhor remuneradas no recorte selecionado.
  4. **Gráfico de Colunas por Perfil Profissional:** `SODS Salario Mediano USD` segmentado por `dim_perfil_dev[senioridade]` (ex.: `0-1 years`, `2-5 years`, `6-10 years`, `11+ years`) e tabela por `dev_type`.

---

## Dashboard 5 — Ciclo de Vida Tecnológico & Efeito Pós-LLMs (2022–2025)

- **Objetivo Analítico / Pergunta de Negócio:** *Em que estágio do ciclo de vida está cada tecnologia e como a popularização de LLMs (ChatGPT/Copilot) transformou a relação entre dúvidas no Stack Overflow e código no GitHub?*
- **Fontes/Views:** `vw_efeito_pos_llms`, `vw_tri_fonte_anual`, `dim_tempo`, `dim_tecnologia`.
- **Segmentadores:** `dim_tecnologia[categoria]`, `vw_tri_fonte_anual[estagio_ciclo_vida]`, `dim_tecnologia[disponivel_github]`.
- **Cartões de KPI:**
  1. `KPI Variacao SEDE Pos-LLMs %` (retração média global pré vs. pós-IA)
  2. `KPI Variacao GH Pos-LLMs %` (resiliência da atividade de código no GitHub)
  3. Contagem de tecnologias em `Emergente / Alta Tração` vs. `Legada em Manutenção`
  4. `KPI GH Novos Repos YoY %`
- **Visuais Principais:**
  1. **Gráfico de Linhas de Eixo Duplo (2011–2025 com linha vertical em Nov/2022 — lançamento do ChatGPT):**
     - **Eixo Y1:** `SEDE Perguntas` (queda acentuada de 2022 → 2025)
     - **Eixo Y2:** `GH Eventos Humanos` (manutenção/crescimento da produção de código)
  2. **Gráfico de Barras Divergentes (`vw_efeito_pos_llms`):** Comparação direta entre `variacao_sede_pct` (negativa) e `variacao_gh_eventos_pct` por tecnologia — demonstrando empiricamente a desintermediação de dúvidas por LLMs.
  3. **Treemap ou Matriz de Ciclo de Vida (`vw_tri_fonte_anual`):** Agrupamento das tecnologias por `estagio_ciclo_vida` (`Emergente / Alta Tração`, `Consolidada em Expansão`, `Legada em Manutenção`, `Nicho Estável`, `Em Declínio / Nicho Legado`), com detalhamento de `gh_pr_yoy_pct`, `gh_novos_repos_yoy_pct` e `sods_adocao_yoy_pp`.
  4. **Tabela de Decisão Estratégica:** Consolidação final por tecnologia (Adoção Atual, Crescimento YoY, Salário Mediano USD, Atrito Relativo, Estágio do Ciclo de Vida) para apoiar recomendações de carreira e stack corporativa.

---

## Dashboard 6 — Auditoria & Volumetria do Data Warehouse (`6. Volumetria do DW`)

- **Objetivo Analítico / Pergunta de Negócio:** *Quantos registros das tabelas fato sustentam cada visão analítica, como esse volume se distribui por ano e categoria, e há conciliação exata com o PostgreSQL?*
- **Fontes/Medidas:** pasta `05 Volumetria DW` (`DW Total Registros Fatos`, `DW Registros Fato SODS`, `DW Registros Fato GitHub`, `DW Registros Fato SEDE`, `GH Eventos Total`, `SODS Total Interacoes Tech`) + `SODS Base Respondentes Ano` + `SEDE Perguntas`.
- **Segmentadores:** `public dim_tempo[ano]` (`2011`–`2025`), `public dim_tecnologia[categoria]` e `public dim_tecnologia[disponivel_github]`.
- **Cartões de KPI (topo — 5 cartões):**
  1. `DW Total Registros Fatos` (`4.212.848`)
  2. `DW Registros Fato SODS` (`4.164.519`)
  3. `DW Registros Fato GitHub` (`42.545`)
  4. `DW Registros Fato SEDE` (`5.784`)
  5. `SODS Base Respondentes Ano` (`872.667`)
- **Visuais Principais (todos com Rótulos de Dados / Totais ativados):**
  1. **Gráfico de Colunas Clusterizadas:** `DW Registros Fato SODS` por `ano`.
  2. **Gráfico de Colunas Empilhadas (com *drill-down* na `Hierarquia Tempo`):** `DW Registros Fato GitHub` + `DW Registros Fato SEDE` por período.
  3. **Gráfico de Barras Clusterizadas (com *drill-down* na `Hierarquia Tecnologia`):** `DW Total Registros Fatos` por `categoria` → `nome_canonico`.
  4. **Tabela de Auditoria com Totais Ativados:** Tecnologia, Categoria, `DW Total Registros Fatos` (com barras de dados), `DW Registros Fato SODS`, `DW Registros Fato GitHub`, `DW Registros Fato SEDE`, `GH Eventos Total` e `SEDE Perguntas` — conciliando no último dígito com `SELECT COUNT(*)` do PostgreSQL.
