# Coleta do ambiente — PC_16gb

Este guia serve para registrar as especificações do computador PC_16gb e as condições disponíveis para reproduzir ou contextualizar os benchmarks. Preencha os campos consultando o próprio PC_16gb.

## Instruções

- Registre a **data e hora da coleta** e indique se cada dado é **histórico do teste** ou apenas **atual**.
- Não use a configuração atual como prova da configuração que estava ativa durante uma rodada antiga.
- Se não houver evidência contemporânea nem confirmação do autor, escreva **Não registrado**. Identifique separadamente as confirmações do autor que não aparecem nos logs; não estime valores.
- Uma captura de tela ou saída de comando ajuda a comprovar a coleta. Remova nomes de usuário, caminhos pessoais ou outras informações que não sejam relevantes antes de compartilhar.
- Os logs do PC_16gb têm timestamps agrupados e idênticos por configuração; eles não bastam para determinar com segurança a ordem das execuções.

## O que já sabemos pelos artefatos

- A árvore atual contém quatro configurações: Docker VMM (2 GB), Docker VMM (4 GB), WSL2 (2 GB) e WSL2 (4 GB). A comparação principal entre backends usa os cenários nominais de 4 GB; as duas configurações nominais de 2 GB são complementares.
- Há 520 arquivos de log `.txt`, 130 por configuração: 40 de CPU, 40 de memória, 10 de I/O e 40 de Redis. Existem também quatro arquivos `test_file.dat`, um em cada pasta de I/O; eles não são logs.
- O CSV consolidado contém 4.640 registros de dados e representa as quatro combinações de backend e memória.
- O protocolo documenta 4 vCPUs e 4 GB para a comparação principal. O autor confirma as configurações manuais usadas nas baterias, detalhadas na seção 3, mas elas não foram capturadas automaticamente nos logs.
- Há dez repetições por combinação de workload e concorrência.
- Os logs registram `sysbench 1.0.17` e `fio 3.13`.
- Os scripts usam as tags `severalnines/sysbench`, `xridge/fio` e `redis:alpine`; os logs não identificam os digests das imagens nem a versão histórica do Redis.
- Os arquivos estão organizados em 16 pastas de workload, quatro por configuração. Cada configuração tem 40 logs de CPU, 40 de memória, 10 de I/O e 40 de Redis.

Em 2026-12-06, comandos locais de consulta capturaram os dados marcados como **atuais** nas tabelas abaixo. Eles não comprovam as condições históricas das rodadas.

## 1. Identificação do computador e hardware

| Campo | Valor | Fonte / observação |
|---|---|---|
| Data e hora da coleta | 2026-12-06, aproximadamente 23:32 (-03) | Leitura atual nesta sessão |
| Fabricante e modelo do computador | Acer Aspire AG15-71P | Win32_ComputerSystem; atual |
| Modelo do processador | 13th Gen Intel Core i5-13420H | Win32_Processor; atual |
| Núcleos físicos / processadores lógicos | 8 / 12 | Win32_Processor; atual |
| Frequência máxima reportada | 2100 MHz (`MaxClockSpeed`, WMI) | Atual; não é frequência medida durante o benchmark |
| Memória RAM total instalada | 16 GiB no módulo; 16.852.705.280 bytes reportados ao sistema operacional | Win32_PhysicalMemory / Win32_ComputerSystem; atual |
| Tipo, fabricante, capacidade e velocidade dos módulos de RAM | 1 × 16 GiB; Zilia Technologies, `ZMS5WMC8C2J0B46SPG`; 5600 MHz reportados, 5200 MHz configurados | Win32_PhysicalMemory; atual |
| Modelo e tipo do armazenamento usado pelo host | NVMe SSD `NVMe HFS512GEJ9X110N`, 512.110.190.592 bytes | Get-PhysicalDisk; atual |
| Versão do BIOS/UEFI | V1.11; data reportada 2025-10-02 UTC | Win32_BIOS; atual |
| Virtualização habilitada no BIOS/UEFI | Não verificado. WMI reportou `VirtualizationFirmwareEnabled=False` e `HypervisorPresent=True`; confirmar diretamente no UEFI | Resultado atual ambíguo; não inferir o estado histórico |

Comandos de consulta no PowerShell:

