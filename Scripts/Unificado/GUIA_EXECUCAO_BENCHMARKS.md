# Scripts de benchmark Docker (WSL2 x Docker VMM)

## Arquivos
| Arquivo | Função |
|---|---|
| `config.ps1` | Imagens/versões (fixe por digest nas duas máquinas) |
| `DockerBenchmark.ps1` | Biblioteca: execução multi-container, monitor de CPU/memória do host, captura UTF-8 |
| `coletar_ambiente.ps1` | Registra hardware, SO, Docker, `.wslconfig` e digests das imagens |
| `executar_cpu_bound.ps1` | W1, sysbench CPU; aquecimento separado e histograma de latência |
| `executar_memory_bound.ps1` | W2, sysbench memory; encerra ao completar o volume configurado |
| `executar_io_bound.ps1` | W3, fio JSON; volume Docker por padrão, bind mount opcional |
| `executar_redis_cloud_native.ps1` | Redis; uma instância servidor e um cliente de benchmark por container |

## Uso
```powershell
.\coletar_ambiente.ps1        -Cenario wsl2_4gb
.\executar_cpu_bound.ps1      -Cenario wsl2_4gb
.\executar_memory_bound.ps1   -Cenario wsl2_4gb
.\executar_io_bound.ps1       -Cenario wsl2_4gb
.\executar_redis_cloud_native.ps1 -Cenario wsl2_4gb
```
Teste rápido antes da bateria completa: `-Containers 1 -Repeticoes 1`.
Os padrões atuais são `-Containers 1,4` e `-Repeticoes 5`. Execute o PowerShell como Administrador para que o monitor leia `vmmem`/`vmwp`.

## Parâmetros comuns
`-Containers 1,4` (escalabilidade), `-Repeticoes 5`, `-SemMonitor`.
Concorrência: `-Threads` (CPU/memória), `-Concorrencia` (fio, numjobs), `-Clientes` (Redis).

## Saídas (em `resultados_<cenario>_<workload>/`)
- `<exec>_ct<i>.txt|json|csv`: saída de cada container.
- `<exec>_host.csv`: amostras de CPU/memória do host e do backend, nominalmente a cada segundo: `HostCpuPct`, `HostMemUsadaMB`, `HostMemUsadaPct`, `BackendMemMB`, `BackendCpuSeg`.
- `resumo_execucoes.csv`: tempo para iniciar os containers e tempo total por execução.
- `*.stderr.txt`: só existe se o programa escreveu no stderr.
- Redis: `*_srv<j>_memoria.txt` (`info memory`).

Os logs atuais das duas máquinas e dos dois backends usam 4 GB, cinco repetições, 1 ou 4 containers e concorrência de 1, 2, 4 ou 8. Para consolidar todos os workloads e gerar os gráficos, execute da raiz do repositório:

```powershell
py -3 Scripts\gerar_csv_benchmarks.py --multicontainer
py -3 Scripts\gerar_grafico_pc.py PC_8gb
py -3 Scripts\gerar_grafico_pc.py PC_16gb
```

O monitor inclui amostras antes e depois da carga. A cadência efetiva varia com o custo das consultas ao Windows; os testes de memória são curtos demais para garantir amostras durante a execução.

## Pontos de atenção
- Antes de cada cenário, confirme que CPUs/RAM realmente aplicados são os mesmos (no WSL2 vale o `.wslconfig`, não o painel do Docker Desktop).
- Feche outros programas e use o mesmo plano de energia em todas as rodadas.
- Fixe as imagens por digest em `config.ps1` e copie o arquivo para a outra máquina.
- Para o fator memória fazer diferença, use `-TamanhoBloco` (memória) e `-Chaves`/`-TamanhoValor` (Redis).
- I/O usa volume Docker por padrão; não compare diretamente com resultados de bind mount.
- Network-bound (iperf3) não está incluído.
