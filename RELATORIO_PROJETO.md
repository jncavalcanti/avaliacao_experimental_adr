# Relatório do projeto

## 1. Visão geral

O repositório reúne automação e resultados preliminares para comparar workloads executados em WSL2 e Docker VMM. Os testes cobrem CPU, memória, I/O e Redis. Os scripts estão separados por ambiente: os scripts WSL2 identificam o cenário como `wsl2`, e os scripts Docker VMM usam `docker_vmm_4gb`. Os resultados estão organizados por plataforma e máquina.

## 2. O que foi implementado e registrado

- Oito scripts originais de benchmark: quatro em Bash e quatro em PowerShell, além dos scripts PowerShell compartilhados descritos abaixo.
- Quatro workloads:
  - **W1 — CPU:** sysbench, limite de primos 20.000, 1, 2, 4 e 8 threads.
  - **W2 — Memória:** sysbench, blocos de 1.024 KiB, transferência total de 10.240 MiB, 1, 2, 4 e 8 threads.
  - **W3 — I/O:** fio, leitura/escrita randômica, blocos de 4 KiB, arquivo de 256 MiB, dois jobs, profundidade 16 e execução de 20 segundos.
  - **Redis:** `redis-benchmark`, operações SET e GET, 100.000 requisições e concorrência de 1, 2, 4 e 8 clientes.
- Cada configuração é repetida dez vezes. Os scripts gravam saídas em arquivos separados por repetição e nível de concorrência/thread.
- O diretório `resultados_preliminares/PC_16gb` contém **520 logs**: 130 para cada configuração Docker VMM (2 GB e 4 GB) e WSL2 (2 GB e 4 GB). Cada configuração tem 40 logs de CPU, 40 de memória, 10 de I/O e 40 de Redis.
- O script `Scripts/gerar_csv_benchmarks.py` exporta os resultados de PC_16gb ou PC_8gb para CSV; `Scripts/gerar_csv_16gb.py` permanece como atalho compatível para PC_16gb.
- Os arquivos gerados são [`resultados_16gb_wsl2_vs_docker_vmm.csv`](resultados_preliminares/PC_16gb/resultados_16gb_wsl2_vs_docker_vmm.csv) e [`resultados_8gb_wsl2_2gb_4gb_vs_docker_vmm.csv`](resultados_preliminares/PC_8gb/resultados_8gb_wsl2_2gb_4gb_vs_docker_vmm.csv). Cada CSV tem **4.640 linhas**, produzidas a partir de 520 logs.
- O diretório `resultados_preliminares/PC_8gb` contém **520 logs de benchmark**: 130 para cada configuração — Docker VMM (2 GB e 4 GB) e WSL2 (2 GB e 4 GB). Cada configuração inclui 40 logs de CPU, 40 de memória, 10 de I/O e 40 de Redis.
- Os quatro scripts da pasta WSL2 foram ajustados para definir `CENARIO="wsl2"`, identificando corretamente o ambiente nos diretórios de saída.
- A pasta `Scripts/Unificado` contém um script PowerShell por workload (CPU, memória, I/O e Redis). Eles usam o Docker CLI sem selecionar o hipervisor; essa seleção permanece no Docker Desktop.

Os scripts compartilham `DockerBenchmark.ps1`, que registra `stdout` e `stderr` nos logs e usa o código de saída do Docker para identificar falhas. Assim, avisos do sysbench em `stderr` não interrompem a execução no Windows PowerShell.

Para gerar os CSVs a partir dos logs:

```powershell
py -3 Scripts\gerar_csv_benchmarks.py PC_16gb
py -3 Scripts\gerar_csv_benchmarks.py PC_8gb
```

O formato é longo (uma linha por métrica) e mantém unidade, repetição, backend e memória configurada. O PC_16gb contém Docker VMM e WSL2 com 2 GB e 4 GB; sua comparação principal entre backends usa **4 GB de RAM e 4 vCPUs**, e as configurações de 2 GB são complementares. O PC_8gb também contém Docker VMM e WSL2 com 2 GB e 4 GB, permitindo comparação entre os backends em ambos os limites nominais de memória. A rodada adicional do Docker VMM com 2 GB no PC_8gb foi configurada na interface com 2064 MiB de memória e 1024 MiB de swap; essa diferença de swap deve ser considerada ao interpretar os resultados como efeito exclusivo da RAM. Métricas que não aparecem nos logs ficam vazias, não são tratadas como zero. No I/O, largura de banda e IOPS representam o total dos dois jobs do fio; latências e percentis são identificados por job porque o log não fornece percentis agregados.

Para executar uma rodada, selecione o backend desejado no Docker Desktop, abra o PowerShell na pasta da máquina (`resultados_preliminares/PC_8gb` ou `resultados_preliminares/PC_16gb`) e chame o script com um rótulo para separar a saída. Por exemplo:

