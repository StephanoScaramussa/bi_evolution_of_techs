# Modelagem Multidimensional e Dicionário de Dados do Data Warehouse

**Projeto:** Evolução e Valorização das Tecnologias no Desenvolvimento de Software (2011–2025)  
**Banco de Dados:** PostgreSQL (`dw_tecnologias`)  
**Arquitetura:** Constelação de Fatos (*Galaxy Schema* / Arquitetura BUS com Dimensões Conformadas)

---

## 1. Visão Geral e Diagrama Entidade-Relacionamento (ERD)

Para evitar distorções matemáticas causadas pela diferença de granularidade entre as fontes (dados mensais no **GH Archive** e **SEDE** versus dados anuais na **Stack Overflow Developer Survey — SODS**), o Data Warehouse foi modelado em **Constelação de Fatos (*Galaxy Schema*)**.

* **Dimensões Conformadas (`dim_tempo` e `dim_tecnologia`):** Compartilhadas pelas três tabelas fato, garantindo que filtros de período e tecnologia operem de forma sincronizada em toda a solução de BI.
* **Grão Mensal (`fato_atividade_github` e `fato_interacao_sede`):** Conectam-se diretamente à `dim_tempo` via chave `sk_tempo_mes` (`AAAAMM`).
* **Grão Anual (`fato_mercado_sods`):** Conecta-se à `dim_tempo` via chave âncora `sk_tempo_anual` (`AAAA01`), preservando a integridade de salários e contagens de respondentes sem duplicação mensal (*fan-out*).

```mermaid
erDiagram
    dim_tempo {
        int sk_tempo_mes PK "AAAAMM (Ex: 202405)"
        int ano "2011 a 2025"
        int semestre "1 ou 2"
        int trimestre "1 a 4"
        int bimestre "1 a 6"
        int mes "1 a 12"
        varchar nome_mes "Janeiro a Dezembro"
    }

    dim_tecnologia {
        serial sk_tecnologia PK "Chave artificial"
        varchar nome_canonico UK "Nome padronizado (Ex: Python, C#)"
        varchar categoria "Linguagem, Framework Web, Banco, Cloud"
        boolean disponivel_github "Indica cobertura no GH Archive"
    }

    dim_geografia {
        serial sk_geografia PK "Chave artificial"
        varchar pais UK "País padronizado (SODS)"
    }

    dim_perfil_dev {
        serial sk_perfil PK "Chave artificial"
        varchar senioridade "Faixa de experiência (Ex: 2-5 years)"
        varchar escolaridade "Grau de instrução padronizado"
        varchar dev_type "Papel/cargo principal"
    }

    fato_atividade_github {
        int sk_tempo_mes PK, FK "Ref: dim_tempo(sk_tempo_mes)"
        int sk_tecnologia PK, FK "Ref: dim_tecnologia(sk_tecnologia)"
        varchar event_type PK "PushEvent, PullRequestEvent, etc."
        boolean is_bot PK "Identifica contas automatizadas"
        int qtd_eventos "Total de eventos no snapshot"
        int repos_distintos "Repositórios únicos impactados"
        int atores_distintos "Usuários únicos ativos"
        int qtd_novos_repos "Novos repositórios criados"
    }

    fato_interacao_sede {
        int sk_tempo_mes PK, FK "Ref: dim_tempo(sk_tempo_mes)"
        int sk_tecnologia PK, FK "Ref: dim_tecnologia(sk_tecnologia)"
        int qtd_perguntas "Dúvidas publicadas (deduplicadas)"
        int autores_distintos "Usuários únicos perguntando"
        int total_respostas "Soma de respostas recebidas"
        bigint total_views "Soma de visualizações acumuladas"
        float score_medio "Média de votos líquidos (up - down)"
        float taxa_resolucao "% de perguntas com resposta aceita"
        float taxa_sem_resposta "% de perguntas sem nenhuma resposta"
        float mediana_tempo_resposta_min "Mediana (min) até resposta aceita"
    }

    fato_mercado_sods {
        int sk_tempo_anual FK "Ref: dim_tempo(sk_tempo_mes) [AAAA01]"
        int sk_tecnologia FK "Ref: dim_tecnologia(sk_tecnologia)"
        int sk_geografia FK "Ref: dim_geografia(sk_geografia)"
        int sk_perfil FK "Ref: dim_perfil_dev(sk_perfil)"
        varchar tipo_relacao "WorkedWith, WantToWorkWith, Admired"
        int qtd_respondentes "Respondentes na fatia demográfica"
        int total_respondentes_ano "Total geral da pesquisa no ano"
        float mediana_salario_usd "Mediana salarial anual (USD)"
        float p25_salario_usd "1º Quartil salarial (25%)"
        float p75_salario_usd "3º Quartil salarial (75%)"
    }

    dim_tempo ||--o{ fato_atividade_github : "sk_tempo_mes"
    dim_tecnologia ||--o{ fato_atividade_github : "sk_tecnologia"

    dim_tempo ||--o{ fato_interacao_sede : "sk_tempo_mes"
    dim_tecnologia ||--o{ fato_interacao_sede : "sk_tecnologia"

    dim_tempo ||--o{ fato_mercado_sods : "sk_tempo_anual (AAAA01)"
    dim_tecnologia ||--o{ fato_mercado_sods : "sk_tecnologia"
    dim_geografia ||--o{ fato_mercado_sods : "sk_geografia"
    dim_perfil_dev ||--o{ fato_mercado_sods : "sk_perfil"
```

