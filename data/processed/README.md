# Dados processados

A tabela padronizada publicada é [crimes_mensais.csv](crimes_mensais.csv). Ela foi gerada a partir da planilha BancoVDE 2026 baixada do portal oficial do MJSP.

## Granularidade e cobertura do snapshot

Uma linha por referência mensal × UF × município (quando disponível) × indicador × abrangência, preservando separadamente os campos de ocorrências e vítimas.

- Ano de referência: 2026 (parcial).
- Linhas após padronização: 752.941.
- Unidades da Federação presentes: 27.
- Duplicatas exatas removidas: 3.682.
- Falhas de transformação registradas: zero.

O [relatório de qualidade](relatorio_qualidade.json) registra a disponibilidade dos campos e a cobertura. As contagens de linhas com campos de ocorrências/vítimas preenchidos não são totais de eventos nem de pessoas.

## Regras de publicação

O CSV só deve ser utilizado no dashboard depois de revisar cobertura por UF/mês, nível geográfico e unidade de cada indicador. Não some linhas de abrangência estadual e municipal sem uma regra de deduplicação/seleção. Dados brutos XLSX permanecem fora do Git; sua origem, data de coleta e hash ficam no manifesto publicado em data/raw/.