```powershell
& ..\..\Scripts\Unificado\executar_cpu_bound.ps1 -Cenario wsl2
& ..\..\Scripts\Unificado\executar_memory_bound.ps1 -Cenario wsl2
& ..\..\Scripts\Unificado\executar_io_bound.ps1 -Cenario wsl2
& ..\..\Scripts\Unificado\executar_redis_cloud_native.ps1 -Cenario wsl2
```

Para a outra rodada, selecione o outro backend no Docker Desktop e use outro rótulo, como `docker_vmm_4gb` ou `docker_vmm_2gb`. O parâmetro `-Cenario` serve apenas para nomear as pastas de resultados; ele não escolhe nem verifica o hipervisor. Cada execução cria ou sobrescreve os logs daquela configuração no diretório de trabalho atual.

## 3. Histórico registrado

O histórico Git mostra esta sequência:

1. **29/10/2026 — commit inicial:** criação do repositório.
2. **29/10/2026 — automação:** inclusão dos scripts de benchmark para WSL2 e Docker VMM.
3. **30/10/2026 — resultados preliminares:** inclusão dos logs das execuções.
4. **30/10/2026 — organização:** movimentação dos resultados para a estrutura `PC_16gb`.

## 4. Consolidação da metodologia

### Delineamento e escopo

Este é um estudo experimental comparativo de desempenho, realizado em dois computadores Windows com Docker Desktop. A unidade de comparação é o throughput de quatro workloads executados em contêineres: CPU, memória, I/O e Redis. Os resultados descrevem os hosts e as configurações testadas; não constituem uma comparação controlada de hardware, pois os dois computadores não diferem apenas pela quantidade de RAM.

As configurações disponíveis são:

| Host | Configuração | Uso na comparação |
|---|---|---|
| PC_16gb | Docker VMM, 2 GB | Análise complementar de restrição de memória |
| PC_16gb | Docker VMM, 4 GB | Comparação principal com WSL2 em 4 GB |
| PC_16gb | WSL2, 2 GB | Análise complementar de restrição de memória |
| PC_16gb | WSL2, 4 GB | Comparação principal com Docker VMM em 4 GB |
| PC_8gb | Docker VMM e WSL2, 2 GB e 4 GB | Matriz nominal 2 backends × 2 limites de memória |

A configuração principal foi registrada como 4 vCPUs e 4 GB, definidos externamente no Docker Desktop ou em `.wslconfig`. Os scripts chamam o Docker CLI, mas não aplicam nem verificam limites por `--cpus` ou `--memory`. Na rodada Docker VMM nominal de 2 GB do PC_8gb, a captura de configuração mostrou 2064 MiB de memória e 1024 MiB de swap. Portanto, essa comparação não isola o efeito da RAM sem considerar swap.

### Workloads e protocolo executado

Cada script executa dez repetições por combinação de workload e concorrência. Os níveis usados em CPU, memória e Redis são 1, 2, 4 e 8 threads/clientes. As configurações documentadas nos scripts são:

| Workload | Ferramenta e parâmetros |
|---|---|
| CPU | `sysbench`, máximo de primos 20.000; 1, 2, 4 e 8 threads. Os logs atualizados do PC_8gb registram medições de aproximadamente 30 s; os logs do PC_16gb permanecem com aproximadamente 10 s. |
| Memória | `sysbench`, blocos de 1024 KiB, total fixo de 10.240 MiB; 1, 2, 4 e 8 threads. O término ocorre ao completar o volume, portanto a duração varia e não corresponde necessariamente aos 10 s padrão. |
| I/O | `fio`, `randrw`, blocos de 4 KiB, arquivo de 256 MiB, 2 jobs, fila 16, 20 s, `time_based` e `direct=1`; dez execuções por configuração |
| Redis | `redis-benchmark`, SET e GET, 100.000 requisições, 1, 2, 4 e 8 clientes; serviço iniciado em contêiner e aguardado por 3 s antes do benchmark |

O benchmark de I/O grava em `/data/test_file.dat`, em uma pasta de resultados do host montada no contêiner por bind mount. Os contêineres Redis são removidos ao final de cada rodada. As imagens indicadas nos scripts usam tags, sem digest imutável registrado. Os logs informam `sysbench 1.0.17` e `fio 3.13`, mas não registram a versão do Redis nem os digests usados nas execuções. Em 06/12/2026 foi possível inspecionar as imagens atualmente em cache e consultar suas versões; isso não prova que os mesmos digests foram usados nas rodadas anteriores. O parâmetro `-Cenario` apenas identifica os diretórios dos logs; a seleção do backend e dos recursos é feita fora dos scripts.

