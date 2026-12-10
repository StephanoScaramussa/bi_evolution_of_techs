# Roteiro de Apresentação — Etapa 3 (Business Intelligence e Dashboards)

- **Disciplina:** COM11075 – Tópicos Especiais em BD II (UFES)
- **Projeto:** Evolução e Valorização das Tecnologias no Desenvolvimento de Software (2011–2025)
- **Autores:** Pedro Alonso e Stephano Scaramussa
- **Ferramenta de BI:** Power BI Desktop — [`dashboards/evolucao_tecnologias_bi.pbix`](../dashboards/evolucao_tecnologias_bi.pbix) (**28,5 MB**, modo *Importação*, 100% navegável offline, **6 dashboards**)
- **Tempo sugerido de apresentação:** 12 a 15 minutos (demonstração ao vivo diretamente no Power BI)

---

## 0. Abertura — Arquitetura Final & Escala do Projeto (~2 min)

Antes de navegar pelos gráficos, contextualize rapidamente a arquitetura final entregue:

1. **Integração Tri-Fonte (15 anos — 2011 a 2025):**
   - **GH Archive** (mensal, dia 15 às 14h UTC): atividade real de código no GitHub.
   - **SEDE / Stack Overflow** (mensal, exatamente na mesma janela dia 15 às 14h UTC): dúvidas técnicas e maturidade de suporte.
   - **Stack Overflow Developer Survey — SODS** (anual, 2011–2025): adoção declarada, desejo, admiração, geografia, senioridade e salários em USD.
2. **Compressão e Engenharia de Dados:**
   - **56,65 GB brutos** → ETL modular em Python (57 tecnologias canônicas em `tech_synonyms.json`) → **PostgreSQL (`dw_tecnologias`)** em **Constelação de Fatos** (`180` meses, `57` tecnologias, `267` países, `6.947` perfis, `42.545` linhas GH, `5.784` linhas SEDE e **`4.164.519` células SODS** — **`4.212.848` registros totais nas fatos**) → **6 índices + 5 views SQL** (`views_bi.sql`) → **Power BI Desktop** com **39 medidas DAX** (versionadas em `medidas_powerbi.tmdl`) em apenas **28,5 MB** (compressão total de ~2.000×).
3. **Diferencial Arquitetural:**
   - Preservação das granularidades naturais (**mensal** em GH × SEDE e **anual** via âncora `YYYY01` no SODS), evitando *fan-out* (multiplicação 12×) e protegendo indicadores com a flag `disponivel_github`.

---

## 1. Dashboard 1 — `1. Panorama Temporal` (~2,5 min)

**Pergunta de negócio:** *Como evoluíram a atividade de código no GitHub, a demanda por suporte no Stack Overflow e a automação ao longo de 15 anos (2011–2025)?*

### O que destacar em cada elemento:
- **Cartões de KPI (topo):**
  - **`2,73 Mi`** eventos humanos no GitHub (`+479,7 mil` eventos de bots separados).
  - **`775,3 mil`** Pull Requests humanos (série âncora metodológica).
  - **`39,1 mil`** perguntas técnicas na amostra SEDE.
  - **`$74.616`** mediana salarial global ponderada em USD.
- **Gráfico 1 — Linhas: *Share % de Pull Requests (Top 8 Linguagens)*:**
  - **O que falar:** mostra a grande virada estrutural da década. Em **2015**, o pódio era **JavaScript (19,5%)**, **Python (13,7%)**, **Java (12,0%)**, **Ruby (9,9%)** e **PHP (9,8%)**. Em **2025**, **TypeScript assume a liderança absoluta (19,95%)**, seguido de **Python (14,70%)**, **JavaScript (12,70%)**, **HTML (10,74%)**, **Java (7,96%)** e **Go (5,18%)** — enquanto **Ruby** e **PHP** caem de forma consistente e saem do Top 8.
  - **Interação ao vivo:** clique no botão de **drill-down** (seta para baixo na `Hierarquia Tempo`) para descer de **Ano → Semestre → Trimestre → Mês**, comprovando múltiplos níveis de agregação.
- **Gráfico 2 — Colunas Empilhadas: *Atividade Humana vs. Automação (Bots) no GitHub*:**
  - **O que falar:** prova a utilidade da flag `is_bot` criada no ETL. Os bots saem de apenas **2,70% em 2018** para **10,66% em 2019**, **20,38% em 2020** e chegam a **24,62% em 2025** (quase **1 em cada 4 eventos públicos** no GitHub já é automatizado por `dependabot[bot]`, `github-actions[bot]`, etc.). Sem separar bots no DW, análises de produtividade humana ficariam severamente infladas.
