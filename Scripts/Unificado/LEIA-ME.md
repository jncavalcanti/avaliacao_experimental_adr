# Scripts de benchmark Docker (WSL2 x Hyper-V x Docker VMM)

## Arquivos
| Arquivo | Função |
|---|---|
| `config.ps1` | Imagens/versões (fixe por digest nas duas máquinas) |
| `DockerBenchmark.ps1` | Biblioteca: execução multi-container, monitor de CPU/memória do host, captura UTF-8 |
| `coletar_ambiente.ps1` | Registra hardware, SO, Docker, `.wslconfig` e digests das imagens |
| `executar_cpu_bound.ps1` | W1, sysbench cpu |
| `executar_memory_bound.ps1` | W2, sysbench memory |
| `executar_io_bound.ps1` | W3, fio (JSON, volume Docker por padrão) |
| `executar_redis_cloud_native.ps1` | Redis (servidor + redis-benchmark em containers separados) |

## Uso
```powershell
.\coletar_ambiente.ps1        -Cenario wsl2_4gb
.\executar_cpu_bound.ps1      -Cenario wsl2_4gb
.\executar_memory_bound.ps1   -Cenario wsl2_4gb
.\executar_io_bound.ps1       -Cenario wsl2_4gb
.\executar_redis_cloud_native.ps1 -Cenario wsl2_4gb
```
Teste rápido antes da bateria completa: `-Containers 1 -Repeticoes 1`.
Execute o PowerShell como Administrador para que o monitor leia `vmmem`/`vmwp`.

## Parâmetros comuns
`-Containers 1,2,4` (RQ3), `-Repeticoes 10`, `-SemMonitor`.
Concorrência: `-Threads` (CPU/memória), `-Concorrencia` (fio, numjobs), `-Clientes` (Redis).

## Saídas (em `resultados_<cenario>_<workload>/`)
- `<exec>_ct<i>.txt|json|csv`: saída de cada container.
- `<exec>_host.csv`: CPU/memória do host por segundo (RQ2): `HostCpuPct`, `HostMemUsadaMB`, `BackendMemMB`, `BackendCpuSeg`.
- `resumo_execucoes.csv`: tempo para iniciar os containers e tempo total por execução.
- `*.stderr.txt`: só existe se o programa escreveu no stderr.
- Redis: `*_srv<j>_memoria.txt` (`info memory`).

## Pontos de atenção
- Antes de cada cenário, confirme que CPUs/RAM realmente aplicados são os mesmos (no WSL2 vale o `.wslconfig`, não o painel do Docker Desktop).
- Feche outros programas e use o mesmo plano de energia em todas as rodadas.
- Fixe as imagens por digest em `config.ps1` e copie o arquivo para a outra máquina.
- Para o fator memória fazer diferença, use `-TamanhoBloco` (memória) e `-Chaves`/`-TamanhoValor` (Redis).
- Network-bound (iperf3) não está incluído.
