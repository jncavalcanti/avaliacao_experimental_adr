# Relatório dos benchmarks atuais

## 1. Objetivo e escopo

Este relatório resume os logs atuais da comparação entre Docker VMM e WSL2 em PC_8gb e PC_16gb, com configuração nominal de 4 GB. Foram avaliados CPU, memória, I/O e Redis, com cinco repetições, 1 ou 4 containers e concorrência de 1, 2, 4 ou 8 por container. Os dados antigos de 2 GB e os CSVs/gráficos históricos removidos não integram a consolidação.

A comparação entre computadores é descritiva: eles diferem em hardware além da memória. Os resultados não isolam o efeito causal de RAM, backend ou número de containers.

## 2. Metodologia

### Workloads

| Workload | Medida consolidada |
|---|---|
| CPU | Sysbench; throughput de eventos por segundo agregado entre containers. |
| Memória | Sysbench; throughput de escrita agregado. Cada container transfere 10.240 MiB. |
| I/O | Fio; soma de largura de banda de leitura e escrita, agregada entre instâncias. O conjunto atual usa volume Docker por padrão. |
| Redis | Redis benchmark; SET e GET em requisições/s, somadas entre servidores/clientes independentes. Cada execução usa 500.000 requisições; o log `INFO memory` é coletado depois do benchmark. |

Os níveis 1/2/4/8 representam threads para CPU e memória, jobs para I/O e clientes para Redis. O parâmetro `-Cenario` nomeia as pastas, mas não escolhe o backend nem aplica limites. A configuração nominal de 4 GB/4 vCPUs é externa aos scripts e não é verificada automaticamente pelos logs.

### Fontes e consolidação

| Máquina | Backend | Prefixo das pastas |
|---|---|---|
| PC_8gb | Docker VMM | `resultados_vmm_4gb` |
| PC_8gb | WSL2 | `resultados_wsl2_4gb` |
| PC_16gb | Docker VMM | `resultados_docker_vmm_4gb` |
| PC_16gb | WSL2 | `resultados_wsl2_4gb` |

Cada prefixo contém pastas de CPU, memória, I/O e Redis, com 40 configurações por workload (cinco repetições × dois números de containers × quatro níveis de concorrência). O gerador confere a correspondência entre os resumos, os logs de cada instância e os arquivos de telemetria antes de produzir o CSV.

O arquivo consolidado tem **93.865 linhas**, todas com `memoria_gb=4`, e inclui:

- throughput, latências e percentis extraídos dos logs de CPU, memória, fio e Redis;
- métricas numéricas de cada `INFO memory` do Redis, incluindo `used_memory`, pico, RSS e dataset;
- tempos de início e duração de `resumo_execucoes.csv`;
- amostras brutas de CPU/memória do host e do backend, com fase `antes`, `execucao` ou `depois`;
- logs Redis posteriores ao benchmark, marcados como `pos_benchmark`.

O CSV mantém resultados por instância; os gráficos agregam as instâncias na execução e calculam média e desvio-padrão amostral das cinco repetições. Valores ausentes nos logs não são substituídos por zero. Não foram feitos testes de hipótese nem calculados intervalos de confiança.

## 3. Artefatos

- [CSV consolidado de todos os logs atuais](resultados_preliminares/resultados_4gb_multicontainer.csv)
- [PC_8gb — CPU, memória, I/O e telemetria](resultados_preliminares/PC_8gb/grafico_4gb_multicontainer_pc_8gb.svg)
- [PC_8gb — Redis](resultados_preliminares/PC_8gb/grafico_redis_4gb_multicontainer_pc_8gb.svg)
- [PC_16gb — CPU, memória, I/O e telemetria](resultados_preliminares/PC_16gb/grafico_4gb_multicontainer_pc_16gb.svg)
- [PC_16gb — Redis](resultados_preliminares/PC_16gb/grafico_redis_4gb_multicontainer_pc_16gb.svg)

Para regenerar:

```powershell
py -3 Scripts\gerar_csv_benchmarks.py --multicontainer
py -3 Scripts\gerar_grafico_pc.py PC_8gb
py -3 Scripts\gerar_grafico_pc.py PC_16gb
```

## 4. Resultados em concorrência 8

A tabela apresenta throughput médio agregado por execução, resumido sobre cinco repetições. Cada célula mostra **1 container → 4 containers**; as barras de erro nos gráficos mostram o desvio-padrão amostral.

