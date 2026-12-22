# Status de entrega do projeto

## Publicado no GitHub

- Fonte oficial MJSP / Sinesp VDE documentada.
- Scripts de inspeção dos arquivos, transformação e coleta populacional IBGE/SIDRA com diagnóstico explícito.
- Padronização defensiva de mês, UF, indicador, abrangência e medidas numéricas.
- Testes unitários com dados de fixture sintéticos, usados apenas para validação do código.
- Modelo analítico, recomendações de mapas, consultas Power Query e medidas DAX.
- Pipeline de qualidade contínua configurado no GitHub Actions.

## Etapas que dependem dos arquivos oficiais

1. Baixar os arquivos anuais BancoVDE diretamente do portal oficial e executar a coleta populacional via SIDRA.
2. Executar a inspeção e conferir as abas e cabeçalhos reais.
3. Executar a transformação; corrigir manualmente eventuais novas variantes de esquema documentando os aliases.
4. Conferir a cobertura de meses/UFs, a unidade de cada indicador e possíveis totais estaduais somados com dados municipais.
5. Importar os dados no Power BI Desktop e validar um conjunto de registros contra a planilha de origem.
6. Publicar PBIX e imagens de prévia somente depois dessa validação.

Os microdados não foram baixados nem versionados neste repositório. O arquivo PBIX e números finais não são apresentados como concluídos sem a execução e conferência da base oficial.