Os logs de CPU do PC_8gb foram atualizados em 07/12/2026 para as quatro configurações; todas as 160 execuções registram cerca de 30 s de medição. O script atual executa antes um aquecimento separado de 5 s, com saída descartada, porque sysbench 1.0.17 não aceita `--warmup-time`; essa etapa não é registrada dentro dos logs, portanto sua execução não pode ser verificada apenas pelo conteúdo deles. Os logs de CPU do PC_16gb continuam com cerca de 10 s e sem aquecimento explícito. Assim, os dados de CPU dos dois computadores não devem ser comparados diretamente até que o PC_16gb seja repetido com o mesmo protocolo. Os workloads de memória, I/O e Redis não foram reexecutados nesta atualização.

Os logs são convertidos em CSV por configuração, repetição, concorrência/métrica, valor e unidade. Para as tabelas e gráficos, os valores são resumidos por média e desvio-padrão amostral das dez repetições. As barras de erro representam desvio-padrão; não foi aplicado teste de hipótese nem calculado intervalo de confiança. Métricas ausentes permanecem vazias no CSV.

### Dados recuperados do PC_8gb

As informações abaixo foram obtidas no próprio PC_8gb em 06/12/2026. Versões e configurações descritas como atuais não comprovam, por si só, que eram as mesmas em todas as datas de benchmark.

| Item | Informação recuperada | Limite da evidência |
|---|---|---|
| Computador | ASUS Vivobook Go E1504FA; BIOS E1504FA.310 | Consultado no PC_8gb confirmado pelo usuário |
| Processador | AMD Ryzen 5 7520U; 4 núcleos e 8 processadores lógicos; frequência máxima reportada de 2801 MHz | A frequência efetiva durante cada teste não foi registrada |
| Memória física | 8 GB instalados (7,28 GiB reconhecidos pelo Windows); dois módulos Micron de 4 GB, velocidade reportada de 5500 MHz | Estado de hardware observado atualmente |
| Windows | Windows 11 Home Single Language, build 26300.9974 | Versão atual; logs não registram a versão durante cada rodada |
| WSL | WSL 3.0.5.0, kernel 6.18.58.1-1 e WSLg 1.0.79 | Versões atuais; sem captura histórica por execução |
| Docker Desktop e CLI | Aplicativo 4.100.0 e Docker CLI 29.9.3 | Versões instaladas atualmente |
| Docker Engine atual | Servidor 29.9.3; kernel `7.0.14-linuxkit`; 4 CPUs; `MemTotal` reportado: 2.073.890.816 bytes | Consultado com o Docker Desktop ativo em 06/12/2026; não comprova a versão/recursos nas rodadas |
| Configuração WSL atual | `.wslconfig` contém `memory=4GB`; arquivo modificado em 20/11/2026 às 16:49 | A configuração de 2 GB usada antes não foi preservada em arquivo |
| Configuração Docker atual | Preferências locais indicam Docker VMM, 4 CPUs e 2064 MiB de memória | Estado consultado após as rodadas de 05/12; `MemTotal` do engine e memória configurada na interface são medidas distintas |
| Docker VMM nominal de 2 GB | Captura do Docker Desktop compartilhada durante essa rodada indicou 2064 MiB de memória e 1024 MiB de swap | Evidência disponível para essa configuração; não se estende às outras rodadas |
| Imagens atualmente em cache | `severalnines/sysbench:latest` — `sha256:64cd003bfa21eaab22f985e7b95f90d21a970229f5f628718657dd1bae669abd`; `xridge/fio:latest` — `sha256:c58227616c9d2ef4c7d9c762a382d5921608ee3cf4b6aef7d99c4f964089d9c3`; `redis:alpine` — `sha256:21090af93f8324db2f0f0f4f38a7c60369d47d917e000c3423d89d2ae2883537` | Digests observados no cache local em 06/12/2026; não há registro que os vincule às execuções históricas |
| Versões das ferramentas nas imagens atuais | `sysbench 1.0.17`, `fio 3.13`, Redis server e `redis-benchmark` 8.10.3 | Os logs confirmam sysbench/fio; a versão Redis foi consultada agora, não registrada durante os benchmarks |

Os horários de criação/modificação dos logs permitem reconstituir uma sequência aproximada no PC_8gb:

| Configuração | Data e janela registrada | Ordem aparente dos workloads |
|---|---|---|
| WSL2 2 GB | 20/11/2026, 15:44–16:15 | I/O, memória e Redis; CPU atualizado em 07/12/2026, 10:07–10:38 |
| WSL2 4 GB | 20/11/2026, 16:51–17:14 | I/O, memória e Redis; CPU atualizado em 07/12/2026, 10:47–11:11 |
| Docker VMM 4 GB | 23/11/2026, 21:13–21:38 | I/O, memória e Redis; CPU atualizado em 07/12/2026, 11:39–12:02 |
| Docker VMM 2 GB | 05/12/2026, 00:47–01:20 | I/O, memória e Redis; CPU atualizado em 07/12/2026, 11:13–11:36 |

