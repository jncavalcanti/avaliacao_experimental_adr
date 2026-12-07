# Carga cloud-native: Redis (redis-benchmark)
# Fatores variados: quantidade de instâncias Redis (-Containers; cada uma com seu cliente
# redis-benchmark em outro container) x clientes simultâneos por instância (-Clientes).
# A saída é CSV (rps, latência média, p50, p95, p99...), além de "info memory" de cada servidor.
# Para pressionar a memória (fator 2 GB x 4 GB), aumente -Chaves e -TamanhoValor
# (ex.: -Chaves 1000000 -TamanhoValor 1024 ~ 1 GB por instância).
param(
    [Parameter(Mandatory = $true)]
    [ValidatePattern('^[a-zA-Z0-9][a-zA-Z0-9_-]*$')]
    [string]$Cenario,
    [int[]]$Containers = @(1, 2, 4),
    [int[]]$Clientes = @(1, 2, 4, 8),
    [int]$Repeticoes = 10,
    [int]$Requisicoes = 500000,
    [int]$Chaves = 200000,             # espaço de chaves aleatórias (-r)
    [int]$TamanhoValor = 512,          # bytes por valor (-d)
    [switch]$SemAquecimento,
    [switch]$SemMonitor
)

$ErrorActionPreference = "Stop"
. "$PSScriptRoot\DockerBenchmark.ps1"
$PastaResultados = Get-PastaResultados -Cenario $Cenario -Sufixo "redis"
Confirm-Imagem $ImagemRedis
$img = $ImagemRedis

function Wait-Redis {
    param([string]$Container, [int]$TentativasMax = 30)
    for ($i = 0; $i -lt $TentativasMax; $i++) {
        $r = Invoke-Native -Executable "docker" -Arguments @("exec", $Container, "redis-cli", "ping")
        if ($r.ExitCode -eq 0 -and (($r.StdOut -join "") -match "PONG")) { return }
        Start-Sleep -Seconds 1
    }
    throw "O Redis '$Container' não respondeu ao ping em $TentativasMax s."
}

$rede = "bench_net_$PID"
Write-Host "=== Iniciando Workload Redis ($Cenario) ===" -ForegroundColor Cyan
Invoke-DockerBenchmark -Arguments @("network", "create", $rede) -FailureMessage "Não foi possível criar a rede '$rede'." | Out-Null

try {
    for ($rep = 1; $rep -le $Repeticoes; $rep++) {
        Write-Host "--- Repetição $rep de $Repeticoes ---"
        foreach ($c in $Containers) {
            foreach ($k in $Clientes) {
                Write-Host "Instâncias Redis: $c | Clientes por instância: $k"
                $prefixo = "bench_${PID}_redis_${rep}_${c}_${k}"
                $base = Join-Path $PastaResultados "redis_rep_${rep}_cont_${c}_clientes_${k}"
                $mon = if ($SemMonitor) { $null } else { "${base}_host.csv" }
                $servidores = @(1..$c | ForEach-Object { "${prefixo}_srv$_" })

                try {
                    # Persistência praticamente desativada (save muito raro) para evitar BGSAVE durante a medição.
                    foreach ($srv in $servidores) {
                        Invoke-DockerBenchmark -Arguments @("run", "-d", "--name", $srv, "--network", $rede, $img,
                            "redis-server", "--save", "3600", "1000000000", "--appendonly", "no") `
                            -FailureMessage "Não foi possível iniciar o servidor Redis '$srv'." | Out-Null
                    }
                    foreach ($srv in $servidores) { Wait-Redis -Container $srv }

                    if (-not $SemAquecimento) {
                        $argsAquec = {
                            param($i, $nome)
                            @("--network", $rede, $img, "redis-benchmark", "-h", $servidores[$i - 1], "-p", "6379",
                                "-n", "50000", "-c", "$k", "-t", "set,get", "-r", "$Chaves", "-d", "$TamanhoValor", "-q")
                        }.GetNewClosure()
                        Invoke-DockerContainers -Quantidade $c -ArgsDocker $argsAquec -Prefixo "${prefixo}_aq" `
                            -MensagemFalha "O aquecimento do Redis falhou na repetição $rep." | Out-Null
                    }

                    $argsMed = {
                        param($i, $nome)
                        @("--network", $rede, $img, "redis-benchmark", "-h", $servidores[$i - 1], "-p", "6379",
                            "-n", "$Requisicoes", "-c", "$k", "-t", "set,get", "-r", "$Chaves", "-d", "$TamanhoValor", "--csv")
                    }.GetNewClosure()
                    $res = Invoke-DockerContainers -Quantidade $c -ArgsDocker $argsMed -Prefixo "${prefixo}_cli" `
                        -SaidaBase $base -Extensao "csv" -CaminhoMonitor $mon `
                        -MensagemFalha "O benchmark Redis falhou na repetição $rep ($c instâncias, $k clientes)."

                    for ($j = 1; $j -le $c; $j++) {
                        Invoke-DockerBenchmark -Arguments @("exec", $servidores[$j - 1], "redis-cli", "info", "memory") `
                            -OutputPath "${base}_srv${j}_memoria.txt" `
                            -FailureMessage "Não foi possível ler o info memory do Redis." | Out-Null
                    }

                    Add-ResumoExecucao -Pasta $PastaResultados -Cenario $Cenario -Workload "redis" -Repeticao $rep `
                        -Containers $c -Concorrencia $k -InicioSeg $res.InicioSeg -TotalSeg $res.TotalSeg
                }
                finally {
                    $r = Invoke-Native -Executable "docker" -Arguments (@("rm", "-f") + $servidores)
                    if ($r.ExitCode -ne 0) { Write-Warning "Não foi possível remover os servidores Redis: $($servidores -join ', ')" }
                }
            }
        }
    }
}
finally {
    Invoke-Native -Executable "docker" -Arguments @("network", "rm", $rede) | Out-Null
}

Write-Host "=== Teste Redis concluído. Resultados: '$PastaResultados' ===" -ForegroundColor Green
