# Power BI — especificação do modelo e do dashboard

## 1. Páginas do relatório

### Página 1 — Painel Brasil
- Cartões independentes: ocorrências, vítimas, UFs com registros e último mês disponível.
- Mapa preenchido por UF para um indicador e uma medida selecionados.
- Evolução mensal do indicador selecionado.
- Filtros de indicador, abrangência, UF/região e período.

### Página 2 — Comparativo entre UFs
- Ranking estadual para indicador e unidade de medida selecionados.
- Mapa com escala de cores para a mesma medida do ranking.
- Comparação de taxa por 100 mil somente nos anos com população oficial disponível.
- Tabela de apoio com contagem, população, taxa, cobertura e última atualização.

### Página 3 — Perfil de vítimas
- Distribuição por sexo da vítima apenas quando a fonte oferece a desagregação.
- Indicadores de ocorrências e vítimas apresentados separadamente.
- Não preencher categorias ausentes com zero e não supor que toda ocorrência tenha uma vítima.

### Página 4 — Qualidade e cobertura
- Matriz UF × ano-mês.
- Última referência disponível por UF.
- Arquivo de origem, aba de origem e hash SHA-256 registrados no relatório de inspeção.
- Alertas de planilhas/abas que não foram transformadas ou que apresentaram formato incompatível.

## 2. Modelo semântico

Importe:
- FatoSeguranca a partir de data/processed/crimes_mensais.csv;
- FatoPopulacao a partir de data/reference/populacao_uf_ano.csv.

Crie as dimensões com o arquivo dax/medidas.dax e configure relacionamentos 1:* com direção única (dimensão para fato):

| Dimensão | Fato | Chave |
|---|---|---|
| DimData[Date] | FatoSeguranca[data_referencia] | Data |
| DimAno[Ano] | FatoSeguranca[ano] | Ano |
| DimAno[Ano] | FatoPopulacao[ano] | Ano |
| DimUF[uf] | FatoSeguranca[uf] | UF |
| DimUF[uf] | FatoPopulacao[uf] | UF |
| DimIndicador[indicador] | FatoSeguranca[indicador] | Indicador |
| DimAbrangencia[abrangencia] | FatoSeguranca[abrangencia] | Abrangência |

Não relacione diretamente as duas tabelas fato. Evite relações bidirecionais.

## 3. Regras de agregação

- Escolha **uma medida por visual**: ocorrências ou vítimas.
- Filtre um indicador por vez em cartões e mapas, salvo quando cada linha/grupo exibir claramente o indicador.
- Preserve abrangencia e o nível geográfico: não some uma linha de total estadual com os seus próprios registros municipais.
- Use filtros de ano para sincronizar FatoSeguranca e FatoPopulacao; a população é anual e não possui desagregação por mês, indicador ou município neste modelo.
- Ao usar período mensal parcial, identifique claramente o intervalo. A taxa representa a contagem do período por 100 mil habitantes da estimativa anual selecionada; não é uma taxa anualizada nem um risco individual.
- O ano mais recente só deve ser comparado a outros anos com a mesma cobertura mensal.

## 4. Mapas

Em DimUF[unidade_federativa], defina a categoria de dados como Estado ou Província. Em DimUF[pais], defina a categoria País/Região e mantenha Brasil. Confira os 27 estados manualmente no visual. Não geocodifique municípios apenas pelo nome sem incluir UF e país.

Não interprete a intensidade do mapa como risco individual nem como medida de causalidade. A cobertura de registro e a subnotificação podem variar entre UFs.

## 5. Formatação

Use o tema tema_seguranca_publica.json. Configure:
- contagens com separador de milhar;
- taxas com uma casa decimal e rótulo “por 100 mil habitantes”;
- datas em formato mmm/aaaa;
- valores ausentes como “sem dado”, e não zero;
- a fonte e a data de extração em rodapé ou tooltip;
- títulos que indiquem o indicador e a unidade.
