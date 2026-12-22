# Dados de referência

A execução de scripts/03_coletar_populacao_ibge.py obtém estimativas oficiais por UF via SIDRA, tabela 6579, variável 9324. O resultado é salvo em populacao_uf_ano.csv. A série possui anos não disponíveis; o script só aceita anos com cobertura das 27 UFs, não interpola lacunas e registra a data da coleta.
