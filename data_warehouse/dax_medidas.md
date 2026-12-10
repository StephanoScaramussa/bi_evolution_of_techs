# Biblioteca de Medidas DAX — Power BI (`dw_tecnologias`)

Este guia contém todas as **medidas DAX** prontas para colar em uma tabela dedicada de medidas (`_Medidas`) no **Power BI Desktop**, compatíveis com o modelo em Constelação de Fatos carregado do PostgreSQL (`dw_tecnologias` ou `dw_tecnologias_SAMPLE`).

> **Boas práticas aplicadas nas fórmulas:**
> - Uso sistemático de `DIVIDE(numerador, denominador, BLANK())` para evitar erros `#DIV/0!`.
> - Filtragem explícita de atividade humana (`is_bot = FALSE`) como padrão nas métricas produtivas do GitHub.
> - Respeito à flag `dim_tecnologia[disponivel_github] = TRUE()` nos indicadores tri-fonte que usam share do GitHub.
> - Ponderação das medianas salariais por `qtd_respondentes` ao agregar células da `fato_mercado_sods`.

---

## 0. Relacionamentos Recomendados no Power BI (Modelo Estrela / Constelação)

Importar do PostgreSQL (modo **Importação**):
- **Dimensões:** `dim_tempo`, `dim_tecnologia`, `dim_geografia`, `dim_perfil_dev`, `vw_dim_ano`
- **Fatos:** `fato_atividade_github`, `fato_interacao_sede`, `fato_mercado_sods`
- **Views Analíticas (apoio direto a visuais compostos):** `vw_mensal_gh_sede`, `vw_tri_fonte_anual`, `vw_mercado_geografia_sods`, `vw_efeito_pos_llms`

| De (Lado 1 — Dimensão) | Para (Lado N — Fato / View) | Cardinalidade | Direção |
| :--- | :--- | :---: | :---: |
| `dim_tempo[sk_tempo_mes]` | `fato_atividade_github[sk_tempo_mes]` | `1:*` | Única |
| `dim_tempo[sk_tempo_mes]` | `fato_interacao_sede[sk_tempo_mes]` | `1:*` | Única |
| `dim_tempo[sk_tempo_mes]` | `fato_mercado_sods[sk_tempo_anual]` | `1:*` | Única |
| `dim_tecnologia[sk_tecnologia]` | `fato_atividade_github[sk_tecnologia]` | `1:*` | Única |
| `dim_tecnologia[sk_tecnologia]` | `fato_interacao_sede[sk_tecnologia]` | `1:*` | Única |
| `dim_tecnologia[sk_tecnologia]` | `fato_mercado_sods[sk_tecnologia]` | `1:*` | Única |
| `dim_geografia[sk_geografia]` | `fato_mercado_sods[sk_geografia]` | `1:*` | Única |
| `dim_perfil_dev[sk_perfil]` | `fato_mercado_sods[sk_perfil]` | `1:*` | Única |
| `dim_tecnologia[sk_tecnologia]` | `vw_tri_fonte_anual[sk_tecnologia]` | `1:*` | Única |
| `vw_dim_ano[ano]` | `vw_tri_fonte_anual[ano]` | `1:*` | Única |
| `dim_tecnologia[sk_tecnologia]` | `vw_efeito_pos_llms[sk_tecnologia]` | `1:1` | Única |

**Coluna calculada recomendada em `dim_tempo`** (para habilitar ordenação cronológica e *Time Intelligence*):
```dax
Data Mes = DATE(dim_tempo[ano], dim_tempo[mes], 1)
```
> Configure `nome_mes` para **Classificar por coluna → `mes`**. Crie a hierarquia **`Hierarquia Tempo`**: `ano` → `semestre` → `trimestre` → `nome_mes`. Crie em `dim_tecnologia` a hierarquia **`Hierarquia Tecnologia`**: `categoria` → `nome_canonico`.

---

## 1. Grupo: GitHub (`fato_atividade_github`)

