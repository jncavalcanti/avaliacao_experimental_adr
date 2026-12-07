# Coleta do ambiente — PC_16gb

Este guia serve para registrar as especificações do computador PC_16gb e as condições disponíveis para reproduzir ou contextualizar os benchmarks. Preencha os campos consultando o próprio PC_16gb.

## Instruções

- Registre a **data e hora da coleta** e indique se cada dado é **histórico do teste** ou apenas **atual**.
- Não use a configuração atual como prova da configuração que estava ativa durante uma rodada antiga.
- Se não houver evidência, escreva **Não registrado**. Não estime valores.
- Uma captura de tela ou saída de comando ajuda a comprovar a coleta. Remova nomes de usuário, caminhos pessoais ou outras informações que não sejam relevantes antes de compartilhar.
- Os logs do PC_16gb têm timestamps agrupados e idênticos por configuração; eles não bastam para determinar com segurança a ordem das execuções.

## O que já sabemos pelos artefatos

- Foram avaliadas três configurações: Docker VMM (4 GB), WSL2 (2 GB) e WSL2 (4 GB).
- O protocolo documenta 4 vCPUs e 4 GB para a comparação principal; confirme no PC_16gb as configurações realmente aplicadas em cada rodada.
- Há dez repetições por combinação de workload e concorrência.
- Os logs registram `sysbench 1.0.17` e `fio 3.13`.
- Os scripts usam as tags `severalnines/sysbench`, `xridge/fio` e `redis:alpine`; os logs não identificam os digests das imagens nem a versão histórica do Redis.
- Há 390 logs de benchmark no conjunto: 130 por configuração.

## 1. Identificação do computador e hardware

| Campo | Valor | Fonte / observação |
|---|---|---|
| Data e hora da coleta | A preencher | |
| Fabricante e modelo do computador | A preencher | |
| Modelo do processador | A preencher | |
| Núcleos físicos / processadores lógicos | A preencher | |
| Frequência máxima reportada | A preencher | Não confundir com frequência durante o benchmark |
| Memória RAM total instalada | A preencher | |
| Tipo, fabricante, capacidade e velocidade dos módulos de RAM | A preencher | |
| Modelo e tipo do armazenamento usado pelo host | A preencher | Importante para contextualizar o teste fio via bind mount |
| Versão do BIOS/UEFI | A preencher | |
| Virtualização habilitada no BIOS/UEFI | A preencher | Sim / Não / Não verificado |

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
| Edição do Windows (ex.: Home, Pro, Education) | A preencher | |
| Versão/build do Windows | A preencher | |
| Arquitetura do Windows | A preencher | |
| Versão do Docker Desktop | A preencher | |
| Versão do Docker CLI | A preencher | |
| Versão do Docker Engine/servidor | A preencher | |
| Backend ativo em cada cenário | A preencher | Docker VMM / WSL2 |
| Kernel Linux informado pelo Docker Engine | A preencher | |
| Versão do WSL | A preencher | |
| Versão do kernel WSL | A preencher | |
| Conteúdo de `.wslconfig` durante WSL2 2 GB | A preencher | Se houver evidência histórica |
| Conteúdo de `.wslconfig` durante WSL2 4 GB | A preencher | Se houver evidência histórica |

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

| Cenário | vCPU configuradas | RAM nominal | RAM exibida/configurada | Swap configurado | Evidência histórica disponível? |
|---|---:|---:|---:|---:|---|
| Docker VMM — 4 GB | A confirmar | 4 GB nominal | A preencher | A preencher | Sim / Não; indicar fonte |
| WSL2 — 2 GB | A confirmar | 2 GB nominal | A preencher | A preencher | Sim / Não; indicar fonte |
| WSL2 — 4 GB | A confirmar | 4 GB nominal | A preencher | A preencher | Sim / Não; indicar fonte |

Se só for possível consultar as configurações atuais, marque-as como **atuais** e não como históricas. Para WSL2, anote também se o arquivo `.wslconfig` existia e qual era seu conteúdo na época. Para Docker VMM, informe a tela de recursos do Docker Desktop e a data da captura.

## 4. Imagens e versões dos benchmarks

Os logs já permitem confirmar sysbench 1.0.17 e fio 3.13. O principal dado histórico ausente é a identificação exata das imagens usadas, especialmente a versão/digest do Redis.

| Imagem/tag usada pelo script | Versão observada nos logs | Versão/digest histórico, se houver | Digest atual no PC_16gb (não substitui o histórico) |
|---|---|---|---|
| `severalnines/sysbench:latest` | `sysbench 1.0.17` | A preencher / Não registrado | A preencher |
| `xridge/fio:latest` | `fio 3.13` | A preencher / Não registrado | A preencher |
| `redis:alpine` | Não registrada nos logs | A preencher / Não registrado | A preencher |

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
| Docker VMM — 4 GB | A preencher / Não registrado | A preencher / Não registrado | A preencher |
| WSL2 — 2 GB | A preencher / Não registrado | A preencher / Não registrado | A preencher |
| WSL2 — 4 GB | A preencher / Não registrado | A preencher / Não registrado | A preencher |

Para as condições de execução, registre somente o que for lembrado ou comprovável:

- Computador ligado à tomada e plano de energia usado:
- Outros programas, downloads ou atualizações em execução:
- Tempo de repouso ou aquecimento entre cenários:
- Temperatura/ventoinhas monitoradas:
- Outras condições relevantes:

Se algo não foi monitorado, use **Não registrado**; não tente reconstruir com base apenas nos resultados.

## 6. Resumo para enviar

Antes de enviar as informações, verifique:

- [ ] Hardware e edição/build do Windows do PC_16gb.
- [ ] Versões atuais de Docker Desktop, Engine e WSL, claramente rotuladas como atuais.
- [ ] Evidência histórica dos recursos por cenário, ou indicação explícita de que não foi preservada.
- [ ] Digest/versão Redis histórico, se disponível; caso contrário, registrar **Não registrado**.
- [ ] Datas, ordem e condições somente quando houver evidência ou lembrança confiável.
- [ ] Separação explícita entre informação histórica e estado atual.

O objetivo é documentar as limitações com transparência, não preencher campos sem evidência.
