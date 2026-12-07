# Avaliação experimental: Docker VMM e WSL2

Este repositório reúne scripts e resultados para comparar workloads de CPU, memória, I/O e Redis executados pelo Docker Desktop. O PC_16gb e o PC_8gb têm registros para Docker VMM (2 GB e 4 GB) e WSL2 (2 GB e 4 GB). No PC_16gb, a comparação principal entre backends usa os cenários nominais de 4 GB.

## Requisitos

- Docker Desktop instalado e em execução.
- Python 3 para gerar CSVs e gráficos. Os scripts de análise usam apenas a biblioteca padrão.
- PowerShell para executar os benchmarks no Windows.

Antes das rodadas comparativas, configure o ambiente para 4 vCPUs e a memória pretendida no Docker Desktop/`.wslconfig`. Para a rodada Docker VMM de 2 GB no PC_8gb, a configuração mostrada foi 2064 MiB de memória e 1024 MiB de swap; registre os valores efetivamente aplicados, pois swap é separado da RAM. Os scripts PowerShell **não selecionam nem verificam** o backend ou os recursos. Os comandos dos contêineres não passam `--cpus` nem `--memory`; os limites dependem da configuração externa. O parâmetro `-Cenario` apenas identifica o nome das pastas de saída.

## Scripts de benchmark

Os scripts PowerShell unificados chamam o Docker CLI. Execute-os no PowerShell a partir da pasta do backend dentro da pasta da máquina, por exemplo `resultados_preliminares\PC_8gb\WSL2` ou `resultados_preliminares\PC_8gb\Docker VMM`. Os logs são gravados no diretório de trabalho atual.

| Script | Função |
|---|---|
| `Scripts\Unificado\executar_cpu_bound.ps1` | Para cada repetição e número de threads, executa um aquecimento de CPU de 5 s (saída descartada) e registra uma medição de 30 s (`--time=30`); 10 repetições, 1, 2, 4 e 8 threads, limite de primos 20.000. O aquecimento é uma execução separada porque sysbench 1.0.17 não aceita `--warmup-time`. |
| `Scripts\Unificado\executar_memory_bound.ps1` | Executa o sysbench de memória 10 vezes para cada configuração de 1, 2, 4 e 8 threads, com blocos de 1.024 KiB e transferência total fixa de 10.240 MiB. O tempo varia conforme a execução; não é um teste de 10 s. |
| `Scripts\Unificado\executar_io_bound.ps1` | Executa fio 10 vezes para leitura/escrita aleatória, arquivo de 256 MiB, blocos de 4 KiB, dois jobs, fila de profundidade 16 e duração de 20 segundos. |
| `Scripts\Unificado\executar_redis_cloud_native.ps1` | Inicia um container Redis temporário e executa `redis-benchmark` para SET e GET, 100.000 requisições e concorrência de 1, 2, 4 e 8 clientes. O container é removido ao final de cada teste. |
| `Scripts\Unificado\DockerBenchmark.ps1` | Define a função comum `Invoke-DockerBenchmark`, que executa o Docker CLI, salva a saída no log indicado e sinaliza falhas pelo código de saída. |
| `Scripts\gerar_csv_benchmarks.py` | Processa os logs de `PC_8gb` ou `PC_16gb` e gera o CSV correspondente. |
| `Scripts\gerar_csv_16gb.py` | Atalho compatível que gera o CSV de `PC_16gb`. |
| `Scripts\gerar_grafico_pc.py` | Gera o gráfico SVG a partir do CSV de `PC_8gb` ou `PC_16gb`. |

O parâmetro obrigatório `-Cenario` aceita letras, números, hífen e sublinhado. Ele compõe os nomes das pastas `resultados_<cenario>_cpu`, `resultados_<cenario>_memoria`, `resultados_<cenario>_io` e `resultados_<cenario>_redis` dentro do diretório de trabalho atual. Uma nova execução usando o mesmo cenário pode sobrescrever os logs correspondentes.