---

## 2. Dicionário de Dados das Tabelas Dimensão

### 2.1. `dim_tempo` (Dimensão Conformada)
* **Grão:** Mensal (`180` registros cobrindo `2011-01` a `2025-12`).
* **Propósito:** Fornecer hierarquia temporal pré-calculada para operações OLAP (*drill-down* e *roll-up*) sem custo de funções de data em tempo de consulta.

| Campo | Tipo | Restrição | Descrição e Justificativa Técnica |
| :--- | :--- | :--- | :--- |
| `sk_tempo_mes` | `INTEGER` | **PK** | Chave artificial no formato `AAAAMM` (ex.: `202405`). Otimiza joins e ordenação cronológica. |
| `ano` | `INTEGER` | `NOT NULL` | Ano numérico (`2011` a `2025`). Chave de agrupamento para cruzar séries mensais com o SODS anual. |
| `semestre` | `INTEGER` | `NOT NULL` | Semestre do ano (`1` ou `2`). |
| `trimestre` | `INTEGER` | `NOT NULL` | Trimestre do ano (`1` a `4`). |
| `bimestre` | `INTEGER` | `NOT NULL` | Bimestre do ano (`1` a `6`), atendendo diretamente à granularidade bimestral solicitada para o BI. |
| `mes` | `INTEGER` | `NOT NULL` | Número do mês (`1` a `12`). |
| `nome_mes` | `VARCHAR(20)` | `NOT NULL` | Nome por extenso em português (`Janeiro` a `Dezembro`) para rótulos de eixos em dashboards. |

---

### 2.2. `dim_tecnologia` (Dimensão Conformada)
* **Grão:** Tecnologia Canônica (`39` na carga inicial / `57` tecnologias e `101` aliases no dicionário atual).
* **Propósito:** Unificar variações ortográficas e versionadas entre as três fontes (ex.: `c#`, `C#`, `python-3.x`, `ReactJS`) por meio do arquivo de governança `etl/config/tech_synonyms.json`.

