# Metodologia — análise de segurança pública por UF

## 1. Fonte, origem e governança

A fonte principal é o Sinesp VDE / Dados Nacionais de Segurança Pública, mantido pelo Ministério da Justiça e Segurança Pública (MJSP). Os arquivos BancoVDE anuais são publicados na página DNSP - Base de Dados. Os dados são enviados pelas Unidades da Federação por meio dos gestores estaduais de estatística e submetidos ao fluxo de validação/homologação descrito pelo MJSP.

O arquivo é uma fotografia da base na data da extração, não uma série imutável. Quando uma UF envia retificação, os valores podem ser atualizados. Cada processamento registra nome do arquivo e hash SHA-256, de modo que o dashboard possa ser associado à versão exata da fonte utilizada.

## 2. Indicadores e unidade de medida

O conjunto nacional contém 28 indicadores, incluindo crimes, apreensões e atividades de atendimento/prevenção. Este projeto seleciona um subconjunto de indicadores criminais para análise e mantém o texto original do indicador.

A fonte pode disponibilizar contagem de ocorrências e/ou contagem de vítimas. São medidas distintas:
- uma ocorrência pode ter mais de uma vítima;
- nem todo indicador tem as duas medidas;
- o campo de quantidade deve ser usado conforme a unidade do indicador;
- totais de ocorrências e vítimas não podem ser somados em um único total.

A tabela padronizada preserva total_ocorrencias e total_vitimas em colunas separadas e mantém valores ausentes como nulos. A ausência de uma medida não significa zero.

## 3. Unidade geográfica

O projeto prioriza análise por UF. Quando o arquivo contém município, o nível municipal é preservado para permitir agregação posterior ao estado. Antes de publicar totais estaduais, confirme se o arquivo contém apenas registros municipais ou se também possui linhas de total estadual. Não misture os dois níveis geográficos, pois isso duplicaria os quantitativos.

A coluna abrangencia também é preservada. Quando uma planilha apresenta registros de naturezas distintas, como níveis estaduais e federais, o dashboard precisa permitir segmentação e evitar soma indiscriminada de escopos.

## 4. Período e quebra de série

A página do MJSP disponibiliza arquivos BancoVDE anuais de 2015 em diante, com arquivo de 2026 disponível. Para o primeiro painel comparável, recomenda-se começar em 2019, após a publicação da Portaria MJSP nº 229/2018, que padronizou indicadores. A série de 2015–2018 pode ser explorada separadamente, mas não deve ser unida sem revisão da definição de cada indicador e da cobertura de registro.

O arquivo do ano corrente é parcial. Em dezembro de 2026, o BancoVDE 2026 é o arquivo anual mais recente listado pelo portal; o total de 2026 não deve ser comparado com um ano civil completo. Use comparação de mesmo período (por exemplo, janeiro ao último mês disponível nos dois anos) e exiba a data de atualização.

## 5. Indicadores por população

Para comparação entre UFs com tamanhos populacionais diferentes, podem ser calculadas taxas brutas por 100 mil habitantes:

medida do indicador no período / população residente de referência × 100.000

A medida do numerador (ocorrências ou vítimas) deve ser explicitada. O denominador utilizado pelo projeto é a população residente estimada pelo IBGE/SIDRA, tabela 6579, variável 9324, por UF e ano; a consulta percorre os períodos disponíveis na tabela, sem preencher lacunas. A taxa é calculada somente quando a população daquele ano e UF estiver disponível. O resultado é taxa bruta do período em relação à população anual de referência, não é padronizado por idade e não deve ser interpretado como risco individual.

## 6. Etapas do pipeline

1. Baixar planilhas BancoVDE na página oficial e salvá-las em data/raw/.
2. Coletar os denominadores populacionais via scripts/03_coletar_populacao_ibge.py.
3. Inspecionar as planilhas, abas, linhas de cabeçalho, datas e colunas.
4. Identificar as colunas equivalentes a UF, indicador, mês, município e medidas numéricas por aliases documentados.
5. Normalizar as siglas e nomes de UF, converter a referência para o primeiro dia do mês, normalizar quantidades e manter a proveniência.
6. Verificar campos ausentes, datas inválidas, contagens negativas/fracionárias, registros duplicados e cobertura territorial/temporal.
7. Importar as tabelas finais no Power BI e configurar dimensões, medidas e mapas.
8. Validar manualmente pelo menos uma UF, um mês e um indicador contra a planilha oficial original.

Se o script não localizar cabeçalho ou colunas essenciais, a execução falha com mensagem de diagnóstico. Não há fallback que invente campos.

## 7. Limitações de interpretação

- Dados policiais agregados representam registros comunicados/recebidos, não o total real de crimes ocorridos.
- Subnotificação, práticas de registro, legislação, qualidade de preenchimento, cobertura e revisões podem variar entre UFs e no tempo.
- Comparações intertemporais precisam considerar mudanças de definição e de cobertura.
- A soma de indicadores distintos não equivale a um total oficial de criminalidade, pois categorias podem se sobrepor ou ter unidades diferentes.
- Contagens absolutas tendem a ser maiores em populações maiores; taxas brutas ajudam a contextualizar, mas não controlam fatores demográficos ou de exposição.
- Dados agregados não permitem conclusões sobre indivíduos nem inferências causais sobre governos ou políticas públicas.

## 8. Critérios de publicação

O dashboard final deve mostrar:
- data de extração e nomes dos arquivos usados;
- intervalo temporal realmente disponível;
- filtro de indicador e a unidade da medida;
- cobertura por UF e mês;
- distinção entre ocorrências e vítimas;
- aviso de que a série mais recente pode ser revisada;
- aviso para evitar comparação de ano parcial com ano completo.

Sem essas informações, o dashboard pode induzir interpretações indevidas e não deve ser publicado como produto concluído.