**Atualização dos resultados de CPU:** os logs de CPU do PC_8gb foram atualizados em 07/12/2026 para as quatro configurações, com dez repetições em 1, 2, 4 e 8 threads e medições de aproximadamente 30 s. O script atual executa antes um aquecimento separado de 5 s, mas essa etapa não aparece nos logs e não pode ser verificada apenas por eles. O CSV e os gráficos do PC_8gb foram regenerados com esses dados. Os logs de CPU do PC_16gb ainda correspondem ao protocolo anterior (aproximadamente 10 s, sem aquecimento explícito); portanto, não compare diretamente os resultados de CPU entre os computadores até repetir o PC_16gb com o mesmo protocolo. As demais medições não foram alteradas. Preserve os logs antes de reexecutar, pois usar o mesmo `-Cenario` sobrescreve os arquivos.

Exemplo de execução para WSL2 com 2 GB, partindo da raiz do repositório:

```powershell
Set-Location resultados_preliminares\PC_8gb\WSL2
& ..\..\..\Scripts\Unificado\executar_cpu_bound.ps1 -Cenario wsl2_2gb
& ..\..\..\Scripts\Unificado\executar_memory_bound.ps1 -Cenario wsl2_2gb
& ..\..\..\Scripts\Unificado\executar_io_bound.ps1 -Cenario wsl2_2gb
& ..\..\..\Scripts\Unificado\executar_redis_cloud_native.ps1 -Cenario wsl2_2gb
```

Para outra configuração, altere primeiro o backend/recursos no Docker Desktop ou `.wslconfig`, mude para a pasta correspondente (`WSL2` ou `Docker VMM`) e use outro valor em `-Cenario`, como `wsl2_4gb`, `docker_vmm_4gb` ou `docker_vmm_2gb`.

## Gerar CSVs e gráficos

Execute os comandos abaixo na raiz do repositório. O gerador de CSV lê os logs de benchmark esperados para cada máquina e cria uma linha por métrica:

```powershell
py -3 Scripts\gerar_csv_benchmarks.py PC_8gb
py -3 Scripts\gerar_csv_benchmarks.py PC_16gb
```

`Scripts\gerar_csv_16gb.py` processa quatro configurações no PC_16gb — Docker VMM (2 GB e 4 GB) e WSL2 (2 GB e 4 GB) — totalizando 520 logs e 4.640 registros no CSV. `Scripts\gerar_csv_benchmarks.py` processa as mesmas quatro configurações no PC_8gb, também totalizando 520 logs e 4.640 registros no CSV.

Os CSVs contêm máquina, backend, memória configurada, workload, repetição, concorrência/threads, métrica, valor e unidade. Ambos formam uma matriz de dois backends por dois limites de memória; no PC_16gb, a comparação principal entre backends usa WSL2 e Docker VMM com 4 GB, e Docker VMM 2 GB é um cenário adicional. Métricas ausentes nos logs ficam vazias, não são convertidas em zero. No I/O, largura de banda e IOPS são agregadas entre os dois jobs do fio; latências e percentis são identificados por job.

Gere os gráficos SVG a partir dos CSVs:

```powershell
py -3 Scripts\gerar_grafico_pc.py PC_8gb
py -3 Scripts\gerar_grafico_pc.py PC_16gb
```

O gerador calcula a média e o desvio-padrão amostral das dez repetições. Marcadores distintos e um pequeno deslocamento horizontal ajudam a identificar as séries. No painel de I/O, Docker VMM e WSL2 usam escalas independentes; o zoom do WSL2 está indicado no gráfico. Além do gráfico geral, é gerado um SVG dedicado ao Redis, com SET e GET em painéis separados para facilitar a comparação. Se os logs forem atualizados, gere novamente o CSV antes dos gráficos.

## Metodologia e limitações