- **Gráfico 3 — Barras: *Demanda de Dúvidas (SEDE) por Categoria*:**
  - **O que falar:** compara as 6 categorias (`Linguagem`, `Framework Web`, `Banco de Dados`, `Cloud / DevOps`, `Runtime / Web`, `Dados / Streaming`).
  - **Interação ao vivo:** faça **drill-down** em `Framework Web` ou `Banco de Dados` (`Hierarquia Tecnologia: Categoria → Tecnologia`) para mostrar o detalhamento por tecnologia.
- **Gráfico 4 — Tabela: *Resumo Executivo por Tecnologia*:**
  - **O que falar:** visão tabular consolidada com barras de dados cruzando as 3 fontes simultaneamente (GH Eventos Humanos, SEDE Perguntas, SODS % Adoção e Salário Mediano USD).

---

## 2. Dashboard 2 — `2. Hype vs. Adoção` (~2 min)

**Pergunta de negócio:** *Quais tecnologias vivem um ciclo de hype/entusiasmo e quais de fato dominam o uso em produção?*

*(Deixar o filtro de Ano em **`2024–2025`** — edições que introduziram a métrica oficial `Admired` na Survey.)*

### O que destacar em cada elemento:
- **Cartões de KPI (topo):** mostram a razão média **Desejo ÷ Uso**, a **Taxa de Admiração (`Admired / WorkedWith`)**, a **Razão Interesse ÷ Produção** no GitHub (`Watch+Fork ÷ Push+PR`) e o volume de eventos de interesse.
- **Gráfico 1 — Dispersão: *Quadrante Hype vs. Adoção Real (Uso Produtivo × Desejo)*:**
  - **O que falar:** explicar a linha horizontal em **`Y = 1,0`**:
    - **Acima de `1,0` (Hype / Alta Tração):** há mais desenvolvedores *querendo usar* do que *usando hoje* — destaque para **Zig (4,54×)**, **F# (2,48×)**, **Elixir (2,24×)**, **Erlang (2,18×)**, **Rust (2,12×)** e **Go (1,56×)**.
    - **Canto inferior direito (Dominantes em Produção):** altíssima adoção real, com entusiasmo mais moderado ou pragmático — **Docker (40,0% adoção | 0,80×)**, **PostgreSQL (34,3% | 0,88×)**, **TypeScript (31,8% | 0,80×)**, JavaScript, SQL, HTML/CSS.
  - **Interação ao vivo:** clique em uma categoria (ex.: `Linguagem` ou `Banco de Dados`) para isolar a comparação dentro do mesmo segmento.
- **Gráfico 2 — Barras Clusterizadas: *Top 10 — Adoção vs. Desejo vs. Admiração*:**
  - **O que falar:** evidencia quem entrega o que promete (alta retenção/admiração): **Rust lidera com 77,3% de admiração**, seguido de **Elixir (71,4%)**, **Docker (70,5%)**, **PostgreSQL (70,0%)**, **Zig (69,0%)** e **Kubernetes (65,2%)**.
- **Gráfico 3 — Barras 100% Empilhadas: *GitHub — Interesse (`Watch+Fork`) vs. Produção (`Push+PR`)*:**
  - **O que falar:** valida o hype com dados comportamentais reais do GitHub (sem depender apenas de pesquisa declarada), contrastando quantas estrelas/forks uma linguagem atrai versus quantos commits/PRs produtivos ela realmente gera.
- **Gráfico 4 — Linhas: *Evolução do Entusiasmo (Razão Desejo / Uso — 2013–2025)*:**
  - **O que falar:** mostra como tecnologias nascem com razão Desejo/Uso altíssima (ex.: Rust e Go no início) e tendem a convergir conforme entram em produção em larga escala, enquanto tecnologias legadas (como PHP e Java) mantêm razão consistentemente abaixo de `1,0`.

---

## 3. Dashboard 3 — `3. Atrito e Maturidade` (~2 min)

**Pergunta de negócio:** *Quais tecnologias geram mais dúvidas técnicas por unidade de código produzido e quão rápido e eficaz é o suporte da comunidade?*