| Máquina/backend | CPU (eventos/s) | Memória (MiB/s) | I/O (MiB/s) | Redis SET (req/s) | Redis GET (req/s) |
|---|---:|---:|---:|---:|---:|
| PC_8gb — Docker VMM | 2.868 → 3.016 | 62.532 → 134.131 | 743 → 784 | 96.338 → 168.051 | 101.268 → 172.455 |
| PC_8gb — WSL2 | 2.477 → 2.510 | 59.481 → 201.038 | 262 → 170 | 53.779 → 89.831 | 50.936 → 89.223 |
| PC_16gb — Docker VMM | 4.684 → 5.154 | 73.066 → 234.729 | 3.121 → 4.066 | 152.352 → 290.734 | 149.903 → 290.051 |
| PC_16gb — WSL2 | 4.693 → 4.779 | 70.354 → 217.761 | 262 → 364 | 142.514 → 264.087 | 136.099 → 261.376 |

Em CPU, a variação de 1 para 4 containers é pequena nos dois conjuntos WSL2 e positiva, mas não proporcional, no Docker VMM. O throughput Redis aumenta em todos os grupos, aproximadamente 1,7–1,9×. A memória apresenta valores agregados maiores com quatro containers, mas cada container transfere 10.240 MiB; portanto, o total de trabalho também quadruplica e não é uma comparação de trabalho igual. No I/O, a variação depende do conjunto: por exemplo, o PC_8gb/WSL2 cai de 262 para 170 MiB/s. Não há um padrão único que permita declarar um backend universalmente superior.

## 5. Telemetria e métricas Redis

A telemetria do gráfico usa concorrência 8: CPU média do host por execução e picos de memória do host/backend por execução, resumidos entre repetições. Ela existe para CPU, I/O e Redis; os testes de memória terminam antes de o monitor coletar uma amostra sob carga. As medições do host incluem o sistema operacional e outros processos e não isolam o custo dos containers.

`INFO memory` registra memória de cada servidor Redis após o benchmark, complementando o throughput e as latências. Essas medidas são pós-execução e não devem ser interpretadas como uma série temporal de pico durante o teste. O número de servidores e clientes aumenta junto com o número de containers.

No nível de 8 clientes, a média do `used_memory` por servidor ficou próxima de 128,7 MiB nos quatro conjuntos. A tabela mostra a soma entre servidores, depois da execução, em MiB:

| Máquina/backend | `used_memory` (1 → 4 containers) | `used_memory_rss` (1 → 4 containers) |
|---|---:|---:|
| PC_8gb — Docker VMM | 128,77 → 515,13 | 140,85 → 564,14 |
| PC_8gb — WSL2 | 128,71 → 514,97 | 137,63 → 551,06 |
| PC_16gb — Docker VMM | 128,74 → 514,77 | 140,98 → 563,34 |
| PC_16gb — WSL2 | 128,72 → 514,83 | 137,74 → 550,62 |

## 6. Limitações e proveniência

- Os limites nominais de CPU/RAM são configurados fora dos scripts. Os logs não comprovam que o mesmo limite efetivo foi aplicado em todas as execuções.
- PC_8gb e PC_16gb diferem em processador, armazenamento, refrigeração e outras características. Não se pode atribuir as diferenças observadas apenas à memória instalada.
- Quatro containers alteram a quantidade de instâncias, clientes e trabalho. A agregação mostra throughput total do conjunto, não desempenho por container.
- O I/O depende do caminho de armazenamento configurado; volume Docker e bind mount não são diretamente comparáveis.
- Sysbench, fio e redis-benchmark são cargas sintéticas. Os resultados não representam automaticamente aplicações reais ou outros hosts, versões, imagens e condições de carga.
- A ordem das execuções, processos concorrentes, temperatura e condições de repouso não estão registrados de forma suficiente para garantir independência entre repetições.
- O desvio-padrão apresentado não é intervalo de confiança. Sem teste estatístico, diferenças observadas são descritivas.

## 7. Conclusão

Os logs atuais permitem comparar, em 4 GB nominais, Docker VMM e WSL2 nos dois computadores e observar a variação do throughput agregado entre 1 e 4 containers. A resposta depende do workload e do host: Redis escala nos quatro conjuntos, CPU varia pouco em alguns deles, memória aumenta com mais trabalho total e I/O apresenta respostas distintas. A telemetria e `INFO memory` acrescentam contexto de recursos, mas não resolvem as limitações de controle e proveniência. As conclusões devem permanecer restritas às execuções e configurações descritas.