- A configuração de comparação principal usa 4 vCPUs e 4 GB de RAM, definida no ambiente Docker Desktop/`.wslconfig` antes das execuções, não por flags nos comandos dos contêineres. A rodada adicional Docker VMM de 2 GB no PC_8gb foi configurada com 2064 MiB de memória e 1024 MiB de swap, conforme a interface do Docker Desktop. O CSV registra o cenário nominal, mas não captura telemetria independente dos limites efetivos; diferenças de swap devem ser consideradas ao interpretar o efeito da memória.
- O script de CPU executa um aquecimento independente de 5 s (sem gravar essa saída no log) e registra uma medição sysbench de 30 s. Essa execução preliminar é usada porque a versão 1.0.17 não aceita `--warmup-time`. Os logs atuais de CPU do PC_8gb registram medições próximas de 30 s; os logs de CPU do PC_16gb permanecem no protocolo anterior, de aproximadamente 10 s e sem aquecimento explícito. Essa diferença impede uma comparação direta de CPU entre os computadores.
- O PC_16gb também contém logs para Docker VMM nominal de 2 GB. Os limites de RAM, swap e CPU efetivamente aplicados nesse cenário não estão registrados nos artefatos consultados; não devem ser inferidos do nome da pasta ou do CSV.
- O PC_8gb foi identificado como um ASUS Vivobook Go E1504FA com Ryzen 5 7520U e 8 GB de RAM. O relatório registra também as versões atuais de Windows/WSL/Docker desse computador, distinguindo-as das versões históricas não registradas nos logs.
- O fio grava com I/O direto em `/data/test_file.dat`, dentro do diretório de resultados do host montado no contêiner por bind mount ([script de I/O](Scripts/Unificado/executar_io_bound.ps1)). Assim, os resultados incluem o comportamento desse caminho de armazenamento e do backend; a diferença acentuada observada é compatível com essa integração e não representa uma medição isolada do disco virtual. No PC_16gb, a média do cenário principal é aproximadamente 239,5 MiB/s no Docker VMM e 9,1 MiB/s no WSL2; no PC_8gb, aproximadamente 137,5 e 8,5 MiB/s.
- Os logs registram `sysbench 1.0.17` e `fio 3.13`, mas o script Redis utiliza `redis:alpine` sem fixar o digest nem registrar a versão do Redis. Os horários dos arquivos permitem estimar a ordem das rodadas do PC_8gb, mas são metadados do sistema de arquivos, não um registro completo das condições de teste.
- As tabelas do relatório apresentam média (desvio-padrão amostral) para dez repetições. Nos novos resultados de CPU do PC_8gb, o Docker VMM praticamente não aumenta o throughput após duas threads, enquanto o WSL2 cresce até quatro threads; os logs não registram os recursos efetivamente disponíveis em cada execução, portanto não permitem atribuir essa diferença a uma causa específica. Diferenças pequenas devem ser interpretadas considerando a dispersão.

Arquivos gerados:

- [`PC_8gb CSV`](resultados_preliminares/PC_8gb/resultados_8gb_wsl2_2gb_4gb_vs_docker_vmm.csv)
- [`PC_8gb gráfico`](resultados_preliminares/PC_8gb/grafico_pc_8gb.svg)
- [`PC_8gb Redis`](resultados_preliminares/PC_8gb/grafico_redis_pc_8gb.svg)
- [`PC_16gb CSV`](resultados_preliminares/PC_16gb/resultados_16gb_wsl2_vs_docker_vmm.csv)
- [`PC_16gb gráfico`](resultados_preliminares/PC_16gb/grafico_pc_16gb.svg)
- [`PC_16gb Redis`](resultados_preliminares/PC_16gb/grafico_redis_pc_16gb.svg)

Para registrar as especificações do PC_16gb e distinguir dados atuais dos dados históricos dos testes, use o [guia de coleta do ambiente](resultados_preliminares/PC_16gb/GUIA_COLETA_AMBIENTE_PC_16GB.md).

## Funções internas dos scripts Python

### `gerar_csv_benchmarks.py`

| Função | Responsabilidade |
|---|---|
| `read_log` | Lê logs UTF-8/UTF-16 e normaliza as quebras de linha. |
| `number_or_none` | Converte um valor opcional para número, preservando a ausência como `None`. |
| `sysbench_threads` | Obtém o número de threads da saída do sysbench ou do nome do arquivo. |
| `sysbench_repetition` | Obtém o número da repetição a partir do nome do log. |
| `add_metric` | Acrescenta uma linha de métrica com máquina, configuração, workload, valor e unidade. |
| `add_percentiles` | Acrescenta as métricas de percentis disponíveis (p50, p95 e p99). |
| `parse_sysbench_latency` | Extrai latências mínima, média e máxima e percentis do sysbench. |
| `parse_cpu` | Extrai throughput e latências do benchmark de CPU. |
| `parse_memory` | Extrai throughput e latências do benchmark de memória. |
| `parse_fio_iops` | Extrai IOPS de uma seção de job do fio e normaliza sufixos de escala. |
| `parse_fio_section` | Extrai largura de banda, IOPS, latência e percentis de um job fio; normaliza unidades. |
| `fio_bandwidth_mib_per_second` | Extrai do resumo agregado do fio a largura de banda em MiB/s. |
| `parse_io` | Processa os jobs de I/O, agrega largura de banda/IOPS e registra latências por job. |
| `parse_redis` | Extrai throughput e latências das operações SET e GET. |
| `numeric_sort_key` | Ordena nomes de logs numericamente, evitando a ordenação textual incorreta das repetições. |
| `collect_rows` | Localiza os logs das configurações e workloads e os encaminha ao parser correspondente. |
| `main` | Lê a opção de máquina, gera o CSV e informa arquivos e linhas processados. |