| Campo | Tipo | Restrição | Descrição e Justificativa Técnica |
| :--- | :--- | :--- | :--- |
| `sk_tecnologia` | `SERIAL` | **PK** | Chave artificial sequencial que substitui strings repetitivas nas tabelas fato. |
| `nome_canonico` | `VARCHAR(100)` | `UNIQUE, NOT NULL` | Nome oficial padronizado da tecnologia (ex.: `Python`, `Shell / Bash`, `Microsoft SQL Server`). |
| `categoria` | `VARCHAR(50)` | `NOT NULL` | Agrupamento macro (`Linguagem`, `Framework Web`, `Banco de Dados`, `Cloud / DevOps`, `Runtime / Web`). |
| `disponivel_github` | `BOOLEAN` | `NOT NULL` | Indica se a tecnologia é detectável como linguagem/arquivo no GH Archive. Evita falsos zeros ao cruzar linguagens com frameworks ou bancos de dados. |

---

### 2.3. `dim_geografia` (Dimensão Específica SODS)
* **Grão:** País (`267` registros).
* **Propósito:** Permitir segmentação geográfica de adoção e remuneração na pesquisa anual.

| Campo | Tipo | Restrição | Descrição e Justificativa Técnica |
| :--- | :--- | :--- | :--- |
| `sk_geografia` | `SERIAL` | **PK** | Chave artificial do país. |
| `pais` | `VARCHAR(120)` | `UNIQUE, NOT NULL` | Nome padronizado do país (unificando variações históricas como `United States of America` $\rightarrow$ `United States`). |

---

### 2.4. `dim_perfil_dev` (Dimensão Específica SODS)
* **Grão:** Combinação única de Senioridade $\times$ Escolaridade $\times$ Papel Profissional (`6.937` registros).
* **Propósito:** Consolidar atributos demográficos e profissionais (*Mini-Dimension*) para controlar vieses salariais por experiência e cargo.

| Campo | Tipo | Restrição | Descrição e Justificativa Técnica |
| :--- | :--- | :--- | :--- |
| `sk_perfil` | `SERIAL` | **PK** | Chave artificial da combinação de perfil. |
| `senioridade` | `VARCHAR(50)` | `NOT NULL` | Faixa de experiência profissional (`0-1 years`, `2-5 years`, `6-10 years`, `11+ years`), incluindo reversão do bug de datas do Excel (2011–2014). |
| `escolaridade` | `VARCHAR(120)` | `NOT NULL` | Nível de instrução padronizado (`Bachelor's degree`, `Master's degree`, `Não Informado`, etc.). |
| `dev_type` | `VARCHAR(150)` | `NOT NULL` | Papel principal do profissional (`Back-end developer`, `Data scientist`, `Full-stack developer`, etc.). |

---

## 3. Dicionário de Dados das Tabelas Fato

### 3.1. `fato_atividade_github` (Fonte: GH Archive)
* **Grão:** Mês $\times$ Tecnologia $\times$ Tipo de Evento $\times$ Indicador de Bot (`31.291` registros).
* **Janela Amostral:** Dia 15 de cada mês, 14h–15h UTC (`2011-02` a `2025-12`).
* **Propósito:** Mensurar produção real de código open-source, criação de novos projetos e engajamento comunitário.

| Campo | Tipo | Restrição | Descrição e Justificativa Técnica |
| :--- | :--- | :--- | :--- |
| `sk_tempo_mes` | `INTEGER` | **PK, FK** | Referência a `dim_tempo(sk_tempo_mes)`. |
| `sk_tecnologia` | `INTEGER` | **PK, FK** | Referência a `dim_tecnologia(sk_tecnologia)` (resolvida via `Repo_Language_Registry`). |
| `event_type` | `VARCHAR(40)` | **PK** | Tipo de evento do GitHub (`PushEvent`, `PullRequestEvent`, `WatchEvent`, `ForkEvent`, `CreateEvent`, `IssuesEvent`, `ReleaseEvent`). |
| `is_bot` | `BOOLEAN` | **PK** | `TRUE` quando `actor_login` termina em `[bot]` ou `-bot` (ex.: `dependabot[bot]`). Isola automação CI/CD da atividade humana. |
| `qtd_eventos` | `INTEGER` | `NOT NULL` | Volume bruto de eventos ocorridos na janela amostral. |
| `repos_distintos` | `INTEGER` | `NOT NULL` | Quantidade de repositórios únicos impactados (mede amplitude do ecossistema). |
| `atores_distintos` | `INTEGER` | `NOT NULL` | Quantidade de usuários únicos que executaram a ação (mede tamanho da comunidade ativa). |
| `qtd_novos_repos` | `INTEGER` | `NOT NULL` | Contagem de novos repositórios criados (`CreateEvent` com `ref_type = 'repository'`), proxy de nascimento de projetos. |

