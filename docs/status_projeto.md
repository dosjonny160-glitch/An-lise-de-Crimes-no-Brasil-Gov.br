# Status de entrega do projeto

## Publicado no GitHub

- Fonte oficial MJSP / Sinesp VDE documentada, com critérios de procedência e atribuição.
- Script de download da versão BancoVDE configurada, com validação de domínio, integridade e manifesto SHA-256.
- Relatório de inspeção das abas, cabeçalhos candidatos e cobertura dos arquivos.
- Tabela mensal padronizada em data/processed/crimes_mensais.csv.
- Relatório de qualidade da transformação e manifesto da fonte.
- Padronização defensiva de datas, datas seriais do Excel, UF, indicador, abrangência e medidas numéricas.
- Validações que interrompem a execução em caso de contagens textuais inesperadas ou mudança de esquema não reconhecida.
- Testes unitários com dados de fixture sintéticos, usados apenas para validar o código.
- Modelo analítico, consultas Power Query, medidas DAX e recomendações para o Power BI.
- Pipeline de qualidade contínua e atualização de dados no GitHub Actions.

## Evidência do snapshot publicado

A execução do BancoVDE 2026 concluiu com status validado:

| Controle | Resultado |
|---|---:|
| Linhas na planilha inspecionada | 756.623 |
| Linhas após padronização | 752.941 |
| Duplicatas exatas removidas | 3.682 |
| UFs presentes | 27 |
| Abas com falhas | 0 |
| Ano processado | 2026 (parcial) |

O relatório também registra 130.244 linhas com valor de ocorrências preenchido e 618.911 com valor de vítimas preenchido. São contagens de disponibilidade dos campos, não somas das ocorrências ou das vítimas.

## Pendências para concluir o projeto

1. Conferir amostras da tabela processada contra a planilha oficial, incluindo ocorrências, vítimas e desagregações.
2. Revisar se as linhas estaduais e municipais não estão sendo somadas na mesma visualização.
3. Finalizar o relatório no Power BI Desktop e verificar manualmente a geocodificação do mapa.
4. Validar medidas, filtros e tooltips por indicador e por tipo de medida.
5. Publicar imagens de prévia e o PBIX somente depois da conferência visual.

O arquivo Excel oficial não é versionado no GitHub. O ano de 2026 é parcial e pode receber retificações do MJSP; comparações históricas devem usar períodos equivalentes. O snapshot de dados está publicado, mas o dashboard Power BI ainda não está concluído.