### `gerar_grafico_pc.py`

| Função | Responsabilidade |
|---|---|
| `average` | Calcula média e desvio-padrão amostral dos valores de uma série. |
| `load_csv_rows` | Lê o CSV, verifica as colunas obrigatórias e a máquina selecionada. |
| `available_platforms` | Seleciona as séries presentes no CSV e exige as séries principais do PC_16gb. |
| `capture_metric` | Seleciona uma métrica/configuração e valida que existem dez repetições sem duplicatas. |
| `collect_data` | Organiza os dados do CSV por workload, plataforma, concorrência e operação. |
| `number` | Formata números para rótulos e eixos do gráfico. |
| `text` | Gera texto SVG escapando caracteres especiais. |
| `line` | Gera um elemento de linha SVG, opcionalmente tracejada. |
| `circle` | Gera o marcador circular usado no gráfico. |
| `marker` | Gera marcador circular, quadrado, triangular ou em losango. |
| `marker_shape` | Associa a forma do marcador à plataforma/configuração. |
| `panel_base` | Desenha o fundo, eixos, grade, rótulos e posições do eixo X de um painel. |
| `draw_error_bar` | Desenha a barra de erro de um desvio-padrão. |
| `add_legend` | Desenha a legenda de cores, marcadores e tipos de linha. |
| `draw_lines` | Desenha as séries de CPU, memória e Redis, incluindo médias e barras de erro. |
| `render_redis` | Gera um gráfico Redis dedicado com painéis separados para SET e GET. |
| `draw_io_subplot` | Desenha um conjunto de barras de I/O com a escala e os rótulos do painel. |
| `draw_io` | Divide o I/O em painéis Docker VMM e WSL2 com escalas apropriadas para leitura. |
| `render` | Monta o SVG completo com os quatro workloads e as legendas. |
| `print_summary` | Exibe no terminal as médias das métricas representadas. |

## Estrutura dos resultados

Os resultados estão organizados por máquina e backend. Dentro de cada pasta de backend, os logs ficam em diretórios nomeados `resultados_<cenario>_<workload>`; por exemplo, `resultados_docker_vmm_2gb_cpu` e `resultados_wsl2_4gb_redis`. Cada diretório reúne os logs das dez repetições daquele workload e cenário.

```text
resultados_preliminares/
├── PC_16gb/
│   ├── Docker VMM/                 # logs Docker VMM (4 GB)
│   ├── WSL2/                       # logs WSL2 (2 GB e 4 GB)
│   ├── resultados_16gb_wsl2_vs_docker_vmm.csv
│   ├── grafico_pc_16gb.svg
│   ├── grafico_redis_pc_16gb.svg
│   └── GUIA_COLETA_AMBIENTE_PC_16GB.md
└── PC_8gb/
    ├── Docker VMM/                 # logs Docker VMM (2 GB e 4 GB)
    ├── WSL2/                       # logs WSL2 (2 GB e 4 GB)
    ├── resultados_8gb_wsl2_2gb_4gb_vs_docker_vmm.csv
    ├── grafico_pc_8gb.svg
    └── grafico_redis_pc_8gb.svg
```

Por exemplo, `PC_8gb\Docker VMM` contém diretórios de logs separados para Docker VMM de 2 GB e 4 GB; `PC_8gb\WSL2` contém diretórios separados para WSL2 de 2 GB e 4 GB.

O PC_16gb e o PC_8gb contêm 520 logs de benchmark cada: 130 por configuração nas quatro configurações disponíveis, distribuídos em 40 logs de CPU, 40 de memória, 10 de I/O e 40 de Redis. Cada CSV contém 4.640 registros. O relatório consolidado, com metodologia, resultados, análise, discussão, ameaças à validade e conclusões, está em [`RELATORIO_PROJETO.md`](RELATORIO_PROJETO.md).