A alteração de `.wslconfig` às 16:49 antecede a janela dos logs WSL2 não-CPU identificados como 4 GB. Os horários são metadados do sistema de arquivos e sugerem a ordem, mas não registram carga de fundo, temperatura, reinicializações, intervalo de repouso ou outras condições de controle. Também não comprovam que os arquivos não foram copiados ou movidos.

Permanecem sem confirmação histórica no PC_8gb: os limites efetivos de CPU, RAM e swap de cada execução (exceto a captura da configuração Docker VMM nominal de 2 GB), versões do Docker Desktop/WSL e digest da imagem Redis durante cada rodada, carga concorrente, estado térmico, reinicializações e intervalos entre testes. As versões e digests consultados no sistema atual não devem ser tratados como prova dos usados historicamente. Se esses dados não puderem ser recuperados de registros contemporâneos, devem permanecer como limitações, sem serem estimados.

## 5. Resultados

As tabelas abaixo foram recalculadas diretamente dos CSVs atuais. Cada célula apresenta **média (desvio-padrão amostral)** das dez repetições; CPU e memória estão agrupadas por threads, I/O mostra largura de banda agregada dos dois jobs do fio, e Redis mostra requisições por segundo. As tabelas de memória usam `escrita_throughput`, a mesma série apresentada nos gráficos. Os gráficos usam a mesma média e desvio-padrão.

### PC_16gb

O CSV e o gráfico contêm quatro séries: Docker VMM (2 GB e 4 GB) e WSL2 (2 GB e 4 GB). A comparação principal entre backends usa apenas o cenário simétrico de 4 GB de RAM e 4 vCPUs: WSL2 (4 GB) versus Docker VMM (4 GB). As duas configurações nominais de 2 GB são complementares; os limites históricos efetivamente aplicados e o swap por cenário não estão registrados no guia do PC_16gb. As barras de erro mostram o desvio-padrão amostral; os marcadores distinguem as séries. Os dois subpainéis de I/O usam escalas independentes.

![Gráfico comparativo dos benchmarks no PC_16gb](resultados_preliminares/PC_16gb/grafico_pc_16gb.svg)

Para facilitar a leitura do Redis, o gráfico dedicado separa as operações SET e GET:

![Gráfico ampliado do Redis no PC_16gb](resultados_preliminares/PC_16gb/grafico_redis_pc_16gb.svg)

### CPU — eventos por segundo

| Threads | Docker VMM (2 GB) | Docker VMM (4 GB) | WSL2 (2 GB) | WSL2 (4 GB) |
|---:|---:|---:|---:|---:|
| 1 | 1.458,2 (7,2) | 1.444,9 (4,1) | 1.397,8 (12,7) | 1.397,6 (11,3) |
| 2 | 2.828,7 (74,4) | 2.923,0 (6,0) | 2.839,3 (12,0) | 2.843,6 (8,8) |
| 4 | 4.756,1 (235,6) | 5.593,1 (181,0) | 5.212,7 (121,5) | 5.114,1 (130,3) |
| 8 | 4.686,1 (234,9) | 5.648,5 (110,5) | 5.017,0 (167,8) | 5.084,6 (190,7) |

O throughput cresce até quatro threads e praticamente satura em oito. No par principal de 4 GB, Docker VMM fica acima do WSL2 em todas as configurações; a diferença é maior com quatro e oito threads.

### Memória — MiB/s

| Threads | Docker VMM (2 GB) | Docker VMM (4 GB) | WSL2 (2 GB) | WSL2 (4 GB) |
|---:|---:|---:|---:|---:|
| 1 | 28.869,6 (679,1) | 28.382,9 (411,2) | 27.778,7 (1.249,2) | 26.781,4 (1.785,9) |
| 2 | 47.926,8 (2.706,9) | 48.580,2 (829,5) | 48.797,5 (1.732,8) | 48.918,9 (1.876,3) |
| 4 | 67.462,8 (8.738,0) | 78.232,9 (10.813,0) | 68.777,2 (7.906,4) | 75.102,8 (11.328,0) |
| 8 | 64.320,7 (7.494,4) | 76.687,3 (8.627,3) | 68.601,0 (8.707,7) | 72.955,0 (9.140,5) |

No par de 4 GB, os resultados são próximos em duas threads e Docker VMM fica acima em uma, quatro e oito. A dispersão é maior em quatro e oito threads; diferenças pequenas devem ser interpretadas com cautela.

### I/O — largura de banda por tipo de operação

| Operação | Docker VMM (2 GB) | Docker VMM (4 GB) | WSL2 (2 GB) | WSL2 (4 GB) |
|:---|---:|---:|---:|---:|
| Leitura | 227,4 (1,1) MiB/s | 239,5 (3,9) MiB/s | 9,7 (1,1) MiB/s | 9,1 (1,3) MiB/s |
| Escrita | 227,6 (0,8) MiB/s | 239,7 (3,9) MiB/s | 9,7 (1,1) MiB/s | 9,0 (1,3) MiB/s |