### O que destacar em cada elemento:
- **Cartões de KPI (topo):** na base histórica completa, **52,38%** das perguntas têm resposta aceita, **14,17%** ficam sem nenhuma resposta e a **mediana do tempo até resposta aceita é de 39,47 minutos** *(reforçar por que usamos mediana: a média era distorcida para >18.000 min por outliers de anos!)*.
- **Gráfico 1 — Barras: *Índice de Atrito Relativo (`Share % SEDE ÷ Share % PRs GitHub`)*:**
  - **O que falar:** explicar a linha de referência em **`1,0`**:
    - **Alto atrito (`> 1,0`):** **R (`8,62`)**, **Objective-C (`6,02`)**, **C# (`2,99`)**, **Docker (`2,47`)**, **Swift (`2,14`)** e **PowerShell (`2,08`)** geram proporcionalmente muito mais dúvidas do que sua fatia de PRs open-source.
    - **Baixo atrito (`< 1,0`):** **Go (`0,08`)**, **TypeScript (`0,13`)**, **Ruby (`0,27`)**, **Kotlin (`0,46`)** e **JavaScript (`0,78`)** combinam alta produtividade no GitHub com menor volume proporcional de dúvidas.
  - **⭐ Nuance crítica para impressionar o professor (caso `SQL`):** se `SQL` aparecer no topo do ranking com valor extremo, explique o motivo técnico: SQL gera `1.299` perguntas na amostra SEDE, mas quase nenhum repositório GitHub tem `"SQL"` como linguagem *principal* no Linguist (pois scripts SQL ficam dentro de projetos Python/Java/C#). Isso demonstra domínio crítico sobre as limitações da fonte!
- **Gráfico 2 — Dispersão: *Maturidade de Suporte (Velocidade × Eficácia)*:**
  - **O que falar:** tecnologias no **canto superior esquerdo** (menor mediana de tempo + maior taxa de resolução) têm comunidades maduras e rápidas; tecnologias deslocadas para a direita/baixo exigem maior esforço de suporte.
- **Gráfico 3 — Linhas: *Evolução da Taxa de Resolução vs. Taxa Sem Resposta (2011–2025)*:**
  - **O que falar:** revela a deterioração gradual do suporte humano no Stack Overflow ao longo dos anos — queda na taxa de resposta aceita e aumento de perguntas sem resposta, especialmente após 2022 (gancho perfeito para o Dashboard 5!).
- **Gráfico 4 — Tabela: *Diagnóstico de Atrito e Suporte por Tecnologia*:**
  - **O que falar:** reúne todas as métricas do SEDE + share de PRs do GitHub em uma matriz auditável para comparação direta.

---

## 4. Dashboard 4 — `4. Mercado e Geografia` (~2,5 min)

**Pergunta de negócio:** *Onde estão os maiores salários em USD, como a senioridade impacta a remuneração e quais tecnologias oferecem prêmio salarial por escassez?*

*(Filtro de Ano sugerido em **`2021–2025`** para refletir o mercado atual.)*

### O que destacar em cada elemento:
- **Cartões de KPI (topo):** exibem **Mediana Salarial USD**, **Quartil P25**, **Quartil P75** e **Amplitude Interquartil (IQR = P75 − P25)**, demonstrando rigor estatístico além de médias simples.
- **Gráfico 1 — Mapa Coroplético: *Remuneração Mediana (USD) por País*:**
  - **O que falar:** atende à dimensão geográfica (`dim_geografia`). Destaque para o topo global em 2021–2025: **Estados Unidos (`$147.251`)**, **Suíça (`$121.159`)**, **Israel (`$119.602`)**, **Irlanda (`$110.670`)**, **Singapura (`$103.460`)**, **Austrália (`$98.927`)** e **Canadá (`$93.985`)**.
  - **Interação ao vivo:** clique no **Brasil** ou nos **Estados Unidos** direto no mapa e mostre todos os outros gráficos (ranking salarial, dispersão e senioridade) se recalculando instantaneamente (*cross-filtering*)!
- **Gráfico 2 — Dispersão: *Prêmio Salarial por Escassez (Adoção × Salário Mediano USD)*:**
  - **O que falar:** ilustra a lei da oferta e demanda no mercado de TI. No **canto superior esquerdo** (baixa oferta / adoção `< 3%`, mas salários altíssimos acima da linha de média) estão linguagens funcionais e de nicho crítico: **Erlang (`$123.541` | 0,87% adoção)**, **Clojure (`$120.554` | 1,42%)**, **OCaml (`$114.990` | 0,68%)**, **Scala (`$114.346` | 2,37%)**, **Elixir (`$113.910` | 1,94%)** e **Zig (`$110.209` | 1,07%)**. Já tecnologias de massa (alto `% adoção` à direita) têm salários mais próximos da média de mercado.
- **Gráfico 3 — Barras Clusterizadas: *Top 15 Tecnologias Melhor Remuneradas (P25 / Mediana / P75)*:**
  - **O que falar:** além de Erlang/Clojure/Scala/Elixir, destaca infraestrutura moderna como **Terraform (`$114.208` com 8,55% de adoção)** e mostra a dispersão salarial entre júnior/pleno (`P25`) e sênior (`P75`).
- **Gráfico 4 — Colunas: *Salário Mediano USD por Faixa de Senioridade*:**
  - **O que falar:** prova a consistência da normalização de experiência no ETL (reversão do bug de datas do Excel + unificação de 5 gerações), exibindo progressão clara de **`0-1 years` → `2-5 years` → `6-10 years` → `11+ years`**.
  - **Interação ao vivo:** filtre por `senioridade = 11+ years` ou por um `dev_type` específico no topo para demonstrar segmentação multidimensional (`dim_perfil_dev`).

---

## 5. Dashboard 5 — `5. Ciclo de Vida e Pós-LLMs` (~2,5 min)

**Pergunta de negócio:** *Como a popularização de LLMs (ChatGPT/Copilot) impactou o Stack Overflow frente ao GitHub, e qual o estágio atual do ciclo de vida de cada tecnologia?*

### O que destacar em cada elemento:
- **Cartões de KPI (topo):**
  - **`-85,3%`** na variação média anual de perguntas no SEDE (`2021–2022` vs. `2024–2025`).
  - **`+5,1%`** na variação de eventos humanos no GitHub no mesmo período — **evidência empírica direta de desintermediação de dúvidas por IA**, e não de retração no desenvolvimento de software!
- **Gráfico 1 — Linhas com Eixo Y Duplo + Linha em `2022`: *Efeito Pós-LLMs (SEDE vs. GitHub, 2011–2025)*:**
  - **O que falar:** é o visual mais marcante do trabalho. Até 2016–2021, perguntas no Stack Overflow e atividade no GitHub caminham em alta. Após a linha vermelha de **`2022` (lançamento do ChatGPT)**, ocorre um descolamento abrupto: **as perguntas no Stack Overflow despencam (-85,3%)**, enquanto **o volume de código humano no GitHub cresce (+5,1%)**.
- **Gráfico 2 — Barras Clusterizadas: *Variação Pós-LLMs por Linguagem (SEDE % vs. GitHub %)*:**
  - **O que falar:** separa **efeito IA** de **declínio real de tecnologia**:
    - **Crescimento real + absorção de dúvidas por IA:** **TypeScript** (`SEDE -83,1%` vs. `GH +43,1%`, divergência de **+126,2 p.p.**), **Python** (`SEDE -87,7%` vs. `GH +14,2%`), **Go** (`SEDE -76,0%` vs. `GH +8,9%`) e **C++** (`SEDE -82,4%` vs. `GH +1,9%`).
    - **Declínio estrutural real:** **Ruby** cai forte nas duas bases (`SEDE -94,4%` **e** `GH -35,7%`), assim como **PHP** (`SEDE -86,8%` e `GH -16,0%`).
- **Gráfico 3 — Mapa de Árvore (*Treemap*): *Ciclo de Vida das Tecnologias (2025)*:**
  - **O que falar:** classifica automaticamente as tecnologias via `vw_tri_fonte_anual`:
    - **Consolidada em Expansão (8):** Python, Docker, PostgreSQL, TypeScript, AWS, React, C#, C++.
    - **Emergente / Alta Tração (13):** Kubernetes, Go, Rust, Kotlin, Swift, Elixir, Scala, Zig, Erlang, F#, OCaml, etc.
    - **Legada em Manutenção (9):** JavaScript, CSS, HTML, SQL, Shell/Bash, Node.js, MySQL, Java, SQL Server.
    - **Em Declínio / Nicho Legado (3):** PHP, Oracle, Visual Basic .NET.
- **Gráfico 4 — Tabela: *Painel de Decisão Estratégica (2025)*:**
  - **O que falar:** sintetiza adoção, variação YoY, salário mediano USD, atrito relativo e estágio do ciclo de vida em uma única visão para apoiar decisões de **escolha de stack corporativa** ou **planejamento de carreira**.

---

## 6. Dashboard 6 — `6. Volumetria do DW` (~1,5 min)

**Pergunta de negócio / Auditoria:** *Qual é o volume exato de registros carregados em cada tabela fato do Data Warehouse, como eles se distribuem ao longo do tempo e das categorias, e como o contador reage aos filtros?*

### O que destacar em cada elemento:
- **Cartões de KPI (topo):** exibem diretamente o total de registros auditáveis no DW: **`4.212.848`** registros nas 3 fatos (`4.164.519` SODS + `42.545` GitHub + `5.784` SEDE) e **`872.667`** respondentes acumulados na Survey.
- **Gráfico 1 — Colunas Clusterizadas: *Total de Registros por Ano — Fato Mercado (SODS)*:**
  - **O que falar:** mostra com rótulos de dados a evolução anual do número de células agregadas no DW (acompanhando o crescimento de respondentes e da variedade de perfis/países entre 2011 e 2025).
- **Gráfico 2 — Colunas Empilhadas: *Total de Registros Mensais por Ano — Fatos GitHub + SEDE*:**
  - **O que falar:** exibe com rótulos de total a cobertura contínua mensal das duas fontes espelhadas (`dia 15, 14h UTC`), com *drill-down* na `Hierarquia Tempo`.
- **Gráfico 3 — Barras: *Total de Registros no DW por Categoria Tecnológica*:**
  - **O que falar:** mostra a concentração de registros por categoria (`Linguagem`, `Banco de Dados`, `Framework Web`, `Cloud / DevOps`, `Runtime / Web`, `Dados / Streaming`), com *drill-down* até cada tecnologia.
- **Gráfico 4 — Tabela: *Auditoria de Volumetria por Tecnologia (Registros DW & Ocorrências)*:**
  - **O que falar:** apontar diretamente para a linha de **Total** no rodapé — **`4.212.848`** (`4.164.519` + `42.545` + `5.784`), **`3.210.260`** eventos GitHub totais e **`39.117`** perguntas SEDE — provando conciliação exata com `SELECT COUNT(*)` do PostgreSQL, zero perda na carga e zero *fan-out*. Destacar os maiores volumes individuais: JavaScript (`200.750`), Python (`187.336`), SQL (`177.728`), HTML (`152.854`), CSS (`152.315`) e Java (`140.233`).

---

## 7. Encerramento & Perguntas Prováveis da Banca

### Fechamento (~1 min)
- Recapitular que o projeto entrega uma arquitetura completa e reprodutível de BI: **ETL reexecutável** (`raw` e `--sample`), **DW em Constelação de Fatos** no PostgreSQL com índices e views analíticas, **modelo semântico versionado em TMDL/DAX (39 medidas)** e **6 dashboards interativos** respondendo às 12 KPIs definidas (incluindo auditoria completa de volumetria).

### Perguntas prováveis do professor (e respostas curtas)
1. **"Como vocês juntaram dados mensais (GitHub/SEDE) com dados anuais (SODS) sem duplicar somas?"**
   - *Resposta:* Usamos Constelação de Fatos preservando o grão natural de cada fonte. A `fato_mercado_sods` aponta para `dim_tempo` pela âncora `YYYY01`; nos cruzamentos tri-fonte (`vw_tri_fonte_anual` e DAX), GitHub e SEDE são agregados por `ano` antes do cruzamento — zero *fan-out* e sem distorcer salários ou perder a série mensal.
2. **"Por que usar mediana de salário e mediana de tempo de resposta em vez de média?"**
   - *Resposta:* Ambas as distribuições têm outliers extremos (no SEDE a média de tempo até resposta aceita é >18.000 min contra mediana de 39,5 min; no SODS há salários digitados fora de escala). Aplicamos filtro de `$1.000` a `$1.000.000` USD e trabalhamos com mediana, P25 e P75 ponderados por respondentes.
3. **"Se o GitHub só detecta linguagens, o que acontece com frameworks e bancos de dados?"**
   - *Resposta:* A `dim_tecnologia` possui o atributo booleano `disponivel_github`. KPIs tri-fonte que dependem de PRs do GitHub (como o Índice de Atrito Relativo) filtram automaticamente `disponivel_github = TRUE`, evitando zeros artificiais, enquanto frameworks/bancos/cloud continuam analisados nos cruzamentos bi-fonte (SEDE + SODS).
4. **"Preciso dos 56 GB para abrir os dashboards na sua apresentação?"**
   - *Resposta:* Não. O `.pbix` usa modo *Importação* (28,49 MB compactados pelo VertiPaq) e roda 100% offline. E para demonstrar o ETL do zero em segundos, o repositório inclui `dados/sample/` com `python -m etl.main --sample`.
