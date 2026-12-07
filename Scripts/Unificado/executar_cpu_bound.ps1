# Workload W1: CPU-bound (sysbench cpu)
# Fatores variados: quantidade de containers (-Containers) x threads por container (-Threads).
# Exemplo:  .\executar_cpu_bound.ps1 -Cenario wsl2_4gb
#           .\executar_cpu_bound.ps1 -Cenario wsl2_4gb -Containers 1 -Repeticoes 2   (teste rápido)
param(
    [Parameter(Mandatory = $true)]
    [ValidatePattern('^[a-zA-Z0-9][a-zA-Z0-9_-]*$')]
    [string]$Cenario,
    [int[]]$Containers = @(1, 2, 4),
    [int[]]$Threads = @(1, 2, 4, 8),
    [int]$Repeticoes = 10,
    [int]$TempoSegundos = 30,          # duração da medição
    [int]$AquecimentoSegundos = 5,     # 0 desativa
    [int]$Eventos = 0,                 # >0: roda N eventos (--time=0) e mede o tempo de execução
    [switch]$SemMonitor                # não coleta CPU/memória do host
)

$ErrorActionPreference = "Stop"
. "$PSScriptRoot\DockerBenchmark.ps1"
$PastaResultados = Get-PastaResultados -Cenario $Cenario -Sufixo "cpu"
Confirm-Imagem $ImagemSysbench
$img = $ImagemSysbench

Write-Host "=== Iniciando Workload W1: CPU-bound ($Cenario) ===" -ForegroundColor Cyan

for ($rep = 1; $rep -le $Repeticoes; $rep++) {
    Write-Host "--- Repetição $rep de $Repeticoes ---"
    foreach ($c in $Containers) {
        foreach ($t in $Threads) {
            Write-Host "Containers: $c | Threads por container: $t"
            $base = Join-Path $PastaResultados "cpu_rep_${rep}_cont_${c}_threads_${t}"
            $mon = if ($SemMonitor) { $null } else { "${base}_host.csv" }
            $limite = if ($Eventos -gt 0) { @("--time=0", "--events=$Eventos") } else { @("--time=$TempoSegundos") }

            if ($AquecimentoSegundos -gt 0) {
                Write-Host "  Aquecimento por $AquecimentoSegundos s..."
                $argsAquec = {
                    param($i, $nome)
                    @($img, "sysbench", "cpu", "--cpu-max-prime=20000", "--threads=$t", "--time=$AquecimentoSegundos", "run")
                }.GetNewClosure()
                Invoke-DockerContainers -Quantidade $c -ArgsDocker $argsAquec `
                    -Prefixo "bench_${PID}_cpuaq_${rep}_${c}_${t}" `
                    -MensagemFalha "O aquecimento de CPU falhou na repetição $rep ($c containers, $t threads)." | Out-Null
            }

            $argsMed = {
                param($i, $nome)
                @($img, "sysbench", "cpu", "--cpu-max-prime=20000", "--threads=$t") + $limite + @("--histogram=on", "run")
            }.GetNewClosure()
            $res = Invoke-DockerContainers -Quantidade $c -ArgsDocker $argsMed `
                -Prefixo "bench_${PID}_cpu_${rep}_${c}_${t}" -SaidaBase $base -CaminhoMonitor $mon `
                -MensagemFalha "O benchmark de CPU falhou na repetição $rep ($c containers, $t threads)."

            Add-ResumoExecucao -Pasta $PastaResultados -Cenario $Cenario -Workload "cpu" -Repeticao $rep `
                -Containers $c -Concorrencia $t -InicioSeg $res.InicioSeg -TotalSeg $res.TotalSeg
        }
    }
}

Write-Host "=== Teste de CPU concluído. Resultados: '$PastaResultados' ===" -ForegroundColor Green