No par principal, Docker VMM registra cerca de 26 vezes a largura de banda do WSL2. A diferença aparece nos logs e no CSV e é compatível com as características do caminho de bind mount e da integração de cada backend; não deve ser lida como comparação isolada do disco virtual.

### Redis — requisições por segundo

| Clientes | Operação | Docker VMM (2 GB) | Docker VMM (4 GB) | WSL2 (2 GB) | WSL2 (4 GB) |
|---:|:---|---:|---:|---:|---:|
| 1 | SET | 24.404,9 (205,2) | 24.640,7 (354,6) | 24.472,4 (455,3) | 24.457,6 (397,4) |
| 1 | GET | 24.489,0 (264,3) | 24.857,5 (335,1) | 24.678,1 (480,6) | 24.845,7 (209,2) |
| 2 | SET | 46.281,6 (487,9) | 47.174,3 (482,6) | 50.814,6 (1.198,3) | 51.333,8 (922,2) |
| 2 | GET | 46.563,0 (655,1) | 47.130,8 (631,1) | 51.080,8 (1.706,6) | 51.430,2 (1.038,0) |
| 4 | SET | 133.337,1 (5.621,7) | 137.690,8 (1.976,8) | 126.765,8 (2.345,7) | 126.085,2 (2.526,5) |
| 4 | GET | 139.206,8 (3.608,1) | 142.791,3 (2.378,6) | 131.201,1 (1.670,9) | 131.712,8 (2.636,0) |
| 8 | SET | 155.365,6 (6.036,2) | 159.546,9 (3.189,0) | 144.730,3 (1.416,8) | 144.338,3 (1.660,5) |
| 8 | GET | 149.178,8 (4.409,1) | 152.808,3 (1.838,5) | 139.752,1 (2.090,8) | 140.077,0 (3.068,1) |

No par de 4 GB, as taxas são praticamente iguais com um cliente; WSL2 fica acima com dois clientes, e Docker VMM fica acima com quatro e oito. O throughput aumenta com a concorrência, mas não proporcionalmente ao número de clientes.

### PC_8gb — Docker VMM e WSL2 com 2 GB e 4 GB

O CSV e o gráfico contêm as quatro combinações: Docker VMM e WSL2 com 2 GB e 4 GB. As células mostram média (desvio-padrão amostral) das dez repetições. A configuração Docker VMM nominal de 2 GB foi indicada no Docker Desktop como 2064 MiB de memória e 1024 MiB de swap; essa diferença de swap deve ser considerada ao atribuir mudanças exclusivamente ao limite de RAM.

#### CPU — eventos por segundo

| Threads | Docker VMM (2 GB) | Docker VMM (4 GB) | WSL2 (2 GB) | WSL2 (4 GB) |
|---:|---:|---:|---:|---:|
| 1 | 796,3 (2,8) | 795,3 (2,4) | 786,7 (8,0) | 789,3 (2,9) |
| 2 | 1.548,4 (35,2) | 1.537,1 (39,2) | 1.370,9 (45,3) | 1.360,8 (35,3) |
| 4 | 1.555,6 (11,4) | 1.558,9 (10,4) | 2.527,5 (110,7) | 2.386,9 (25,6) |
| 8 | 1.559,7 (5,4) | 1.552,2 (12,6) | 2.509,5 (124,0) | 2.373,4 (26,6) |

Nos quatro cenários, o throughput cresce pouco ou praticamente satura ao passar de quatro para oito threads. No Docker VMM, a média fica perto de 1.550 eventos/s já a partir de duas threads; no WSL2, cresce mais até quatro threads. As duas configurações WSL2 ficam próximas com uma e duas threads, mas WSL2 2 GB apresenta médias cerca de 5% a 6% maiores com quatro e oito threads. Essas diferenças são descritivas e não demonstram que o limite de memória, por si só, tenha causado a variação.

#### Memória — MiB/s

| Threads | Docker VMM (2 GB) | Docker VMM (4 GB) | WSL2 (2 GB) | WSL2 (4 GB) |
|---:|---:|---:|---:|---:|
| 1 | 22.747,9 (852,9) | 24.089,7 (1.094,5) | 23.332,0 (775,0) | 22.879,2 (774,6) |
| 2 | 39.157,4 (1.393,8) | 44.278,8 (3.550,6) | 39.788,3 (3.416,3) | 36.187,0 (4.246,0) |
| 4 | 51.443,3 (3.077,8) | 69.944,0 (4.062,0) | 53.907,4 (3.644,6) | 49.547,8 (3.197,6) |
| 8 | 51.459,3 (3.420,3) | 64.606,4 (5.033,6) | 53.280,0 (3.293,0) | 50.266,7 (4.002,1) |

