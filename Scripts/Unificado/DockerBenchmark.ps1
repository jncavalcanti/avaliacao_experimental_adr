# DockerBenchmark.ps1 - biblioteca comum dos scripts de benchmark.
# Uso: . "$PSScriptRoot\DockerBenchmark.ps1"

. "$PSScriptRoot\config.ps1"

function ConvertTo-CaminhoAbsoluto {
    param([Parameter(Mandatory = $true)][string]$Caminho)
    return $ExecutionContext.SessionState.Path.GetUnresolvedProviderPathFromPSPath($Caminho)
}

# Grava sempre em UTF-8 sem BOM, em qualquer versão do PowerShell (5.1 ou 7+).
function Write-ArquivoUtf8 {
    param(
        [Parameter(Mandatory = $true)][string]$Caminho,
        [string[]]$Linhas = @()
    )
    $abs = ConvertTo-CaminhoAbsoluto $Caminho
    [System.IO.File]::WriteAllLines($abs, [string[]]@($Linhas), (New-Object System.Text.UTF8Encoding($false)))
}

function Get-PastaResultados {
    param([string]$Cenario, [string]$Sufixo)
    $pasta = Join-Path (Get-Location).Path "resultados_${Cenario}_${Sufixo}"
    New-Item -ItemType Directory -Path $pasta -Force | Out-Null
    return $pasta
}

# Executa um programa nativo separando stdout e stderr, sem que o stderr
# vire erro terminante por causa de $ErrorActionPreference = "Stop".
function Invoke-Native {
    param(
        [Parameter(Mandatory = $true)][string]$Executable,
        [string[]]$Arguments = @()
    )
    $anterior = $ErrorActionPreference
    $stdout = New-Object System.Collections.Generic.List[string]
    $stderr = New-Object System.Collections.Generic.List[string]
    $codigo = 0
    try {
        $ErrorActionPreference = "Continue"
        & $Executable @Arguments 2>&1 | ForEach-Object {
            if ($_ -is [System.Management.Automation.ErrorRecord]) { $stderr.Add($_.ToString()) }
            else { $stdout.Add([string]$_) }
        }
        $codigo = $LASTEXITCODE
    }
    catch {
        throw "Não foi possível executar '$Executable': $($_.Exception.Message)"
    }
    finally {
        $ErrorActionPreference = $anterior
    }
    return [pscustomobject]@{
        ExitCode = $codigo
        StdOut   = $stdout.ToArray()
        StdErr   = $stderr.ToArray()
    }
}

# Mantém o nome do wrapper original. stdout vai para OutputPath; se houver
# stderr, ele vai para "<OutputPath>.stderr.txt" (assim não corrompe JSON/CSV).
function Invoke-DockerBenchmark {
    param(
        [Parameter(Mandatory = $true)][string[]]$Arguments,
        [string]$OutputPath,
        [Parameter(Mandatory = $true)][string]$FailureMessage,
        [string]$Executable = "docker"
    )
    $r = Invoke-Native -Executable $Executable -Arguments $Arguments

    if ($OutputPath) {
        Write-ArquivoUtf8 -Caminho $OutputPath -Linhas $r.StdOut
        if ($r.StdErr.Count -gt 0) {
            Write-ArquivoUtf8 -Caminho ($OutputPath + ".stderr.txt") -Linhas $r.StdErr
        }
    }
    if ($r.ExitCode -ne 0) {
        $detalhe = (@($r.StdErr) + @($r.StdOut) | Select-Object -Last 8) -join " | "
        throw "$FailureMessage (código $($r.ExitCode)). $detalhe"
    }
    return $r
}

# Baixa a imagem somente se ela ainda não existir localmente
# (evita que o download polua a primeira medição).
function Confirm-Imagem {
    param([Parameter(Mandatory = $true)][string]$Imagem)
    $r = Invoke-Native -Executable "docker" -Arguments @("image", "inspect", $Imagem)
    if ($r.ExitCode -ne 0) {
        Write-Host "Baixando imagem $Imagem ..." -ForegroundColor Yellow
        Invoke-DockerBenchmark -Arguments @("pull", $Imagem) -FailureMessage "Não foi possível baixar a imagem '$Imagem'." | Out-Null
    }
}