---

### 3.2. `fato_interacao_sede` (Fonte: Stack Exchange Data Explorer)
* **Grão:** Mês $\times$ Tecnologia (`4.949` registros).
* **Janela Amostral:** Dia 15 de cada mês, 14h–15h UTC (`2011-01` a `2025-12`), espelhando exatamente o GH Archive.
* **Propósito:** Mensurar atrito técnico, demanda por suporte e velocidade de resolução da comunidade.

| Campo | Tipo | Restrição | Descrição e Justificativa Técnica |
| :--- | :--- | :--- | :--- |
| `sk_tempo_mes` | `INTEGER` | **PK, FK** | Referência a `dim_tempo(sk_tempo_mes)`. |
| `sk_tecnologia` | `INTEGER` | **PK, FK** | Referência a `dim_tecnologia(sk_tecnologia)` (deduplicada por post para evitar dupla contagem de tags versionadas). |
| `qtd_perguntas` | `INTEGER` | `NOT NULL` | Total de perguntas únicas associadas à tecnologia no mês amostral. |
| `autores_distintos` | `INTEGER` | `NOT NULL` | Quantidade de autores únicos publicando dúvidas. |
| `total_respostas` | `INTEGER` | `NOT NULL` | Soma de respostas recebidas pelas perguntas do mês. |
| `total_views` | `BIGINT` | `NOT NULL` | Soma de visualizações acumuladas pelas perguntas. |
| `score_medio` | `DOUBLE PRECISION` | — | Média de votos líquidos (`upvotes - downvotes`), indicando relevância técnica das dúvidas. |
| `taxa_resolucao` | `DOUBLE PRECISION` | — | Percentual (`0` a `100%`) de perguntas que receberam resposta marcada como aceita. |
| `taxa_sem_resposta` | `DOUBLE PRECISION` | — | Percentual (`0` a `100%`) de perguntas sem nenhuma resposta (`answer_count = 0`). |
| `mediana_tempo_resposta_min` | `DOUBLE PRECISION` | — | Mediana (em minutos) até a resposta aceita (KPI 8). Usa mediana para evitar distorção por outliers extremos. |

---

### 3.3. `fato_mercado_sods` (Fonte: Stack Overflow Developer Survey)
* **Grão:** Ano $\times$ Tecnologia $\times$ País $\times$ Perfil $\times$ Tipo de Relação (`3.743.422` registros).
* **Propósito:** Mensurar adoção declarada, intenção futura, retenção/admiração e valorização salarial em USD.

