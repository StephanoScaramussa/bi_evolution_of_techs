# Evolução e Valorização das Tecnologias no Desenvolvimento de Software

- **Disciplina:** COM11075 – Tópicos Especiais em BD II
- **Instituição:** Universidade Federal do Espírito Santo (UFES)
- **Autores:** Pedro Alonso e Stephano Scaramussa

## Contextualização, Problema de Negócio e Objetivo Analítico

O ecossistema de desenvolvimento de software passa por transformações contínuas, com o surgimento, consolidação e substituição de linguagens, frameworks e ferramentas em ritmos distintos. Para profissionais, equipes de engenharia e pesquisadores, acompanhar apenas tendências pontuais não é suficiente para distinguir movimentos passageiros de mudanças estruturais no mercado.

- **Problema de negócio:** Compreender como diferentes tecnologias evoluem em termos de adoção pela comunidade, intensidade de uso em projetos públicos, atrito técnico e valorização profissional no mercado de trabalho ao longo do tempo.
- **Objetivo analítico:** Construir um Data Warehouse e painéis de Business Intelligence cobrindo o histórico de **2011 a 2025**, integrando sinais contínuos mensais de atividade de código (GH Archive) e dúvidas técnicas (SEDE) com indicadores anuais de adoção, desejo e remuneração de desenvolvedores (Stack Overflow Developer Survey).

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

Mais detalhes técnicos, provas estatísticas do ETL e consultas SQL de exemplo estão em [`documentacao/relatorio_ETL.md`](documentacao/relatorio_ETL.md) e [`documentacao/diagnostico_schema_e_integracao.md`](documentacao/diagnostico_schema_e_integracao.md).

---

## Execução do Pipeline ETL

1. Crie/ative o ambiente virtual Python (64-bit) e instale as dependências:
   ```powershell
   .\.venv\Scripts\Activate.ps1
   pip install -r requirements.txt
   ```
2. Garanta que o PostgreSQL esteja em execução (os bancos `dw_tecnologias` e `dw_tecnologias_SAMPLE` são criados automaticamente caso ainda não existam; você também pode configurar `DATABASE_URL` e/ou `DATABASE_URL_SAMPLE`).
3. Execute o pipeline modular a partir da raiz do repositório:
   - **Base completa local (`dados/raw/` → banco `dw_tecnologias`):**
     ```powershell
     python -m etl.main
     ```
   - **Amostra leve versionada (`dados/sample/`, ~3,2 MB, todas as colunas e eras de 2011–2025 → banco `dw_tecnologias_SAMPLE`):**
     ```powershell
     python -m etl.main --sample
     # equivalente a: python -m etl.main --source sample
     ```
   - *(Opcional)* Para testar extração e transformação sem sobrescrever o PostgreSQL:
     ```powershell
     python -m etl.main --sample --no-load
     ```

---

## Estrutura do Repositório e Política de Dados Locais

```text
./
├── apresentacoes/               # Slides das entregas da disciplina (.pdf / .pptx)
├── dashboards/                  # Arquivos de painéis e visualizações (.pbix / relatórios)
├── data_warehouse/              # Scripts SQL e documentação do modelo dimensional
├── dados/
│   ├── raw/                     # [LOCAL - IGNORADO NO GIT] Datasets brutos completos (56,65 GB)
│   ├── sample/                  # [VERSIONADO NO GIT] Amostras estratificadas (~3,2 MB, 100% das colunas)
│   ├── processed/               # [LOCAL - IGNORADO NO GIT] Dados tratados localmente
│   └── staging/                 # [LOCAL - IGNORADO NO GIT] Amostras antes/depois geradas pelo ETL
├── documentacao/
│   ├── diagnostico_schema_e_integracao.md  # Data profiling completo e mapa de Schema Drift (2011–2025)
│   └── relatorio_ETL.md                    # Relatório técnico do ETL, estatísticas, gráficos e JOIN
├── etl/
│   ├── config/
│   │   ├── settings.py          # Caminhos, conexão PostgreSQL e loader de sinônimos
│   │   └── tech_synonyms.json   # Dicionário canônico de tecnologias e expansões compostas
│   ├── pipelines/
│   │   ├── gh_archive.py        # Parser multi-era + Repo_Language_Registry (2 passes) + filtro bots
│   │   ├── sede.py              # Parse de tags, deduplicação e métricas de atrito técnico
│   │   └── sods.py              # Parser 5 gerações (2011–2025), bug Excel e salários USD
│   ├── warehouse/
│   │   └── loader.py            # DDL e carga da Constelação de Fatos no PostgreSQL
│   └── main.py                  # Orquestrador principal do pipeline ETL
├── referencias/
│   └── fontes_dados.md          # Documentação oficial das 3 fontes públicas
├── requirements.txt             # Dependências Python do projeto
├── .gitignore                   # Proteção contra versionamento de datasets pesados e bancos locais
└── README.md                    # Documentação principal do projeto
```

> **Política de dados locais:** Os datasets brutos (`dados/raw/`), dados tratados (`dados/processed/`), arquivos temporários (`dados/staging/`) e bancos locais são mantidos exclusivamente na máquina local e bloqueados no versionamento via `.gitignore`.