# ---------------------------------------------------------------------------
# Monitor de CPU/memória do HOST (RQ2). Roda em um job de segundo plano e grava
# um CSV com uma amostra por segundo. Usa CIM (independe do idioma do Windows).
# Colunas: Timestamp, HostCpuPct, HostMemUsadaMB, HostMemUsadaPct,
#          BackendMemMB (soma dos processos do backend), BackendCpuSeg (CPU acumulada).
# Dica: execute o PowerShell como Administrador para ler vmmem/vmwp.
# ---------------------------------------------------------------------------
function Start-HostMonitor {
    param(
        [Parameter(Mandatory = $true)][string]$Caminho,
        [int]$IntervaloSegundos = 1
    )
    $abs = ConvertTo-CaminhoAbsoluto $Caminho
    return Start-Job -ArgumentList $abs, $IntervaloSegundos -ScriptBlock {
        param($Arquivo, $Intervalo)
        $ci = [System.Globalization.CultureInfo]::InvariantCulture
        $nomes = @("vmmem", "vmmemWSL", "vmwp", "com.docker.backend", "Docker Desktop")
        Set-Content -LiteralPath $Arquivo -Value "Timestamp,HostCpuPct,HostMemUsadaMB,HostMemUsadaPct,BackendMemMB,BackendCpuSeg" -Encoding ASCII
        while ($true) {
            try {
                $cpu = [double](Get-CimInstance -ClassName Win32_PerfFormattedData_PerfOS_Processor -Filter "Name='_Total'").PercentProcessorTime
                $os = Get-CimInstance -ClassName Win32_OperatingSystem
                $totalMB = [double]$os.TotalVisibleMemorySize / 1024
                $usadaMB = ([double]$os.TotalVisibleMemorySize - [double]$os.FreePhysicalMemory) / 1024
                $pct = 100 * $usadaMB / $totalMB
                $procs = @(Get-Process -Name $nomes -ErrorAction SilentlyContinue)
                $memBackend = 0.0
                $cpuBackend = 0.0
                foreach ($p in $procs) {
                    $memBackend += [double]$p.WorkingSet64 / 1MB
                    try { $cpuBackend += $p.TotalProcessorTime.TotalSeconds } catch { }
                }
                $linha = (Get-Date -Format "yyyy-MM-dd HH:mm:ss.fff") + "," +
                    $cpu.ToString("F1", $ci) + "," + $usadaMB.ToString("F0", $ci) + "," +
                    $pct.ToString("F1", $ci) + "," + $memBackend.ToString("F0", $ci) + "," +
                    $cpuBackend.ToString("F1", $ci)
                Add-Content -LiteralPath $Arquivo -Value $linha -Encoding ASCII
            }
            catch { }
            Start-Sleep -Seconds $Intervalo
        }
    }
}

function Stop-HostMonitor {
    param($Job)
    if ($Job) {
        Stop-Job -Job $Job -ErrorAction SilentlyContinue
        Remove-Job -Job $Job -Force -ErrorAction SilentlyContinue
    }
}

# Registra uma linha por execução (tempo de início dos containers e tempo total).
function Add-ResumoExecucao {
    param(
        [string]$Pasta, [string]$Cenario, [string]$Workload,
        [int]$Repeticao, [int]$Containers, [int]$Concorrencia,
        [double]$InicioSeg, [double]$TotalSeg
    )
    $arq = Join-Path $Pasta "resumo_execucoes.csv"
    if (-not (Test-Path -LiteralPath $arq)) {
        Set-Content -LiteralPath $arq -Value "Cenario,Workload,Repeticao,Containers,Concorrencia,InicioSeg,TotalSeg,Timestamp" -Encoding ASCII
    }
    $ci = [System.Globalization.CultureInfo]::InvariantCulture
    $linha = "{0},{1},{2},{3},{4},{5},{6},{7}" -f $Cenario, $Workload, $Repeticao, $Containers, $Concorrencia,
        $InicioSeg.ToString("F3", $ci), $TotalSeg.ToString("F3", $ci), (Get-Date -Format "yyyy-MM-dd HH:mm:ss")
    Add-Content -LiteralPath $arq -Value $linha -Encoding ASCII
}