```dax
-- Eventos humanos (exclui [bot] e -bot)
GH Eventos Humanos =
CALCULATE(
    SUM(fato_atividade_github[qtd_eventos]),
    fato_atividade_github[is_bot] = FALSE()
)

-- Eventos gerados por bots (ex.: dependabot[bot], github-actions[bot])
GH Eventos Bots =
CALCULATE(
    SUM(fato_atividade_github[qtd_eventos]),
    fato_atividade_github[is_bot] = TRUE()
)

-- Percentual de automação (Bots / Total)
GH % Eventos Bots =
DIVIDE(
    [GH Eventos Bots],
    SUM(fato_atividade_github[qtd_eventos])
)

-- Pull Requests humanos (série âncora com cobertura estável ~90% em 2011-10..2025-09)
GH Pull Requests =
CALCULATE(
    SUM(fato_atividade_github[qtd_eventos]),
    fato_atividade_github[is_bot] = FALSE(),
    fato_atividade_github[event_type] = "PullRequestEvent"
)

-- Eventos de produção de código (Push + PullRequest)
GH Eventos Producao =
CALCULATE(
    SUM(fato_atividade_github[qtd_eventos]),
    fato_atividade_github[is_bot] = FALSE(),
    fato_atividade_github[event_type] IN { "PushEvent", "PullRequestEvent" }
)

-- Eventos de interesse/curiosidade comunitária (Watch/Stars + Fork)
GH Eventos Interesse =
CALCULATE(
    SUM(fato_atividade_github[qtd_eventos]),
    fato_atividade_github[is_bot] = FALSE(),
    fato_atividade_github[event_type] IN { "WatchEvent", "ForkEvent" }
)

-- Novos repositórios criados por humanos
GH Novos Repositorios =
CALCULATE(
    SUM(fato_atividade_github[qtd_novos_repos]),
    fato_atividade_github[is_bot] = FALSE()
)

-- Share % de Pull Requests da tecnologia no período selecionado
GH Share % PRs =
VAR PRsTech = [GH Pull Requests]
VAR PRsTotalPeriodo =
    CALCULATE(
        [GH Pull Requests],
        ALLSELECTED(dim_tecnologia)
    )
RETURN
    DIVIDE(PRsTech, PRsTotalPeriodo)

-- Razão Interesse vs. Produção no GitHub (sinal de hype comunitário)
GH Razao Interesse vs Producao =
IF(
    SELECTEDVALUE(dim_tecnologia[disponivel_github], TRUE()) = TRUE(),
    DIVIDE([GH Eventos Interesse], [GH Eventos Producao]),
    BLANK()
)
```

---

## 2. Grupo: Stack Exchange / SEDE (`fato_interacao_sede`)

```dax
-- Total de perguntas técnicas na janela amostral (dia 15, 14h UTC)
SEDE Perguntas =
SUM(fato_interacao_sede[qtd_perguntas])

-- Share % de perguntas da tecnologia no período selecionado
SEDE Share % Perguntas =
VAR PergTech = [SEDE Perguntas]
VAR PergTotal =
    CALCULATE(
        [SEDE Perguntas],
        ALLSELECTED(dim_tecnologia)
    )
RETURN
    DIVIDE(PergTech, PergTotal)

-- Taxa de resolução (% com resposta aceita) ponderada pelo volume de perguntas
SEDE Taxa Resolucao % =
DIVIDE(
    SUMX(
        fato_interacao_sede,
        fato_interacao_sede[taxa_resolucao] * fato_interacao_sede[qtd_perguntas]
    ),
    [SEDE Perguntas]
) / 100

-- Taxa de abandono (% sem nenhuma resposta) ponderada pelo volume de perguntas
SEDE Taxa Sem Resposta % =
DIVIDE(
    SUMX(
        fato_interacao_sede,
        fato_interacao_sede[taxa_sem_resposta] * fato_interacao_sede[qtd_perguntas]
    ),
    [SEDE Perguntas]
) / 100

-- Mediana do tempo até resposta aceita (minutos)
SEDE Mediana Tempo Resposta (min) =
MEDIAN(fato_interacao_sede[mediana_tempo_resposta_min])

-- Score médio ponderado das perguntas
SEDE Score Medio =
DIVIDE(
    SUMX(
        fato_interacao_sede,
        fato_interacao_sede[score_medio] * fato_interacao_sede[qtd_perguntas]
    ),
    [SEDE Perguntas]
)
```

---

## 3. Grupo: Mercado & Survey / SODS (`fato_mercado_sods`)

> **Atenção:** como `fato_mercado_sods` tem grão **anual** (`sk_tempo_anual = YYYY01`), filtre sempre por `dim_tempo[ano]` (e não por meses individuais `mes > 1`).