#### I/O — largura de banda

| Operação | Docker VMM (2 GB) | Docker VMM (4 GB) | WSL2 (2 GB) | WSL2 (4 GB) |
|:---|---:|---:|---:|---:|
| Leitura | 113,1 (4,7) MiB/s | 137,5 (9,8) MiB/s | 8,6 (0,5) MiB/s | 8,5 (0,1) MiB/s |
| Escrita | 113,3 (4,6) MiB/s | 137,7 (9,6) MiB/s | 8,6 (0,5) MiB/s | 8,5 (0,1) MiB/s |

#### Redis — requisições por segundo

| Clientes | Operação | Docker VMM (2 GB) | Docker VMM (4 GB) | WSL2 (2 GB) | WSL2 (4 GB) |
|---:|:---|---:|---:|---:|---:|
| 1 | SET | 13.386,9 (406,3) | 13.483,6 (633,4) | 7.158,1 (589,3) | 7.570,3 (168,7) |
| 1 | GET | 13.618,9 (112,8) | 13.444,8 (810,3) | 7.404,2 (539,7) | 7.791,0 (184,7) |
| 2 | SET | 34.214,9 (1.687,1) | 34.339,7 (1.742,3) | 20.857,5 (728,7) | 21.791,3 (1.016,0) |
| 2 | GET | 33.628,6 (1.964,0) | 32.013,5 (962,5) | 21.715,7 (1.700,0) | 23.111,6 (2.007,8) |
| 4 | SET | 77.090,9 (3.153,7) | 77.826,3 (2.551,3) | 39.165,0 (2.315,6) | 39.079,4 (1.144,2) |
| 4 | GET | 90.010,9 (3.666,0) | 89.188,3 (3.603,3) | 43.775,7 (2.513,0) | 42.916,5 (1.876,0) |
| 8 | SET | 101.708,8 (3.812,8) | 101.768,5 (6.411,8) | 50.981,5 (3.382,1) | 51.222,2 (3.856,2) |
| 8 | GET | 108.067,3 (3.192,6) | 106.418,9 (4.978,6) | 51.992,9 (2.715,4) | 52.960,5 (1.357,7) |

![Gráfico comparativo dos benchmarks no PC_8gb](resultados_preliminares/PC_8gb/grafico_pc_8gb.svg)

O gráfico dedicado do Redis separa SET e GET e mostra apenas as quatro configurações:

![Gráfico ampliado do Redis no PC_8gb](resultados_preliminares/PC_8gb/grafico_redis_pc_8gb.svg)

No PC_8gb, os quatro cenários permitem comparar cada backend com 2 GB e 4 GB nominais. As novas medições de CPU mostram médias quase iguais entre os limites de memória dentro do Docker VMM; no WSL2, a diferença fica em torno de 5% a 6% nas maiores concorrências. O throughput do WSL2 fica acima do Docker VMM com quatro e oito threads, enquanto as médias são próximas com uma thread. Isso substitui a leitura anterior dos resultados de CPU do PC_8gb. Para os demais workloads, no Docker VMM, reduzir de 4 GB para 2 GB acompanhou queda de 20% a 27% no throughput de memória com 4 e 8 threads e de cerca de 18% na largura de banda de I/O (113 MiB/s contra 138 MiB/s). Em Redis, as médias de 2 GB e 4 GB ficaram muito próximas, com diferenças de até 5%; interprete-as junto aos desvios-padrão. A configuração Docker VMM de 2 GB foi registrada com 1024 MiB de swap, variável que deve ser controlada ou reconhecida na comparação.

### Comparação principal — 4 GB de RAM e 4 vCPUs

A comparação entre PCs usa Docker VMM (4 GB) e WSL2 (4 GB), sem misturar WSL2 (2 GB). As medições de CPU não são comparadas entre hosts: PC_8gb registra cerca de 30 s por execução, enquanto os logs disponíveis do PC_16gb registram cerca de 10 s. Nos outros workloads, PC_16gb apresentou médias superiores em várias medições de memória e Redis; as diferenças observadas em I/O variam por backend. Esses resultados descrevem as execuções e não demonstram que a RAM, isoladamente, as causou.

## 6. Análise dos resultados

### Comparação dos backends no PC_16gb com 4 GB

- **CPU:** os logs do PC_16gb mostram Docker VMM cerca de 3% a 11% acima do WSL2 nas médias, mas essa leitura não deve ser extrapolada ao PC_8gb, onde o WSL2 apresenta médias maiores com quatro e oito threads. A diferença entre os padrões de escala é observada, mas os recursos efetivos de CPU não foram registrados por execução.
- **Memória:** os resultados ficaram próximos. Docker VMM foi aproximadamente 4% a 6% maior com 1, 4 e 8 threads, enquanto WSL2 foi menos de 1% maior com 2 threads. A dispersão nas maiores concorrências limita a força dessa comparação.
- **I/O:** Docker VMM registrou cerca de 239,5 MiB/s, contra 9,1 MiB/s no WSL2, aproximadamente 26 vezes mais. Esse resultado deve ser interpretado como desempenho do caminho de bind mount e da integração com o host, e não de um disco virtual isolado.
- **Redis:** com um cliente, os resultados foram semelhantes. Com dois, WSL2 ficou cerca de 9% acima; com quatro e oito, Docker VMM ficou aproximadamente 8% a 11% acima, dependendo da operação.

