# Decisões da auditoria da coorte original

A análise usa a coorte original. São 25.464 adultos na internação índice, com exclusão de 292 óbitos nessa internação e 239 altas posteriores ao corte. O denominador é de 24.933 altas com vida até 30/09/2024.

O procedimento foi identificado em qualquer linha da AIH pelos códigos SIGTAP `0406030030`, `0406030022`, `0406010935`, `0406030049`, `0406030014`, `0406010927`, `0406010951`, `0406010943` e `0406010811`. A primeira AIH foi selecionada pela data de admissão e, em caso de empate, pelo menor `atendimento_id`. A coorte inclui a plástica valvar combinada encontrada pela regra original. A busca por um procedimento anterior está limitada à janela desde 2022.

## Registro prévio

Tabulação conferida nos Parquet, com as contagens intermediárias corrigidas em relação ao PDF do double check.

| Histórico cardiometabólico antes de 2022 | Sem SIA BI/AM/AQ em 365 dias | Com SIA BI/AM/AQ em 365 dias |
|---|---:|---:|
| Sem registro | 3.270 | 14.702 |
| Com registro | 916 | 6.045 |

A definição oficial exige simultaneamente zero no campo `n_datas_evento_cardiometabolico_antes_2022` e ausência de SIA BI, AM ou AQ a partir de 365 dias antes da admissão índice até a véspera. No SIA, a data representa o primeiro dia da competência. A regra pode incluir a competência do mês índice. Com 12 competências completas antes desse mês, a reclassificação produz 5.664 pacientes sem registro usando BI, AM e AQ ou 4.682 usando todas as sub-bases do SIA.

## Reinternação e óbito hospitalar

- **Reinternação registrada.** Nova AIH com CID-10 principal I00–I99, do dia seguinte à alta até o limite da janela. A contagem oficial reproduziu 2.355 eventos em 30 dias e 6.570 em 365 dias. Na sensibilidade a partir do dia 2, foram 1.734 e 6.076. A inclusão do dia da alta gerou 8.039 em 365 dias na reconstrução e 7.959 no double check. A variante do dia da alta requer reconciliação.
- **Indicador descritivo de óbito.** Em [`nexus/regras.py`](../nexus/regras.py), a função `reinternacao_sql` usa `p.dt_internacao` para aplicar o limite da janela a uma AIH com óbito. Essa regra reproduziu os 754 pacientes do cubo. Usar a saída da AIH como data do óbito reduziu a contagem para 740. O rótulo do cartão descreve a regra por admissão.
- **Modelos de sobrevivência.** O app consome os [HRs e razões de subdistribuição agregados](../saidas/pci/complementos/B_sobrevida_hr.csv) e a [incidência acumulada](../saidas/pci/complementos/B_incidencia_acumulada.csv). O repositório do dashboard contém os resultados, enquanto o script de origem `19_pci_complementos.py` é citado no double check. A regra no cartão foi verificada e a implementação do tempo de óbito nos modelos continua a conferir no script de origem. Vale checar a ordem das datas quando a reinternação e o óbito ocorrem na mesma AIH.
- **Multimorbidade.** A associação com óbito hospitalar persistiu sob definições alternativas, com magnitudes diferentes. O HR relatado foi 3,06 (IC 95% 2,32–4,03) na especificação original e 1,80 (1,28–2,53) ao usar apenas registros anteriores à internação índice. Para reinternação, a estimativa de subdistribuição principal incluiu 1 no IC 95%. O teste de riscos proporcionais reportado para o Cox de reinternação indicou variação temporal para multimorbidade.

## Calendário de elegibilidade à Nexus

O guia da Nexus descreve dois registros cardiometabólicos separados por três meses. Os Parquet permitem comparar três operações diferentes, aplicadas a datas até a alta.

| Regra usada na conferência | Elegíveis até a alta |
|---|---:|
| Pelo menos 90 dias decorridos | 10.551 |
| Data do último registro pelo menos três meses após a do primeiro | 10.523 |
| Pelo menos três mudanças de mês entre os registros | 10.604 |

Na tabela completa de pacientes, todos os 519.015 registros passam pela regra de adição de três meses e 518.200 passam pela regra de 90 dias. Isso é compatível com a redação do guia, mas a validação do algoritmo da organizadora requer o código de seleção da Nexus. O HR 0,94 (IC 95% 0,78–1,14) para ausência de registro prévio refere-se à análise de sensibilidade com 90 dias.