```dax
-- Respondentes que trabalham com a tecnologia (WorkedWith)
SODS Respondentes Uso =
CALCULATE(
    SUM(fato_mercado_sods[qtd_respondentes]),
    fato_mercado_sods[tipo_relacao] = "WorkedWith"
)

-- Respondentes que desejam trabalhar com a tecnologia (WantToWorkWith)
SODS Respondentes Desejo =
CALCULATE(
    SUM(fato_mercado_sods[qtd_respondentes]),
    fato_mercado_sods[tipo_relacao] = "WantToWorkWith"
)

-- Respondentes que usam e admiram a tecnologia (Admired — 2024..2025)
SODS Respondentes Admiracao =
CALCULATE(
    SUM(fato_mercado_sods[qtd_respondentes]),
    fato_mercado_sods[tipo_relacao] = "Admired"
)

-- Base total de respondentes da Survey nos anos selecionados (evita soma duplicada por tecnologia)
SODS Base Respondentes Ano =
SUMX(
    VALUES(dim_tempo[ano]),
    CALCULATE(
        MAX(fato_mercado_sods[total_respondentes_ano]),
        ALL(dim_tecnologia),
        ALL(dim_geografia),
        ALL(dim_perfil_dev)
    )
)

-- % de Adoção na Survey (WorkedWith / Total de Respondentes do Ano)
-- Protegida com HASONEVALUE para evitar somar >100% no total geral (um dev usa ~7,8 techs)
SODS % Adocao =
IF(
    HASONEVALUE(dim_tecnologia[nome_canonico]),
    DIVIDE([SODS Respondentes Uso], [SODS Base Respondentes Ano]),
    BLANK()
)

-- % de Desejo Futuro (WantToWorkWith / Total de Respondentes do Ano)
SODS % Desejo =
IF(
    HASONEVALUE(dim_tecnologia[nome_canonico]),
    DIVIDE([SODS Respondentes Desejo], [SODS Base Respondentes Ano]),
    BLANK()
)

-- Índice de Aspiração / Razão Desejo vs. Uso (> 1,0 indica forte tração/hype)
SODS Razao Desejo vs Uso =
DIVIDE([SODS Respondentes Desejo], [SODS Respondentes Uso])

-- Taxa de Admiração / Retenção (Admired / WorkedWith — disponível em 2024–2025)
SODS Taxa Admiracao % =
DIVIDE([SODS Respondentes Admiracao], [SODS Respondentes Uso])

-- Mediana Salarial USD ponderada pelos respondentes da célula (WorkedWith)
SODS Salario Mediano USD =
VAR Numerador =
    CALCULATE(
        SUMX(
            FILTER(fato_mercado_sods, NOT ISBLANK(fato_mercado_sods[mediana_salario_usd])),
            fato_mercado_sods[mediana_salario_usd] * fato_mercado_sods[qtd_respondentes]
        ),
        fato_mercado_sods[tipo_relacao] = "WorkedWith"
    )
VAR Denominador =
    CALCULATE(
        SUMX(
            FILTER(fato_mercado_sods, NOT ISBLANK(fato_mercado_sods[mediana_salario_usd])),
            fato_mercado_sods[qtd_respondentes]
        ),
        fato_mercado_sods[tipo_relacao] = "WorkedWith"
    )
RETURN
    DIVIDE(Numerador, Denominador)

-- Quartil Inferior Salarial (P25 USD ponderado)
SODS Salario P25 USD =
VAR Numerador =
    CALCULATE(
        SUMX(
            FILTER(fato_mercado_sods, NOT ISBLANK(fato_mercado_sods[p25_salario_usd])),
            fato_mercado_sods[p25_salario_usd] * fato_mercado_sods[qtd_respondentes]
        ),
        fato_mercado_sods[tipo_relacao] = "WorkedWith"
    )
VAR Denominador =
    CALCULATE(
        SUMX(
            FILTER(fato_mercado_sods, NOT ISBLANK(fato_mercado_sods[p25_salario_usd])),
            fato_mercado_sods[qtd_respondentes]
        ),
        fato_mercado_sods[tipo_relacao] = "WorkedWith"
    )
RETURN
    DIVIDE(Numerador, Denominador)

-- Quartil Superior Salarial (P75 USD ponderado)
SODS Salario P75 USD =
VAR Numerador =
    CALCULATE(
        SUMX(
            FILTER(fato_mercado_sods, NOT ISBLANK(fato_mercado_sods[p75_salario_usd])),
            fato_mercado_sods[p75_salario_usd] * fato_mercado_sods[qtd_respondentes]
        ),
        fato_mercado_sods[tipo_relacao] = "WorkedWith"
    )
VAR Denominador =
    CALCULATE(
        SUMX(
            FILTER(fato_mercado_sods, NOT ISBLANK(fato_mercado_sods[p75_salario_usd])),
            fato_mercado_sods[qtd_respondentes]
        ),
        fato_mercado_sods[tipo_relacao] = "WorkedWith"
    )
RETURN
    DIVIDE(Numerador, Denominador)

-- Amplitude Interquartil Salarial (IQR = P75 - P25)
SODS Amplitude Salarial IQR =
[SODS Salario P75 USD] - [SODS Salario P25 USD]
```

