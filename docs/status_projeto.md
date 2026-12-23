# Status de entrega do projeto

## Publicado no GitHub

- Fonte oficial MJSP / Sinesp VDE documentada, com critérios de procedência e atribuição.
- Script de download da versão BancoVDE configurada, com validação de domínio, integridade e manifesto.
- Scripts de inspeção dos arquivos e transformação, com diagnóstico explícito para mudanças de leiaute.
- Padronização defensiva de mês, UF, indicador, abrangência e medidas numéricas.
- Testes unitários com dados de fixture sintéticos, usados apenas para validação do código.
- Modelo analítico, recomendações de mapas, consultas Power Query e medidas DAX.
- Pipeline de qualidade contínua configurado no GitHub Actions.

## Execução dos dados reais

A execução automatizada mais recente ainda está na etapa de download da fonte oficial do MJSP. As etapas de inspeção, transformação, validação e publicação ainda não foram concluídas. Até a conclusão dessas etapas, não há snapshot analítico final publicado e os números não devem ser apresentados como resultados do projeto.

## Próximas etapas para concluir a entrega

1. Concluir o download da planilha BancoVDE e validar o arquivo recebido.
2. Executar a inspeção e conferir abas, cabeçalhos e cobertura temporal/geográfica.
3. Executar a transformação; corrigir novas variantes de esquema documentando os aliases.
4. Conferir a cobertura de meses/UFs, a unidade de cada indicador e possíveis totais estaduais somados com dados municipais.
5. Validar os resultados agregados contra a planilha oficial de origem.
6. Importar os dados no Power BI Desktop e conferir os mapas e medidas.
7. Publicar imagens de prévia e, se a validação visual for concluída, o arquivo PBIX.

Os arquivos oficiais brutos não são versionados neste repositório. O PBIX e os números finais não são apresentados como concluídos sem a execução e conferência da base oficial.
