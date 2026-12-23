# Análise de Crimes no Brasil — SINESP / Gov.br

Projeto de análise exploratória e visualização de indicadores de segurança pública por Unidade da Federação, com foco em séries mensais, comparação territorial e mapas no Power BI. A fonte principal é o conjunto **Dados Nacionais de Segurança Pública / Sinesp VDE**, publicado pelo Ministério da Justiça e Segurança Pública (MJSP).

> **Integridade e rastreabilidade:** o repositório já contém um snapshot processado do BancoVDE 2026, obtido da fonte oficial do MJSP e publicado com relatório de qualidade, inspeção e manifesto SHA-256. A planilha bruta não é versionada por tamanho e por poder ser atualizada pelo Ministério. O Power BI ainda precisa ser montado e validado visualmente contra a origem antes de o projeto ser considerado concluído. Não há estatísticas sintéticas apresentadas como dados oficiais.

## Fonte oficial

**MJSP — DNSP / Sinesp VDE:**  
[DNSP — Base de Dados e arquivos anuais BancoVDE](https://www.gov.br/mj/pt-br/assuntos/sua-seguranca/seguranca-publica/estatistica/download/dnsp-base-de-dados/)

A página oficial lista arquivos BancoVDE por ano, incluindo a versão 2026, e também disponibiliza arquivos históricos. O Ministério informa que os Dados Nacionais de Segurança Pública são compostos por 28 indicadores encaminhados pelas Unidades da Federação e validados pelo Sinesp VDE. A página também ressalta que os dados refletem o nível de alimentação e consolidação de cada UF na data da extração, podendo receber atualizações posteriores.

O projeto utiliza os arquivos anuais BancoVDE como fonte principal. O recorte recomendado para comparação é 2019 em diante, período posterior à Portaria MJSP nº 229/2018 que padronizou indicadores. Séries anteriores podem conter diferenças de definição e cobertura e não devem ser emendadas sem análise de comparabilidade.

## Objetivo analítico

Transformar planilhas administrativas de segurança pública em uma visão territorial e temporal que permita:

- comparar indicadores selecionados entre as 27 UFs;
- acompanhar a evolução mensal e anual dos registros;
- identificar diferenças regionais e concentração territorial;
- analisar separadamente quantidades de ocorrências e quantidades de vítimas;
- contextualizar contagens com população residente, quando houver denominador anual válido;
- monitorar a cobertura temporal, a data da extração e a presença de registros por UF.

## Indicadores selecionados

O Sinesp VDE publica um conjunto mais amplo do que crimes. Para evitar somar medidas heterogêneas, o dashboard deve exibir cada indicador individualmente. A lista de análise sugerida inclui:

- homicídio doloso;
- feminicídio;
- estupro;
- roubo seguido de morte (latrocínio);
- roubo de veículos;
- furto de veículos;
- roubo de carga;
- tráfico de drogas.

A seleção efetiva de indicadores deve respeitar os nomes, a unidade de medida e a disponibilidade de cada arquivo anual. Outros indicadores podem ser adicionados após conferência do dicionário e das notas metodológicas da fonte.

## Unidade de análise e medidas

A base Sinesp VDE é agregada e declaratória: não contém uma linha para cada ocorrência policial individual. A unidade analítica deste projeto é o registro mensal do indicador na abrangência geográfica publicada (UF ou município, conforme o arquivo e o nível disponível).

O modelo mantém medidas separadas:

- **Total de ocorrências:** quantidade de ocorrências quando o indicador/fonte disponibiliza essa medida.
- **Total de vítimas:** quantidade de pessoas registradas como vítimas quando o indicador disponibiliza essa medida.
- **Taxa por 100 mil habitantes:** medida de contagem selecionada dividida pela população residente da UF e do ano de referência, multiplicada por 100 mil; calculada somente quando houver denominador correspondente e a medida for compatível.

Ocorrências e vítimas não são intercambiáveis. Não somar uma coluna de ocorrências com uma coluna de vítimas para formar um “total de crimes”. A medida escolhida deve aparecer no título, no eixo e no tooltip do visual.

## Período e comparabilidade

- O portal disponibiliza arquivos anuais BancoVDE de 2015 até 2026.
- O ano de 2026 é parcial no momento desta versão do projeto; comparações com anos completos devem usar o mesmo intervalo de meses (por exemplo, janeiro a último mês disponível em ambos os anos).
- A série de 2015–2018 pode conter definições e padrões de registro diferentes; use 2019 em diante como recorte analítico inicial.
- Valores podem ser retificados após a data de extração. Preserve nome do arquivo, data de download e hash SHA-256 quando atualizar o dashboard.

## Snapshot processado — BancoVDE 2026

A execução automatizada concluiu o download da planilha oficial, a inspeção da aba, a padronização, os testes e a publicação dos artefatos agregados.

| Indicador de processamento | Resultado |
|---|---:|
| Linhas lidas da planilha | 756.623 |
| Linhas na tabela padronizada | 752.941 |
| Duplicatas exatas removidas | 3.682 |
| Unidades da Federação presentes | 27 |
| Ano de referência | 2026 (parcial) |
| Abas com falha de transformação | 0 |

O relatório registra 130.244 linhas com o campo de ocorrências preenchido e 618.911 com o campo de vítimas preenchido. Esses números representam disponibilidade de campos na tabela — não são totais de crimes nem totais de vítimas. As duas medidas permanecem separadas e não devem ser somadas.

Arquivos de evidência: [tabela padronizada](data/processed/crimes_mensais.csv) · [relatório de qualidade](data/processed/relatorio_qualidade.json) · [inspeção da fonte](reports/inspecao_fontes.json) · [manifesto de download e hash](data/raw/manifesto_mjsp.json).

Como 2026 é um período parcial e a cobertura pode ser atualizada pelo MJSP, não compare o ano diretamente com anos completos sem igualar o intervalo de meses. O PBIX e as imagens do dashboard ainda não estão publicados.

## Arquitetura de dados

O script de preparação lê as planilhas anuais baixadas do portal, inspeciona suas abas e cabeçalhos, identifica campos de UF, município, indicador, mês e medidas disponíveis, e produz uma tabela padronizada. Se a estrutura da planilha não corresponder aos campos esperados, a execução falha com uma mensagem de diagnóstico — não cria colunas ou valores por suposição.

### Granularidade da tabela final

Uma linha por referência mensal × UF × município (quando disponível) × indicador × abrangência.

Campos padronizados:

| Campo | Descrição |
|---|---|
| data_referencia | Primeiro dia do mês de referência. |
| ano | Ano da referência mensal. |
| mes | Mês de referência (1 a 12). |
| uf | Sigla da Unidade da Federação. |
| municipio | Município, quando disponibilizado pela aba. |
| indicador | Nome do indicador na fonte original. |
| abrangencia | Tipo de abrangência/categoria da fonte, quando presente. |
| total_ocorrencias | Medida de ocorrências, quando disponível. |
| total_vitimas | Medida de vítimas, quando disponível. |
| vitimas_feminino / vitimas_masculino / vitimas_nao_informado | Desagregação das vítimas, somente quando fornecida. |
| arquivo_origem / aba_origem | Proveniência da linha. |

## Estrutura do repositório

~~~text
.
├── .github/workflows/ci.yml
├── data/
│   ├── raw/README.md
│   ├── processed/README.md
│   └── reference/README.md
├── docs/
│   ├── metodologia.md
│   ├── dicionario_dados.md
│   └── status_projeto.md
├── powerbi/
│   ├── dax/medidas.dax
│   ├── power_query/README.md
│   └── tema_seguranca_publica.json
├── scripts/
│   ├── 00_baixar_base_vde.py
│   ├── 01_inspecionar_bases.py
│   └── 02_preparar_bases.py
├── src/seguranca_publica/
│   ├── __init__.py
│   └── transform.py
├── tests/test_transform.py
├── requirements.txt
├── pyproject.toml
├── .gitignore
└── requirements.txt
~~~

## Como executar

Recomendado: Python 3.11 ou superior.

~~~bash
git clone https://github.com/dosjonny160-glitch/An-lise-de-Crimes-no-Brasil-Gov.br.git
cd An-lise-de-Crimes-no-Brasil-Gov.br

python -m venv .venv
# Windows PowerShell: .venv\Scripts\Activate.ps1
# Linux/macOS: source .venv/bin/activate

python -m pip install --upgrade pip
pip install -r requirements.txt

# 1. Baixe a versão BancoVDE configurada a partir da fonte oficial e registre o manifesto:
python scripts/00_baixar_base_vde.py

# 2. Inspecione as abas, colunas e cobertura dos arquivos:
python scripts/01_inspecionar_bases.py

# 3. Padronize os dados e gere a tabela analítica:
python scripts/02_preparar_bases.py

# 4. Valide o projeto:
pip install pytest ruff
ruff check src scripts tests
PYTHONPATH=src pytest -q
~~~

## Dashboard Power BI

Páginas recomendadas:
1. **Visão Brasil:** mapa por UF, cartões separados de ocorrências e vítimas, evolução mensal e filtros.
2. **Comparativo estadual:** ranking de UFs para um indicador e uma medida selecionados; contagem e taxa em visuais distintos.
3. **Perfil dos indicadores:** série por indicador, decomposição por sexo quando disponível e matriz UF × mês.
4. **Qualidade e cobertura:** último mês disponível por UF, presença de registros, arquivo de origem, data da extração e alertas de série parcial.

Para mapas, use a dimensão de UFs com nome completo e país “Brasil”. Classifique a coluna geográfica como Estado/Província e confira manualmente o resultado da geocodificação antes de publicar.

## Limitações e uso responsável

- Estatísticas policiais refletem registros encaminhados e validados, não toda a criminalidade ocorrida. Subnotificação, mudanças de classificação e diferenças de capacidade de registro afetam a comparação.
- Os dados são agregados; não permitem inferir trajetórias individuais nem identificar autores ou vítimas.
- Indicadores com unidade “ocorrências” não devem ser comparados ou somados como se fossem “vítimas”.
- A comparação anual deve considerar cobertura de meses, atualizações e mudanças metodológicas.
- Taxas brutas por população não controlam idade, urbanização, mobilidade pendular ou fluxo de pessoas.
- O dashboard é descritivo e não atribui causalidade a políticas públicas, governos ou grupos sociais.

## Fontes complementares

- [Dados Nacionais de Segurança Pública — MJSP](https://www.gov.br/mj/pt-br/assuntos/sua-seguranca/seguranca-publica/estatistica)
- [Sinesp VDE — Validador de Dados Estatísticos](https://www.gov.br/mj/pt-br/assuntos/sua-seguranca/seguranca-publica/diretoria-de-gestao-e-integracao-de-informacoes-1/produtos/vde/)
- [IBGE SIDRA — tabela 6579](https://sidra.ibge.gov.br/tabela/6579)


## Atualização automatizada de dados reais

Execute `python scripts/00_baixar_base_vde.py`, depois `python scripts/01_inspecionar_bases.py` e `python scripts/02_preparar_bases.py`. O workflow `.github/workflows/atualizar-dados-vde.yml` automatiza essas etapas. A execução registrada ainda está na etapa de download da fonte oficial; inspeção, transformação, testes e publicação ainda não foram concluídos. Portanto, não apresente uma tabela final como entregue até que o workflow termine com sucesso. Os XLSX e o ZIP bruto permanecem fora do Git.

Consulte [data/attribution.md](data/attribution.md) para licença e atribuição da fonte.