# ---------------------------------------------------------------------------
# Executa N containers simultaneamente (RQ3):
#   1) cria todos (docker create) - fora da janela medida
#   2) liga o monitor do host
#   3) inicia todos com um único "docker start" e espera todos terminarem
#   4) salva o log de cada container em "<SaidaBase>_ct<i>.<Extensao>"
#   5) remove containers (e volumes) mesmo em caso de erro
# $ArgsDocker é um scriptblock { param($i, $nome) ... } que devolve os argumentos
# do "docker create" depois de --name (opções, imagem e comando).
# Se SaidaBase for vazio, os logs são descartados (aquecimento).
# ---------------------------------------------------------------------------
function Invoke-DockerContainers {
    param(
        [Parameter(Mandatory = $true)][int]$Quantidade,
        [Parameter(Mandatory = $true)][scriptblock]$ArgsDocker,
        [Parameter(Mandatory = $true)][string]$Prefixo,
        [Parameter(Mandatory = $true)][string]$MensagemFalha,
        [string]$SaidaBase,
        [string]$Extensao = "txt",
        [string]$CaminhoMonitor,
        [string[]]$VolumesParaRemover = @()
    )

    $nomes = @(1..$Quantidade | ForEach-Object { "${Prefixo}_ct$_" })
    $criados = New-Object System.Collections.Generic.List[string]
    $monitor = $null

    try {
        for ($i = 1; $i -le $Quantidade; $i++) {
            $nome = $nomes[$i - 1]
            $extra = @(& $ArgsDocker $i $nome)
            Invoke-DockerBenchmark -Arguments (@("create", "--name", $nome) + $extra) `
                -FailureMessage "$MensagemFalha Falha ao criar o container '$nome'" | Out-Null
            $criados.Add($nome)
        }

        if ($CaminhoMonitor) {
            $monitor = Start-HostMonitor -Caminho $CaminhoMonitor
            Start-Sleep -Seconds 3   # amostras de repouso antes da carga
        }

        $sw = [System.Diagnostics.Stopwatch]::StartNew()
        Invoke-DockerBenchmark -Arguments (@("start") + $nomes) `
            -FailureMessage "$MensagemFalha Falha ao iniciar os containers" | Out-Null
        $inicioSeg = $sw.Elapsed.TotalSeconds

        $espera = Invoke-DockerBenchmark -Arguments (@("wait") + $nomes) `
            -FailureMessage "$MensagemFalha Falha ao aguardar os containers"
        $totalSeg = $sw.Elapsed.TotalSeconds

        Start-Sleep -Seconds 2       # amostras de repouso depois da carga
        Stop-HostMonitor $monitor
        $monitor = $null

        $codigos = @($espera.StdOut | Where-Object { $_ -match '^-?\d+$' })
        $falhas = New-Object System.Collections.Generic.List[string]
        for ($i = 1; $i -le $Quantidade; $i++) {
            $nome = $nomes[$i - 1]
            $log = Invoke-Native -Executable "docker" -Arguments @("logs", $nome)
            if ($SaidaBase) {
                $dest = "${SaidaBase}_ct$i.$Extensao"
                Write-ArquivoUtf8 -Caminho $dest -Linhas $log.StdOut
                if ($log.StdErr.Count -gt 0) { Write-ArquivoUtf8 -Caminho ($dest + ".stderr.txt") -Linhas $log.StdErr }
            }
            $cod = if ($codigos.Count -ge $i) { $codigos[$i - 1] } else { "?" }
            if ($cod -ne "0") {
                $detalhe = (@($log.StdErr) + @($log.StdOut) | Select-Object -Last 5) -join " | "
                $falhas.Add("container $nome saiu com código ${cod}: $detalhe")
            }
        }
        if ($falhas.Count -gt 0) { throw "$MensagemFalha $($falhas -join '; ')" }

        return [pscustomobject]@{ InicioSeg = $inicioSeg; TotalSeg = $totalSeg }
    }
    finally {
        Stop-HostMonitor $monitor
        if ($criados.Count -gt 0) {
            $r = Invoke-Native -Executable "docker" -Arguments (@("rm", "-f") + $criados.ToArray())
            if ($r.ExitCode -ne 0) { Write-Warning "Não foi possível remover containers: $($criados -join ', ')" }
        }
        foreach ($v in $VolumesParaRemover) {
            $r = Invoke-Native -Executable "docker" -Arguments @("volume", "rm", "-f", $v)
            if ($r.ExitCode -ne 0) { Write-Warning "Não foi possível remover o volume '$v'." }
        }
    }
}