```powershell
Get-CimInstance Win32_ComputerSystem |
    Select-Object Manufacturer, Model, TotalPhysicalMemory

Get-CimInstance Win32_Processor |
    Select-Object Name, NumberOfCores, NumberOfLogicalProcessors, MaxClockSpeed

Get-CimInstance Win32_PhysicalMemory |
    Select-Object Manufacturer, PartNumber, Capacity, Speed, ConfiguredClockSpeed

Get-CimInstance Win32_BIOS |
    Select-Object SMBIOSBIOSVersion, ReleaseDate
```

## 2. Windows, WSL e Docker Desktop

| Campo | Valor | Histórico do teste ou atual? |
|---|---|---|
| Edição do Windows (ex.: Home, Pro, Education) | Windows 11 Home Single Language | Atual; Win32_OperatingSystem |
| Versão/build do Windows | 10.0.26300, build 26300 (WSL reporta 10.0.26300.9974) | Atual |
| Arquitetura do Windows | 64 bits | Atual; Win32_OperatingSystem |
| Versão do Docker Desktop | 4.100.0 (246961) | Atual |
| Versão do Docker CLI | 29.9.3 | Atual |
| Versão do Docker Engine/servidor | 29.9.3 | Atual |
| Backend usado nas baterias | Docker VMM e WSL2, conforme confirmação do autor; o contexto `desktop-linux` da CLI não identifica o backend | Confirmação do autor; backend não registrado automaticamente no conteúdo dos logs |
| Kernel Linux informado pelo Docker Engine | 7.0.14-linuxkit | Atual; `docker info` |
| Versão do WSL | 3.0.5.0 | Atual; `wsl --version` |
| Versão do kernel WSL | 6.18.58.1-1 | Atual; `wsl --version` |
| Parâmetros de `.wslconfig` na bateria WSL2 2 GB | `memory=2GB`, `processors=4` | Confirmação do autor; não capturados automaticamente nos logs |
| Parâmetros de `.wslconfig` na bateria WSL2 4 GB | `memory=4GB`, `processors=4` | Confirmação do autor; não capturados automaticamente nos logs |

**Configurações confirmadas pelo autor (não capturadas automaticamente nos logs):** foram executadas duas baterias Docker VMM com 4 CPUs, uma configurada com 4 GB de memória e outra com limite de memória de 2,6 GiB e 1.024 MiB de swap nos recursos do Docker Desktop. No WSL2, foram executadas duas baterias mantendo `processors=4` no `.wslconfig`, uma com `memory=2GB` e outra com `memory=4GB`. Essa confirmação descreve os valores configurados entre baterias, mas não substitui medições automáticas por execução nem determina a data, a ordem ou a associação individual de cada log.

**Leitura atual de `.wslconfig` (2026-12-06):** o arquivo existe e contém `[wsl2]`, `memory=4GB` e `processors=4`. Essa leitura atual, isoladamente, não comprova o conteúdo histórico; as configurações por bateria foram confirmadas pelo autor acima. No momento da consulta, o Engine Docker reportou 4 CPUs e 2.683.113.472 bytes de memória (aproximadamente 2,50 GiB); essa leitura atual não deve ser atribuída a um cenário histórico específico e não informa o swap configurado em cada rodada.

Comandos de consulta no PowerShell. Para consultar o Engine e imagens, deixe o Docker Desktop aberto e em execução:

```powershell
Get-CimInstance Win32_OperatingSystem |
    Select-Object Caption, Version, BuildNumber

docker version
docker info --format 'OS={{.OperatingSystem}} Kernel={{.KernelVersion}} CPUs={{.NCPU}} MemoryBytes={{.MemTotal}}'
wsl --version
Get-Content "$env:USERPROFILE\.wslconfig" -ErrorAction SilentlyContinue
```

`docker info` descreve o Engine ativo no momento da coleta. Não comprova, sozinho, qual Engine ou limite estava ativo durante uma rodada anterior.

## 3. Recursos configurados por cenário

Preencha uma linha por configuração. Registre separadamente o valor configurado na interface/arquivo e o que o Engine reporta. Anexe ou identifique a evidência, se houver.

| Cenário | vCPU configuradas | RAM nominal | RAM exibida/configurada | Swap configurado | Fonte da configuração |
|---|---:|---:|---:|---:|---|
| Docker VMM — 2 GB | 4 CPUs, conforme confirmação do autor | 2 GB nominal no cenário/CSV | Limite configurado de 2,6 GiB | 1.024 MiB | Confirmação do autor; não capturada automaticamente nos logs |
| Docker VMM — 4 GB | 4 CPUs, conforme confirmação do autor | 4 GB | 4 GB configurados | Não informado pelo autor; não capturado nos logs | Confirmação do autor para CPU e memória |
| WSL2 — 2 GB | `processors=4`, conforme confirmação do autor | 2 GB nominal no cenário/CSV | `memory=2GB` | Não informado pelo autor; não capturado nos logs | Confirmação do autor para CPU e memória |
| WSL2 — 4 GB | `processors=4`, conforme confirmação do autor | 4 GB | `memory=4GB` | Não informado pelo autor; não capturado nos logs | Confirmação do autor para CPU e memória |

