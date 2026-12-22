# Power Query — importação e tipagem

## 1. Parâmetros

No Power BI Desktop, crie dois parâmetros de texto:
- ArquivoCrimes: caminho completo para data/processed/crimes_mensais.csv.
- ArquivoPopulacao: caminho completo para data/reference/populacao_uf_ano.csv.

Os arquivos CSV são gerados pelos scripts Python. A codificação é UTF-8 e o delimitador é vírgula.

## 2. Consulta FatoSeguranca

Crie uma consulta em branco chamada FatoSeguranca e cole:

~~~powerquery
let
    Fonte = Csv.Document(
        File.Contents(ArquivoCrimes),
        [Delimiter = ",", Encoding = 65001, QuoteStyle = QuoteStyle.Csv]
    ),
    Cabecalhos = Table.PromoteHeaders(Fonte, [PromoteAllScalars = true]),
    Tipos = Table.TransformColumnTypes(
        Cabecalhos,
        {
            {"data_referencia", type date},
            {"ano", Int64.Type},
            {"mes", Int64.Type},
            {"uf", type text},
            {"unidade_federativa", type text},
            {"regiao", type text},
            {"municipio", type text},
            {"indicador", type text},
            {"abrangencia", type text},
            {"agente", type text},
            {"arma", type text},
            {"faixa", type text},
            {"total_ocorrencias", type number},
            {"total_vitimas", type number},
            {"vitimas_feminino", type number},
            {"vitimas_masculino", type number},
            {"vitimas_nao_informado", type number},
            {"arquivo_origem", type text},
            {"aba_origem", type text}
        },
        "pt-BR"
    ),
    UFsValidas = Table.SelectRows(Tipos, each [uf] <> null and [uf] <> ""),
    SemDuplicatasExatas = Table.Distinct(UFsValidas)
in
    SemDuplicatasExatas
~~~

Não substitua nulos em total_ocorrencias ou total_vitimas por zero. Um campo nulo significa que a medida não foi disponibilizada naquela linha/indicador.

## 3. Consulta FatoPopulacao

A tabela populacional é uma fonte de referência separada. Ela deve conter apenas anos/UFs com estimativa oficial disponível.

~~~powerquery
let
    Fonte = Csv.Document(
        File.Contents(ArquivoPopulacao),
        [Delimiter = ",", Encoding = 65001, QuoteStyle = QuoteStyle.Csv]
    ),
    Cabecalhos = Table.PromoteHeaders(Fonte, [PromoteAllScalars = true]),
    Tipos = Table.TransformColumnTypes(
        Cabecalhos,
        {
            {"ano", Int64.Type},
            {"uf", type text},
            {"populacao", Int64.Type},
            {"fonte", type text}
        },
        "pt-BR"
    ),
    ValoresValidos = Table.SelectRows(
        Tipos,
        each [ano] <> null and [uf] <> null and [populacao] <> null and [populacao] > 0
    ),
    SemDuplicatas = Table.Distinct(ValoresValidos, {"ano", "uf"})
in
    SemDuplicatas
~~~

## 4. Dimensões e relacionamentos

Crie as dimensões DAX descritas em dax/medidas.dax. Configure os relacionamentos em direção única (dimensão → fato):

| Dimensão | Tabela fato | Chave |
|---|---|---|
| DimData[Date] | FatoSeguranca[data_referencia] | Data mensal |
| DimAno[Ano] | FatoSeguranca[ano] | Ano |
| DimAno[Ano] | FatoPopulacao[ano] | Ano |
| DimUF[uf] | FatoSeguranca[uf] | UF |
| DimUF[uf] | FatoPopulacao[uf] | UF |
| DimIndicador[indicador] | FatoSeguranca[indicador] | Indicador |
| DimAbrangencia[abrangencia] | FatoSeguranca[abrangencia] | Abrangência |

Não crie relacionamento entre as duas tabelas fato.

## 5. Mapas

Use DimUF[unidade_federativa] com categoria de dados Estado/Província e DimUF[pais] com categoria País/Região. O país deve ser Brasil. Teste cada UF no mapa e revise eventuais ambiguidades de geocodificação. Para mapas de preenchimento por UF, a medida deve ser escolhida explicitamente: total de ocorrências, total de vítimas ou uma taxa correspondente.

Não apresente ocorrências e vítimas no mesmo eixo como se fossem a mesma unidade.
