# Dicionário de dados padronizados

A estrutura abaixo representa a saída do pipeline deste repositório. Os nomes originais de coluna podem variar entre planilhas e abas. O script utiliza aliases e falha quando não consegue localizar campos essenciais. O dicionário oficial e a planilha original prevalecem sobre qualquer alias aqui descrito.

## crimes_mensais.csv

**Granularidade pretendida:** mês × UF × município (quando disponível) × indicador × abrangência e demais desagregações presentes no arquivo.

| Campo | Tipo | Definição |
|---|---|---|
| data_referencia | data | Primeiro dia do mês de referência após normalização. |
| ano | inteiro | Ano extraído de data_referencia. |
| mes | inteiro | Mês (1–12). |
| uf | texto | Sigla da UF normalizada; não informada permanece identificada. |
| unidade_federativa | texto | Nome da UF para geocodificação no Power BI. |
| regiao | texto | Grande Região do Brasil. |
| municipio | texto | Município, quando a aba de origem oferece esse nível. |
| indicador | texto | Nome do indicador conforme escrito na fonte. |
| abrangencia | texto | Abrangência ou escopo do registro quando publicado. |
| agente | texto | Categoria de agente, se fornecida pela fonte. |
| arma | texto | Categoria de arma, se fornecida pela fonte. |
| faixa | texto | Faixa ou agrupamento etário, se fornecido. |
| total_ocorrencias | número inteiro ou nulo | Quantidade de ocorrências quando a fonte disponibiliza essa medida. |
| total_vitimas | número inteiro ou nulo | Quantidade de vítimas quando a fonte disponibiliza essa medida. |
| vitimas_feminino / vitimas_masculino / vitimas_nao_informado | número inteiro ou nulo | Desagregação de vítimas, somente quando fornecida. |
| arquivo_origem | texto | Nome da planilha original de onde a linha foi extraída. |
| aba_origem | texto | Nome da aba original. |

## populacao_uf_ano.csv

Gerada por scripts/03_coletar_populacao_ibge.py, por meio da API SIDRA do IBGE, tabela 6579, variável 9324. A tabela contém anos sem estimativa publicada; somente anos completos nas 27 UFs são aceitos.

| Campo | Tipo | Definição |
|---|---|---|
| ano | inteiro | Ano de referência populacional. |
| uf | texto | Sigla da UF. |
| populacao | inteiro | População residente estimada, pessoas. |
| fonte | texto | Identificação da tabela e variável SIDRA. |
| data_coleta_utc | texto ISO 8601 | Instante de coleta do arquivo de referência. |

## Regras

1. A coluna total_ocorrencias não substitui total_vitimas.
2. Valores ausentes permanecem nulos; o processo não os converte para zero.
3. Indicadores originais são mantidos exatamente para auditoria e rastreabilidade.
4. A coluna abrangencia deve ser preservada como filtro de escopo, não descartada durante agregações.
5. A granularidade geográfica tem de ser conferida em cada arquivo. Não somar registros estaduais e municipais juntos.
6. A data_referencia deve ser mensal e não deve ser inferida de valores ausentes.
7. Para mapas, usar unidade_federativa e país Brasil, com conferência visual dos 27 polígonos.
