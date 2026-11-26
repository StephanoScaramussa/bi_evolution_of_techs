# Evolução e Valorização das Tecnologias no Desenvolvimento de Software

- **Disciplina:** COM11075 – Tópicos Especiais em BD II
- **Instituição:** Universidade Federal do Espírito Santo (UFES)
- **Autores:** Pedro Alonso e Stephano Scaramussa

## Contextualização, Problema de Negócio e Objetivo Analítico

O ecossistema de desenvolvimento de software passa por transformações contínuas, com o surgimento, consolidação e substituição de linguagens, frameworks e ferramentas em ritmos distintos. Para profissionais, equipes de engenharia e pesquisadores, acompanhar apenas tendências pontuais não é suficiente para distinguir movimentos passageiros de mudanças estruturais no mercado.

- **Problema de negócio:** Compreender como diferentes tecnologias evoluem em termos de adoção pela comunidade, intensidade de uso em projetos públicos e valorização profissional no mercado de trabalho ao longo do tempo.
- **Objetivo analítico:** Construir uma base analítica de Business Intelligence cobrindo o histórico de **2011 a 2025**, com **granularidade mensal**, integrando sinais contínuos de atividade em repositórios públicos e indicadores de perfil, preferência e remuneração de desenvolvedores.

## Fontes de Dados e Desafios Preliminares de Qualidade

O projeto utiliza duas fontes públicas complementares, documentadas em [`referencias/fontes_dados.md`](referencias/fontes_dados.md):

1. **GH Archive:** Registro histórico de eventos públicos do GitHub em arquivos horários (`.json.gz`), que permitem acompanhar a atividade em repositórios e agregar séries temporais em granularidade mensal.
2. **Stack Overflow Developer Survey:** Pesquisas anuais sobre tecnologias utilizadas, perfil profissional, experiência e remuneração de desenvolvedores.

### Principais Desafios Preliminares de Qualidade dos Dados

- **Schema Drift:** Mudanças na estrutura de campos, nomenclatura de colunas, tipos de eventos e categorização de respostas ao longo das diferentes edições e anos do histórico (2011–2025).
- **Alinhamento de Granularidade Temporal:** Compatibilização entre eventos horários (agregáveis mensalmente) do GH Archive e levantamentos de periodicidade anual do Stack Overflow Developer Survey.
- **Atributos Multivalorados:** Presença de campos de múltipla escolha nas pesquisas que concentram múltiplas tecnologias em um único valor textual delimitado.
- **Valores Ausentes:** Ocorrência de respostas em branco, campos opcionais (como faixa salarial/remuneração) e atributos introduzidos ou descontinuados entre edições.

## Estrutura do Repositório e Política de Dados Locais

```text
./
├── apresentacoes/               # Slides das entregas da disciplina (.pdf / .pptx)
├── dashboards/                  # Arquivos de painéis e visualizações (.pbix / relatórios)
├── data_warehouse/              # Espaço reservado para scripts futuros do DW
├── dados/
│   ├── raw/                     # [LOCAL - IGNORADO NO GIT] Datasets brutos baixados localmente
│   └── processed/               # [LOCAL - IGNORADO NO GIT] Dados tratados localmente
├── documentacao/                # Dicionários de dados, notas e documentos do projeto
├── etl/                         # Espaço reservado para futuros pipelines de dados
├── referencias/                 # Links oficiais e documentação das fontes públicas
├── .gitignore                   # Proteção contra versionamento de datasets pesados e bancos locais
└── README.md                    # Documentação inicial do projeto na raiz
```

> **Política de dados locais:** Os datasets brutos (`dados/raw/`), dados tratados (`dados/processed/`) e arquivos de bancos de dados locais são mantidos exclusivamente na máquina local e bloqueados no versionamento via `.gitignore`, preservando no repositório remoto apenas a estrutura de diretórios por meio dos arquivos `.gitkeep`.