| Campo | Tipo | Restrição | Descrição e Justificativa Técnica |
| :--- | :--- | :--- | :--- |
| `sk_tempo_anual` | `INTEGER` | **FK** | Chave âncora (`AAAA01`, ex.: `202401`) referenciando `dim_tempo(sk_tempo_mes)`. |
| `sk_tecnologia` | `INTEGER` | **FK** | Referência a `dim_tecnologia(sk_tecnologia)`. |
| `sk_geografia` | `INTEGER` | **FK** | Referência a `dim_geografia(sk_geografia)`. |
| `sk_perfil` | `INTEGER` | **FK** | Referência a `dim_perfil_dev(sk_perfil)`. |
| `tipo_relacao` | `VARCHAR(30)` | `NOT NULL` | Tipo de vínculo declarado: `WorkedWith` (usa atualmente), `WantToWorkWith` (deseja usar) ou `Admired` (usa e quer continuar usando). |
| `qtd_respondentes` | `INTEGER` | `NOT NULL` | Quantidade de profissionais nesta fatia demográfica que marcaram a tecnologia. |
| `total_respondentes_ano` | `INTEGER` | `NOT NULL` | Total geral de participantes válidos da Survey naquele ano (denominador para cálculo de `% de adoção`). |
| `mediana_salario_usd` | `DOUBLE PRECISION` | — | Mediana da remuneração anual padronizada em USD (após remoção de outliers `< $1.000` e `> $1.000.000`). |
| `p25_salario_usd` | `DOUBLE PRECISION` | — | 1º Quartil salarial (percentil 25%) em USD. |
| `p75_salario_usd` | `DOUBLE PRECISION` | — | 3º Quartil salarial (percentil 75%) em USD. |

---

## 4. Catálogo dos Eventos do GH Archive (`event_type`)

A tabela `fato_atividade_github` consolida **7 tipos de eventos** da API pública do GitHub, cobrindo todo o ciclo de vida de desenvolvimento open-source:

| Tipo de Evento (`event_type`) | Ação Técnica no GitHub | Significado Analítico e Uso no BI |
| :--- | :--- | :--- |
| **`PushEvent`** | Envio (*push*) de um ou mais *commits* para um repositório. | Mede o **volume bruto de codificação ativa** e manutenção contínua da linguagem. |
| **`PullRequestEvent`** | Abertura, fechamento ou *merge* de uma proposta de alteração (Pull Request). | Mede **desenvolvimento colaborativo estruturado** e entregas produtivas. É o evento-âncora mais estável do GH Archive (cobertura ~90% de 2011-10 a 2025-09). |
| **`CreateEvent`** | Criação de um novo repositório, *branch* ou *tag* de versão. | Quando filtrado por `ref_type = 'repository'` (`qtd_novos_repos`), mede o **nascimento de novos projetos**, identificando tecnologias em expansão. |
| **`WatchEvent`** | Marcação de **"Star" (Estrela)** em um repositório *(nomenclatura histórica da API do GitHub)*. | Mede **popularidade, descoberta e *hype* comunitário** (interesse passivo dos desenvolvedores). |
| **`ForkEvent`** | Cópia (*fork*) de um repositório para a conta de outro usuário. | Mede **reuso de código e intenção de contribuição** (engajamento técnico mais profundo que uma *Star*). |
| **`IssuesEvent`** | Abertura ou fechamento de um relato de *bug*, dúvida ou sugestão (*Issue*). | Mede **uso efetivo em produção e demanda por suporte** (projetos sem usuários reais não acumulam *issues*). |
| **`ReleaseEvent`** | Publicação oficial de uma nova versão empacotada de software (*Release*). | Mede **maturidade e cadência de entregas** do ecossistema daquela tecnologia. |

---

## 5. Como as Tabelas se Conectam nas Consultas (Regras de Junção)

1. **Análises Mensais / Bimestrais (GH Archive $\times$ SEDE):**
   * Junção direta **1:1** pelas chaves conformadas `sk_tempo_mes` e `sk_tecnologia`.
   * Permite calcular o **Índice de Atrito Técnico** (razão entre volume de dúvidas no SEDE e volume de PRs/Pushes no GitHub) em escala mensal, bimestral ou trimestral.
2. **Análises Anuais Tri-Fonte (GH Archive + SEDE + SODS):**
   * Como `fato_mercado_sods` está no grão anual (`sk_tempo_anual = ano * 100 + 1`), as tabelas mensais (`fato_atividade_github` e `fato_interacao_sede`) devem ser **pré-agrupadas por `dim_tempo.ano`** em CTEs/subconsultas antes do `JOIN` com o SODS.
   * Essa regra impede que a mediana salarial e a contagem de respondentes da Survey sejam multiplicadas por 12 meses.