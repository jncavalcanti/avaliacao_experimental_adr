# Workload W3: I/O-bound (fio)
# Fatores variados: quantidade de containers x concorrência (numjobs do fio).
# -Armazenamento volume (padrão): usa um volume Docker, que fica no disco virtual da VM
#                                 e mede o storage do backend.
# -Armazenamento bind:            usa uma pasta do Windows (mede também a camada de
#                                 compartilhamento de arquivos; pode falhar com --direct=1).
# A saída é JSON (IOPS, banda e percentis de latência p50/p95/p99 em clat_ns).
param(
    [Parameter(Mandatory = $true)]
    [ValidatePattern('^[a-zA-Z0-9][a-zA-Z0-9_-]*$')]
    [string]$Cenario,
    [int[]]$Containers = @(1, 2, 4),
    [int[]]$Concorrencia = @(1, 2, 4, 8),
    [int]$Repeticoes = 10,
    [ValidateSet("volume", "bind")]
    [string]$Armazenamento = "volume",
    [string]$Tamanho = "256M",
    [int]$TempoSegundos = 20,
    [int]$RampaSegundos = 5,           # aquecimento interno do fio (não entra nas estatísticas)
    [int]$ProfundidadeFila = 16,
    [switch]$SemMonitor
)

$ErrorActionPreference = "Stop"
. "$PSScriptRoot\DockerBenchmark.ps1"
$PastaResultados = Get-PastaResultados -Cenario $Cenario -Sufixo "io"
$PastaBind = Join-Path $PastaResultados "_dados_tmp"
Confirm-Imagem $ImagemFio
$img = $ImagemFio

Write-Host "=== Iniciando Workload W3: I/O-bound ($Cenario, armazenamento: $Armazenamento) ===" -ForegroundColor Cyan

for ($rep = 1; $rep -le $Repeticoes; $rep++) {
    Write-Host "--- Repetição $rep de $Repeticoes ---"
    foreach ($c in $Containers) {
        foreach ($n in $Concorrencia) {
            Write-Host "Containers: $c | numjobs por container: $n"
            $base = Join-Path $PastaResultados "io_rep_${rep}_cont_${c}_jobs_${n}"
            $mon = if ($SemMonitor) { $null } else { "${base}_host.csv" }
            $volBase = "bench_${PID}_io_${rep}_${c}_${n}"
            $volumes = if ($Armazenamento -eq "volume") { @(1..$c | ForEach-Object { "${volBase}_v$_" }) } else { @() }

            $argsMed = {
                param($i, $nome)
                if ($Armazenamento -eq "bind") {
                    $dir = Join-Path $PastaBind "${volBase}_v$i"
                    New-Item -ItemType Directory -Path $dir -Force | Out-Null
                    $mnt = "type=bind,source=" + $dir.Replace("\", "/") + ",target=/data"
                }
                else {
                    $mnt = "type=volume,source=${volBase}_v$i,target=/data"
                }
                @("--mount", $mnt, $img,
                    "--name=io_test",
                    "--filename=/data/test_file.dat",
                    "--ioengine=libaio",
                    "--rw=randrw",
                    "--bs=4k",
                    "--size=$Tamanho",
                    "--numjobs=$n",
                    "--iodepth=$ProfundidadeFila",
                    "--runtime=$TempoSegundos",
                    "--ramp_time=$RampaSegundos",
                    "--time_based",
                    "--direct=1",
                    "--group_reporting",
                    "--output-format=json")
            }.GetNewClosure()

            try {
                $res = Invoke-DockerContainers -Quantidade $c -ArgsDocker $argsMed `
                    -Prefixo $volBase -SaidaBase $base -Extensao "json" -CaminhoMonitor $mon `
                    -VolumesParaRemover $volumes `
                    -MensagemFalha "O benchmark de I/O falhou na repetição $rep ($c containers, $n jobs)."
            }
            finally {
                if (Test-Path -LiteralPath $PastaBind) { Remove-Item -LiteralPath $PastaBind -Recurse -Force -ErrorAction SilentlyContinue }
            }

            Add-ResumoExecucao -Pasta $PastaResultados -Cenario $Cenario -Workload "io" -Repeticao $rep `
                -Containers $c -Concorrencia $n -InicioSeg $res.InicioSeg -TotalSeg $res.TotalSeg
        }
    }
}

Write-Host "=== Teste de I/O concluído. Resultados: '$PastaResultados' ===" -ForegroundColor Green
