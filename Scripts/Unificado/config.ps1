# config.ps1 - imagens e versões usadas nos benchmarks.
#
# IMPORTANTE (seção 7.5 do estudo): fixe as versões para as duas máquinas.
# 1) Rode uma vez  .\coletar_ambiente.ps1 -Cenario teste  e veja os digests no arquivo gerado.
# 2) Troque as linhas abaixo por referências com digest, por exemplo:
#      $ImagemSysbench = "severalnines/sysbench@sha256:xxxxxxxx..."
# 3) Copie este mesmo config.ps1 para a outra máquina.

$ImagemSysbench = "severalnines/sysbench:latest"
$ImagemFio      = "xridge/fio:latest"
$ImagemRedis    = "redis:7.4-alpine"