### Comparação dos limites de memória no PC_8gb

No Docker VMM, os resultados de CPU de 2 GB e 4 GB ficaram muito próximos, com médias abaixo de 1% de diferença em cada número de threads. A média também praticamente satura entre duas e oito threads. Para memória, o cenário nominal de 4 GB superou o de 2 GB em concorrências maiores, e a largura de banda de I/O ficou cerca de 18% maior. Redis também ficou próximo entre os dois limites, com diferenças médias pequenas diante da variação observada. A interface registrou 1024 MiB de swap para o Docker VMM nominal de 2 GB, então os efeitos não podem ser atribuídos unicamente à RAM.

Comparando os backends no PC_8gb em limites nominais iguais, as médias de CPU foram próximas com uma thread; com quatro e oito threads, WSL2 ficou acima do Docker VMM. O Docker VMM teve médias maiores em I/O e Redis, enquanto em memória os resultados ficaram mais próximos e a liderança variou. As comparações são descritivas; a configuração de swap registrada impede interpretar o cenário Docker VMM 2 GB como uma equivalência controlada perfeita.

### Diferenças entre os computadores

Com 4 GB nominais, não se comparam as médias de CPU entre os computadores porque as durações dos benchmarks diferem. Nas demais métricas, PC_16gb apresentou médias mais altas em várias medições de memória e Redis, mas os hosts diferem em outros fatores além da RAM. O estudo não controla nem documenta suficientemente processador, frequência, arquitetura, refrigeração, sistema operacional e carga de fundo para atribuir essas diferenças a uma característica específica.

## 7. Discussão

Os resultados mostram que a diferença entre WSL2 e Docker VMM depende do workload e da concorrência, em vez de haver um vencedor único para todos os testes. No PC_16gb, as médias de CPU e Redis favorecem Docker VMM nas maiores concorrências, enquanto Redis com dois clientes favorece WSL2. No PC_8gb, a ordenação de CPU muda: WSL2 tem médias maiores com quatro e oito threads. A memória apresenta diferenças menores e variáveis. A grande distância no I/O é relevante para o caminho medido, mas o bind mount impede generalizá-la para armazenamento interno de contêiner ou para qualquer disco virtual.

O aumento de clientes elevou o throughput Redis nos dois hosts, mas não de forma linear. Isso descreve o comportamento deste `redis-benchmark` e desta configuração de contêiner; não representa necessariamente uma aplicação Redis real, com persistência, dados, rede externa ou padrão de comandos diferentes. Da mesma forma, sysbench e fio são microbenchmarks e não medem diretamente a experiência de uma aplicação completa.