As configurações acima são confirmações do autor sobre as baterias, não capturas contemporâneas nem valores extraídos dos logs. Para uma reprodução futura, registre separadamente a tela de recursos do Docker Desktop e o conteúdo de `.wslconfig` com data e horário; não use leituras atuais como prova de valores históricos.

## 4. Imagens e versões dos benchmarks

Os logs já permitem confirmar sysbench 1.0.17 e fio 3.13. O principal dado histórico ausente é a identificação exata das imagens usadas, especialmente a versão/digest do Redis.

| Imagem/tag usada pelo script | Versão observada nos logs | Versão/digest histórico, se houver | Digest atual no PC_16gb (não substitui o histórico) |
|---|---|---|---|
| `severalnines/sysbench:latest` | `sysbench 1.0.17` | Não registrado | `sha256:64cd003bfa21eaab22f985e7b95f90d21a970229f5f628718657dd1bae669abd` |
| `xridge/fio:latest` | `fio 3.13` | Não registrado | `sha256:c58227616c9d2ef4c7d9c762a382d5921608ee3cf4b6aef7d99c4f964089d9c3` |
| `redis:alpine` | Não registrada nos logs | Não registrado | `sha256:21090af93f8324db2f0f0f4f38a7c60369d47d917e000c3423d89d2ae2883537` |

Os digests da última coluna vieram do cache local em 2026-12-06. Eles identificam as imagens disponíveis agora e não devem ser associados às rodadas antigas sem evidência contemporânea.

Para registrar o cache atual, se as imagens ainda estiverem disponíveis:

```powershell
docker image inspect severalnines/sysbench xridge/fio redis:alpine `
    --format '{{.RepoTags}} ID={{.Id}} Digests={{.RepoDigests}} Created={{.Created}}'
```

Uma inspeção feita agora informa apenas a imagem atualmente em cache. Só associe o digest a uma rodada histórica se houver registro contemporâneo que faça essa ligação.

## 5. Datas, ordem e condições das rodadas

Os arquivos do PC_16gb apresentam timestamps agrupados por configuração, sem ordem confiável por arquivo. Preencha usando anotações ou registros contemporâneos, se existirem.

| Cenário | Data/horário aproximado | Ordem dos workloads | Reinicialização entre cenários? |
|---|---|---|---|
| Docker VMM — 2 GB | Não registrado nos artefatos consultados | Não registrado | Não registrado |
| Docker VMM — 4 GB | Não registrado nos artefatos consultados | Não registrado | Não registrado |
| WSL2 — 2 GB | Não registrado nos artefatos consultados | Não registrado | Não registrado |
| WSL2 — 4 GB | Não registrado nos artefatos consultados | Não registrado | Não registrado |

Para as condições de execução, registre somente o que for lembrado ou comprovável:

- Computador ligado à tomada e plano de energia usado: Não registrado.
- Outros programas, downloads ou atualizações em execução: Não registrado.
- Tempo de repouso ou aquecimento entre cenários: Não registrado.
- Temperatura/ventoinhas monitoradas: Não registrado.
- Outras condições relevantes: Não registrado.

Se algo não foi monitorado, use **Não registrado**; não tente reconstruir com base apenas nos resultados.

## 6. Resumo para enviar

Antes de enviar as informações, verifique:

- [x] Hardware e edição/build do Windows registrados como leituras atuais; virtualização no UEFI ainda requer confirmação.
- [x] Versões atuais de Docker Desktop, Engine e WSL registradas e rotuladas como atuais.
- [x] Configurações de CPU e memória por bateria confirmadas pelo autor; valores não capturados automaticamente nos logs. Swap não informado para as baterias Docker VMM 4 GB e WSL2.
- [x] Digest/versão Redis histórico registrado como **Não registrado**; digest do cache atual separado.
- [x] Datas, ordem e condições sem evidência registradas como **Não registrado**.
- [x] Informação histórica separada explicitamente do estado atual.

O objetivo é documentar as limitações com transparência, não preencher campos sem evidência.
