# Registra hardware, SO, Docker Desktop e imagens (seção 7 do estudo).
# Rode uma vez por cenário (backend + memória):  .\coletar_ambiente.ps1 -Cenario wsl2_4gb
param(
    [Parameter(Mandatory = $true)]
    [ValidatePattern('^[a-zA-Z0-9][a-zA-Z0-9_-]*$')]
    [string]$Cenario
)

$ErrorActionPreference = "Continue"
. "$PSScriptRoot\DockerBenchmark.ps1"

$saida = Join-Path (Get-Location).Path "ambiente_${Cenario}.txt"
$linhas = New-Object System.Collections.Generic.List[string]

function Add-Secao {
    param([string]$Titulo, [string[]]$Conteudo)
    $linhas.Add("")
    $linhas.Add("=== $Titulo ===")
    foreach ($l in $Conteudo) { $linhas.Add($l) }
}

function ConvertTo-Linhas {
    param($Objeto)
    return @(($Objeto | Format-List | Out-String).Trim() -split "\r?\n")
}

Add-Secao "Cenário" @("Nome: $Cenario", "Data: $(Get-Date -Format 'yyyy-MM-dd HH:mm:ss')", "PowerShell: $($PSVersionTable.PSVersion)")

try {
    Add-Secao "Processador" (ConvertTo-Linhas (Get-CimInstance Win32_Processor | Select-Object Name, NumberOfCores, NumberOfLogicalProcessors, MaxClockSpeed))
    $cs = Get-CimInstance Win32_ComputerSystem
    Add-Secao "Memória RAM" @("Total (GB): " + [math]::Round($cs.TotalPhysicalMemory / 1GB, 2))
    Add-Secao "Armazenamento" (ConvertTo-Linhas (Get-CimInstance Win32_DiskDrive | Select-Object Model, MediaType, @{n = "TamanhoGB"; e = { [math]::Round($_.Size / 1GB) } }))
    Add-Secao "Rede (adaptadores ativos)" (ConvertTo-Linhas (Get-NetAdapter | Where-Object Status -eq "Up" | Select-Object Name, InterfaceDescription, LinkSpeed))
    Add-Secao "Sistema operacional" (ConvertTo-Linhas (Get-CimInstance Win32_OperatingSystem | Select-Object Caption, Version, BuildNumber, OSArchitecture))
    Add-Secao "Plano de energia" @((powercfg /getactivescheme) 2>&1 | ForEach-Object { "$_" })
}
catch { Add-Secao "Aviso" @("Falha ao coletar parte do hardware/SO: $($_.Exception.Message)") }

$v = Invoke-Native -Executable "docker" -Arguments @("version")
Add-Secao "docker version" (@($v.StdOut) + @($v.StdErr))
$i = Invoke-Native -Executable "docker" -Arguments @("info")
Add-Secao "docker info" (@($i.StdOut) + @($i.StdErr))

$wslcfg = Join-Path $env:USERPROFILE ".wslconfig"
if (Test-Path -LiteralPath $wslcfg) { Add-Secao ".wslconfig (limites da VM do WSL2)" (Get-Content -LiteralPath $wslcfg) }
else { Add-Secao ".wslconfig" @("(arquivo não existe: WSL2 usa os limites padrão)") }

foreach ($arq in @("settings-store.json", "settings.json")) {
    $p = Join-Path $env:APPDATA "Docker\$arq"
    if (Test-Path -LiteralPath $p) {
        $sel = Select-String -LiteralPath $p -Pattern 'memoryMiB|cpus|wslEngine|vmType|virtualization|diskSizeMiB' | ForEach-Object { $_.Line.Trim() }
        Add-Secao "Docker Desktop: $arq (chaves relevantes)" @($sel)
    }
}

$imgs = @($ImagemSysbench, $ImagemFio, $ImagemRedis)
$infoImg = @()
foreach ($m in $imgs) {
    Confirm-Imagem $m
    $r = Invoke-Native -Executable "docker" -Arguments @("image", "inspect", $m, "--format", "{{.RepoDigests}} {{.Id}}")
    $infoImg += "$m -> " + ($r.StdOut -join " ")
}
Add-Secao "Imagens Docker (use os digests em config.ps1)" $infoImg

Write-ArquivoUtf8 -Caminho $saida -Linhas $linhas.ToArray()
Write-Host "Ambiente registrado em '$saida'" -ForegroundColor Green