---

## 4. Grupo: KPIs Compostos Tri-Fonte & Tendências

```dax
-- KPI 1: Índice de Atrito Relativo (Share % SEDE / Share % PRs GitHub)
-- > 1,0: gera mais dúvidas do que sua fatia de código sugere; < 1,0: ecossistema de baixo atrito
KPI Indice Atrito Relativo =
IF(
    SELECTEDVALUE(dim_tecnologia[disponivel_github], FALSE()) = TRUE(),
    DIVIDE([SEDE Share % Perguntas], [GH Share % PRs]),
    BLANK()
)

-- KPI 2: Prêmio Salarial Relativo vs. Mediana Global do Ano (%)
KPI Premio Salarial vs Mercado % =
VAR SalarioTech = [SODS Salario Mediano USD]
VAR SalarioMercado =
    CALCULATE(
        [SODS Salario Mediano USD],
        ALLSELECTED(dim_tecnologia)
    )
RETURN
    DIVIDE(SalarioTech - SalarioMercado, SalarioMercado)

-- KPI 3: Crescimento YoY de Pull Requests no GitHub (%)
KPI GH PRs YoY % =
VAR AnoAtual = MAX(dim_tempo[ano])
VAR PRsAtual = [GH Pull Requests]
VAR PRsAnterior =
    CALCULATE(
        [GH Pull Requests],
        FILTER(ALL(dim_tempo), dim_tempo[ano] = AnoAtual - 1)
    )
RETURN
    DIVIDE(PRsAtual - PRsAnterior, PRsAnterior)

-- KPI 4: Crescimento YoY de Novos Repositórios no GitHub (%)
KPI GH Novos Repos YoY % =
VAR AnoAtual = MAX(dim_tempo[ano])
VAR ReposAtual = [GH Novos Repositorios]
VAR ReposAnterior =
    CALCULATE(
        [GH Novos Repositorios],
        FILTER(ALL(dim_tempo), dim_tempo[ano] = AnoAtual - 1)
    )
RETURN
    DIVIDE(ReposAtual - ReposAnterior, ReposAnterior)

-- KPI 5: Efeito Pós-LLMs — Variação % de Perguntas SEDE (2021–2022 vs. 2024–2025)
-- (Também disponível pré-calculada em vw_efeito_pos_llms[variacao_sede_pct])
KPI Variacao SEDE Pos-LLMs % =
VAR PreLLM =
    CALCULATE([SEDE Perguntas], dim_tempo[ano] IN { 2021, 2022 }) / 2
VAR PosLLM =
    CALCULATE([SEDE Perguntas], dim_tempo[ano] IN { 2024, 2025 }) / 2
RETURN
    DIVIDE(PosLLM - PreLLM, PreLLM)

-- KPI 6: Efeito Pós-LLMs — Variação % de Eventos Humanos no GitHub (2021–2022 vs. 2024–2025)
KPI Variacao GH Pos-LLMs % =
VAR PreLLM =
    CALCULATE([GH Eventos Humanos], dim_tempo[ano] IN { 2021, 2022 }) / 2
VAR PosLLM =
    CALCULATE([GH Eventos Humanos], dim_tempo[ano] IN { 2024, 2025 }) / 2
RETURN
    DIVIDE(PosLLM - PreLLM, PreLLM)
```

---

## 5. Grupo: Volumetria e Total de Registros no DW (`05 Volumetria DW`)

Permite auditar em tempo real quantos registros das tabelas fato (e ocorrências originais) sustentam cada gráfico e cartão conforme os filtros aplicados.

```dax
-- Registros (linhas agregadas) na tabela fato_atividade_github
DW Registros Fato GitHub =
COUNTROWS(fato_atividade_github)

-- Registros (linhas agregadas) na tabela fato_interacao_sede
DW Registros Fato SEDE =
COUNTROWS(fato_interacao_sede)

-- Registros (linhas agregadas) na tabela fato_mercado_sods
DW Registros Fato SODS =
COUNTROWS(fato_mercado_sods)

-- Total consolidado de registros nas 3 tabelas fato do Data Warehouse (4.212.848 sem filtros)
DW Total Registros Fatos =
[DW Registros Fato GitHub] + [DW Registros Fato SEDE] + [DW Registros Fato SODS]

-- Total bruto de eventos no GitHub (humanos + bots = 3.210.260)
GH Eventos Total =
SUM(fato_atividade_github[qtd_eventos])

-- Total de marcações respondente x tecnologia no SODS (WorkedWith + WantToWorkWith + Admired)
SODS Total Interacoes Tech =
SUM(fato_mercado_sods[qtd_respondentes])
```
