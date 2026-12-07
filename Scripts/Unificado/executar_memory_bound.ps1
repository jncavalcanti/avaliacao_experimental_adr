# Workload W2: Memory-bound (sysbench memory)
# Fatores variados: quantidade de containers x threads por container.
# Para o fator "quantidade de RAM" (2 GB x 4 GB) ter efeito, aumente -TamanhoBloco
# (cada thread aloca um bloco): ex. -TamanhoBloco 256MiB com 8 threads x 4 containers
# pressiona uma VM de 2 GB. Registre o valor usado no relatório.
param(
    [Parameter(Mandatory = $true)]
    [ValidatePattern('^[a-zA-Z0-9][a-zA-Z0-9_-]*$')]
    [string]$Cenario,
    [int[]]$Containers = @(1, 2, 4),
    [int[]]$Threads = @(1, 2, 4, 8),
    [int]$Repeticoes = 10,
    [string]$TamanhoBloco = "1024KiB",
    [string]$TamanhoTotal = "10240MiB",
    [switch]$SemAquecimento,
    [switch]$SemMonitor
)

$ErrorActionPreference = "Stop"
. "$PSScriptRoot\DockerBenchmark.ps1"
$PastaResultados = Get-PastaResultados -Cenario $Cenario -Sufixo "memoria"
Confirm-Imagem $ImagemSysbench
$img = $ImagemSysbench

Write-Host "=== Iniciando Workload W2: Memory-bound ($Cenario) ===" -ForegroundColor Cyan

for ($rep = 1; $rep -le $Repeticoes; $rep++) {
    Write-Host "--- Repetição $rep de $Repeticoes ---"
    foreach ($c in $Containers) {
        foreach ($t in $Threads) {
            Write-Host "Containers: $c | Threads por container: $t"
            $base = Join-Path $PastaResultados "memoria_rep_${rep}_cont_${c}_threads_${t}"
            $mon = if ($SemMonitor) { $null } else { "${base}_host.csv" }

            if (-not $SemAquecimento) {
                $argsAquec = {
                    param($i, $nome)
                    @($img, "sysbench", "memory", "--memory-block-size=$TamanhoBloco", "--memory-total-size=1024MiB", "--threads=$t", "--time=0", "run")
                }.GetNewClosure()
                Invoke-DockerContainers -Quantidade $c -ArgsDocker $argsAquec `
                    -Prefixo "bench_${PID}_memaq_${rep}_${c}_${t}" `
                    -MensagemFalha "O aquecimento de memória falhou na repetição $rep ($c containers, $t threads)." | Out-Null
            }

            # --time=0: sem limite de tempo; o teste só termina ao transferir TamanhoTotal
            # (o padrão do sysbench é 10 s e poderia truncar o teste em configurações lentas).
            $argsMed = {
                param($i, $nome)
                @($img, "sysbench", "memory", "--memory-block-size=$TamanhoBloco", "--memory-total-size=$TamanhoTotal", "--threads=$t", "--time=0", "run")
            }.GetNewClosure()
            $res = Invoke-DockerContainers -Quantidade $c -ArgsDocker $argsMed `
                -Prefixo "bench_${PID}_mem_${rep}_${c}_${t}" -SaidaBase $base -CaminhoMonitor $mon `
                -MensagemFalha "O benchmark de memória falhou na repetição $rep ($c containers, $t threads)."

            Add-ResumoExecucao -Pasta $PastaResultados -Cenario $Cenario -Workload "memoria" -Repeticao $rep `
                -Containers $c -Concorrencia $t -InicioSeg $res.InicioSeg -TotalSeg $res.TotalSeg
        }
    }
}

Write-Host "=== Teste de memória concluído. Resultados: '$PastaResultados' ===" -ForegroundColor Green