O conjunto atual permite discutir CPU, throughput de memória, I/O por bind mount e Redis local nas configurações registradas. Não há resultados de Hyper-V, benchmark de rede dedicado, escalabilidade sistemática por número de contêineres ou consumo de recursos do host. No PC_8gb, a restrição para testar Hyper-V é específica da edição: este computador usa Windows 11 Home Single Language, e a [documentação da Microsoft](https://learn.microsoft.com/en-us/windows-server/virtualization/hyper-v/get-started/install-hyper-v) informa que a função Hyper-V não pode ser instalada no Windows 11 Home. O [backend Hyper-V do Docker Desktop](https://docs.docker.com/desktop/setup/install/windows-install/) também exige edição Windows compatível e os recursos Hyper-V/Containers. Isso não significa que Hyper-V não funcione no Windows 11 em geral: edições Pro/Enterprise (e, no caso do Docker Desktop, Education) são elegíveis conforme os requisitos do produto. Docker VMM é um backend diferente e não exige a função Hyper-V. Se Hyper-V fizer parte obrigatória dos objetivos, será necessário um host com edição compatível ou atualizar a edição deste computador; caso contrário, registre a restrição e delimite o escopo.

## 8. Ameaças à validade

### Validade interna

- Os limites de CPU, RAM e swap são definidos fora dos scripts e não são verificados pelos logs. A configuração Docker VMM nominal de 2 GB no PC_8gb tinha 2064 MiB de memória e 1024 MiB de swap registrados, enquanto os limites efetivos dos demais cenários não foram verificados de forma independente.
- Os dois computadores não diferem apenas pela quantidade de memória. Diferenças de CPU, firmware, refrigeração, armazenamento, versão do sistema, configuração do Docker e carga de fundo podem afetar os resultados.
- A ordem das rodadas, estado térmico, processos concorrentes e reinicializações não estão registrados. As dez repetições podem compartilhar condições ambientais e não devem ser presumidas independentes.
- O fio usa bind mount para uma pasta do host e reutiliza o arquivo de teste no diretório do cenário. O desempenho observado inclui esse caminho de armazenamento e pode depender do backend e do estado do host.
- Redis é iniciado e aguardado por três segundos antes de cada benchmark; esse procedimento padronizado não comprova que todos os cenários chegam a um estado idêntico de aquecimento.

### Validade de construto

- sysbench, fio e redis-benchmark representam cargas sintéticas específicas. Seus resultados não equivalem automaticamente ao desempenho de aplicações reais.
- O teste de I/O não isola o disco virtual, pois utiliza bind mount; não deve ser interpretado como uma comparação pura de dispositivos ou sistemas de arquivos internos.
- O Redis é testado localmente entre contêineres, sem um benchmark de rede separado. Assim, os dados não caracterizam desempenho de rede entre máquinas.

### Validade externa

- Foram avaliados somente dois computadores, um ambiente Windows com Docker Desktop, duas tecnologias de backend e as configurações registradas.
- Os resultados não podem ser generalizados para outros modelos de CPU, sistemas operacionais, versões de Docker, cargas de produção ou outros limites de recursos sem novas medições.
- Hyper-V, número variável de contêineres e consumo de CPU/memória do host não fazem parte dos resultados atuais.

### Validade da conclusão e reprodutibilidade

- A análise apresenta médias e desvios-padrão de dez repetições, sem testes de significância ou intervalos de confiança. Desvio-padrão não é intervalo de confiança; sobreposição ou ausência de sobreposição entre barras não deve ser usada isoladamente para declarar significância.
- As imagens são referidas por tags mutáveis e suas versões/digests não foram registrados. Mudanças nas imagens entre rodadas podem limitar a reprodução exata.
- No PC_8gb, as especificações do hardware e as versões atuais de Windows/WSL/Docker foram consultadas depois das rodadas, mas os logs não provam que as mesmas versões estavam instaladas durante cada teste. Também faltam a versão/digest do Redis e registros de carga de fundo, temperatura, reinicializações e intervalos. Os comandos estão nos scripts, mas as condições históricas completas não podem ser reconstruídas apenas pelos CSVs e logs.
- Alguns grupos apresentam dispersão elevada, incluindo CPU WSL2 com duas, quatro e oito threads no PC_8gb e memória em concorrências maiores. A causa não pode ser identificada com os dados disponíveis.

Esses resultados descrevem os PCs e configurações avaliados. Para fortalecer a validade, uma nova rodada deve registrar versões e digests das imagens, configuração efetiva de CPU/RAM/swap, versões do sistema no momento do teste, ordem das execuções e condições de carga. Caso os logs sejam atualizados, regenere primeiro o CSV e depois os gráficos com `py -3 Scripts\gerar_csv_benchmarks.py PC_8gb`, `py -3 Scripts\gerar_csv_benchmarks.py PC_16gb`, `py -3 Scripts\gerar_grafico_pc.py PC_8gb` e `py -3 Scripts\gerar_grafico_pc.py PC_16gb`.

## 9. Conclusões

O projeto dispõe de dados para comparar quatro workloads em dois computadores: 520 logs e 4.640 linhas de CSV em cada máquina. No PC_16gb, a comparação principal entre backends usa 4 GB nominais, com as configurações de 2 GB como análise complementar; no PC_8gb, há uma matriz nominal de Docker VMM e WSL2 com 2 GB e 4 GB. Os resultados variam por workload e concorrência. A maior diferença observada foi no I/O do caminho de bind mount; em CPU e Redis, a liderança muda conforme host, backend e nível de concorrência. Os resultados de CPU do PC_8gb usam medições de 30 s, ao passo que os do PC_16gb usam cerca de 10 s, limitando a comparação entre hosts.

Assim, os artefatos sustentam conclusões descritivas sobre estas execuções, mas não demonstram superioridade universal de um backend nem que a quantidade de RAM, isoladamente, cause as diferenças entre PCs. O resultado de Docker VMM com 2 GB deve ser qualificado pelo swap registrado. A falta de teste estatístico, metadados completos de ambiente, benchmark de rede, Hyper-V, escala de contêineres e telemetria do host delimita o que pode ser concluído.

Para a entrega acadêmica, a metodologia, resultados, análise, discussão, ameaças à validade e conclusões estão agora explicitamente organizadas neste relatório. Antes de tratá-lo como versão final, complete os metadados listados na metodologia se ainda puder recuperá-los e confirme com o orientador se os tópicos não medidos pertencem ao escopo obrigatório. Se não pertencerem, mantenha-os como limitações e não como resultados.
