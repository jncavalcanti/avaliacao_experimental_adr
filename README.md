# Avaliação experimental: Docker VMM e WSL2

Este repositório reúne benchmarks para comparar Docker VMM e WSL2 com 4 GB de memória configurada em dois computadores. Os resultados atuais incluem CPU, memória, I/O e Redis, executados com 1 ou 4 containers, cinco repetições e concorrência de 1, 2, 4 ou 8 por container. Os dados consolidados vêm dos logs atuais; os CSVs e gráficos históricos removidos não fazem parte desta análise.

## Conjuntos de logs

| Máquina | Backend | Pasta de resultados |
|---|---|---|
| PC_8gb | Docker VMM | `resultados_preliminares\PC_8gb\Docker VMM\resultados_vmm_4gb_<workload>` |
| PC_8gb | WSL2 | `resultados_preliminares\PC_8gb\WSL2\resultados_wsl2_4gb_<workload>` |
| PC_16gb | Docker VMM | `resultados_preliminares\PC_16gb\Docker VMM\resultados_docker_vmm_4gb_<workload>` |
| PC_16gb | WSL2 | `resultados_preliminares\PC_16gb\WSL2\resultados_wsl2_4gb_<workload>` |

Cada grupo contém CPU, memória, I/O e Redis. A configuração de 4 GB/4 vCPUs é definida fora dos scripts pelo Docker Desktop ou `.wslconfig`; os scripts não aplicam nem verificam esses limites. `-Cenario` apenas nomeia as pastas de saída.

## Workloads e execução

Os scripts PowerShell unificados chamam o Docker CLI. Execute-os no PowerShell a partir da pasta do backend dentro da pasta da máquina; por exemplo:

```powershell
Set-Location resultados_preliminares\PC_8gb\WSL2
& ..\..\..\Scripts\Unificado\executar_cpu_bound.ps1 -Cenario wsl2_4gb
& ..\..\..\Scripts\Unificado\executar_memory_bound.ps1 -Cenario wsl2_4gb
& ..\..\..\Scripts\Unificado\executar_io_bound.ps1 -Cenario wsl2_4gb
& ..\..\..\Scripts\Unificado\executar_redis_cloud_native.ps1 -Cenario wsl2_4gb
```

Selecione o backend desejado no Docker Desktop antes da execução. Cada script usa cinco repetições e 1 ou 4 containers; CPU e memória usam threads, fio usa jobs e Redis usa clientes por container, em níveis 1/2/4/8. A memória transfere 10.240 MiB por container. I/O usa volume Docker por padrão. Redis cria um servidor e um cliente de benchmark por instância, executa 500.000 requisições e registra `INFO memory` após o benchmark. A mesma combinação de cenário pode sobrescrever logs existentes.

## Gerar CSV e gráficos

Com Python 3, gere o CSV consolidado de todos os quatro grupos e os gráficos:

```powershell
py -3 Scripts\gerar_csv_benchmarks.py --multicontainer
py -3 Scripts\gerar_grafico_pc.py PC_8gb
py -3 Scripts\gerar_grafico_pc.py PC_16gb
```

`--suplementar` continua disponível como alias de `--multicontainer`. Os scripts de análise usam apenas a biblioteca padrão do Python.

O CSV [`resultados_4gb_multicontainer.csv`](resultados_preliminares/resultados_4gb_multicontainer.csv) reúne **93.865 linhas**, todas classificadas como 4 GB: métricas por instância, throughput e latências dos workloads, I/O de fio, resultados e latências Redis, dados numéricos de `INFO memory`, duração/início das execuções e telemetria disponível. A coluna `fase` identifica medições, amostras `antes`/`execucao`/`depois`, métricas de resumo e dados Redis posteriores ao benchmark (`pos_benchmark`). Métricas que não existem nos logs ficam ausentes, não são preenchidas com zero.

Para cada PC são gerados dois SVGs:

- [Gráfico de CPU, memória, I/O e telemetria do PC_8gb](resultados_preliminares/PC_8gb/grafico_4gb_multicontainer_pc_8gb.svg)
- [Gráfico dedicado de Redis do PC_8gb](resultados_preliminares/PC_8gb/grafico_redis_4gb_multicontainer_pc_8gb.svg)
- [Gráfico de CPU, memória, I/O e telemetria do PC_16gb](resultados_preliminares/PC_16gb/grafico_4gb_multicontainer_pc_16gb.svg)
- [Gráfico dedicado de Redis do PC_16gb](resultados_preliminares/PC_16gb/grafico_redis_4gb_multicontainer_pc_16gb.svg)

Os gráficos apresentam médias e desvios-padrão amostrais das cinco repetições. Throughput é agregado entre as instâncias na mesma execução. A telemetria exibida usa concorrência 8; o monitor não obteve amostras durante os testes curtos de memória, então essa combinação não é estimada nem plotada. CPU/memória do host incluem o sistema e outros processos, não isolam o consumo dos containers.

## Interpretação e proveniência

- Quatro containers representam quatro instâncias de benchmark. Para memória, cada instância transfere 10.240 MiB; portanto, o total de trabalho aumenta quatro vezes. Para Redis, também aumenta o número de servidores e clientes. Esses resultados não equivalem a quatro vezes mais trabalho com uma única instância.
- O I/O mede o caminho configurado pelo Docker; volume Docker e bind mount não são intercambiáveis. Não compare lotes com caminhos diferentes como se medissem apenas o desempenho do disco virtual.
- PC_8gb e PC_16gb diferem em hardware além da memória. Os resultados são descritivos dos ambientes medidos, não demonstram que a RAM isoladamente causa diferenças.
- O `resumo_execucoes.csv` do workload CPU de PC_8gb/WSL2 identifica o cenário como `wsl2_4gb`, consistente com a pasta e a configuração desta rodada.
- Não foram feitos testes de significância nem calculados intervalos de confiança. Barras de erro mostram desvio-padrão, não intervalo de confiança.

Consulte o [relatório do projeto](RELATORIO_PROJETO.md) para a metodologia, resultados resumidos e limitações, e o [guia de execução dos benchmarks](Scripts/Unificado/GUIA_EXECUCAO_BENCHMARKS.md) para os formatos de saída e parâmetros.
