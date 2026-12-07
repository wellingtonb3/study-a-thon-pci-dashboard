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

- **Reinternação registrada.** Nova AIH com CID-10 principal I00–I99, do dia seguinte à alta até o limite da janela. A contagem oficial reproduziu 2.355 eventos em 30 dias e 6.570 em 365 dias. Na sensibilidade a partir do dia 2, foram 1.734 e 6.076. As variantes se reconciliam pelas exclusões. Ao incluir o dia da alta, foram 9.008 sem excluir AIHs, 8.039 excluindo somente a AIH índice e 7.959 excluindo também outras AIHs admitidas na data de admissão do índice. São contagens em 365 dias na mesma coorte.
- **Indicador descritivo de óbito.** Em [`nexus/regras.py`](../nexus/regras.py), a função `reinternacao_sql` usa `p.dt_internacao` para aplicar o limite da janela a uma AIH com óbito. Essa regra reproduziu os 754 pacientes do cubo. Usar a saída da AIH como data do óbito reduziu a contagem para 740. O rótulo do cartão descreve a regra por admissão.
- **Modelos de sobrevivência.** O app consome os [HRs e razões de subdistribuição agregados](../saidas/pci/complementos/B_sobrevida_hr.csv) e a [incidência acumulada](../saidas/pci/complementos/B_incidencia_acumulada.csv). Segundo a conferência do script de origem `19_pci_complementos.py` descrita na revisão v2, a admissão da AIH com óbito precisa ocorrer nos dias 1–365. O tempo de óbito usa a data de saída, truncada no dia 365. Reproduzimos essa regra nos Parquet. Nos 26 empates de tempo analítico, a reinternação foi contada como primeiro evento e o óbito ocorreu na própria reinternação. O truncamento pode produzir empate no limite do seguimento. Houve 233 óbitos competitivos, dos quais 17 no grupo sem registro prévio. Para essa exposição, o Cox e o Fine-Gray coincidem à precisão publicada de três casas (1,105, IC 95% 1,029–1,187).
- **Multimorbidade.** A associação com óbito hospitalar persistiu sob definições alternativas, com magnitudes diferentes. O HR relatado foi 3,06 (IC 95% 2,32–4,03) na especificação original e 1,80 (1,28–2,53) ao usar apenas registros anteriores à internação índice. Para reinternação, a estimativa de subdistribuição principal incluiu 1 no IC 95%. O teste de riscos proporcionais reportado para o Cox de reinternação indicou variação temporal para multimorbidade.

## Calendário de elegibilidade à Nexus

O guia da Nexus descreve dois registros cardiometabólicos separados por três meses. Os Parquet permitem comparar três operações diferentes, aplicadas a datas até a alta.

| Regra usada na conferência | Elegíveis até a alta |
|---|---:|
| Pelo menos 90 dias decorridos | 10.551 |
| Data do último registro pelo menos três meses após a do primeiro | 10.523 |
| Pelo menos três mudanças de mês entre os registros | 10.604 |

Na tabela completa de pacientes, todos os 519.015 registros passam pela regra de adição de três meses e 518.200 passam pela regra de 90 dias. Isso é compatível com a redação do guia, mas a validação do algoritmo da organizadora requer o código de seleção da Nexus. O HR 0,94 (IC 95% 0,78–1,14) para ausência de registro prévio refere-se à análise de sensibilidade com 90 dias.


## Sensibilidades e hierarquia

O desfecho primário é a primeira reinternação cardiovascular registrada entre os dias 1 e 365. Janelas menores e óbito hospitalar registrado são secundários. O desfecho de controle, custos e projeções são exploratórios. Os intervalos de confiança são nominais e as comparações múltiplas não receberam correção.

| Comparação | Resultado | Interpretação |
|---|---|---|
| Incidência acumulada de reinternação, 3+ grupos versus 1 | Aos 30 dias, 13,5% versus 8,8%. Aos 365, 31,8% versus 26,0% (+5,8 pontos percentuais). | Estimativas brutas com óbito competitivo. Os testes de riscos proporcionais no Cox de reinternação deram p = 0,0005 para 2 grupos e p = 0,0013 para 3+ grupos. O HR resume o período. |
| Elegíveis à Nexus até a alta (10.551, intervalo de 90 dias) | HR de reinternação de 0,94 (0,78–1,14) para ausência de registro e 1,65 (1,41–1,94) para 3+ grupos versus 1. | O perfil da população muda nessa restrição. |
| SIA nas 12 competências completas anteriores ao mês índice | BI/AM/AQ, 5.664 sem registro e HR 1,12 (1,06–1,19). Todas as sub-bases, 4.682 e HR 1,17 (1,10–1,24). | Associação ajustada com reinternação em 365 dias. |
| Possível transferência para outro CNES no dia seguinte | Excluindo essa AIH e procurando a próxima elegível, 6.555/24.933 (26,3%) versus 6.570/24.933 (26,4%). | A exclusão de todo retorno no dia seguinte é uma análise diferente e resulta em 24,4%. |
| Revascularização isolada | Códigos coronários ampliados e exclusão de AIH com procedimento valvar resultaram em 25.299 índices e 24.796 altas vivas. | Verificação da composição. Os HR oficiais se referem à coorte original. |
| Reinternação não cardiovascular em 365 dias | Sem versus com registro prévio, 309/3.270 (9,4%) versus 2.838/21.663 (13,1%). Para reinternação cardiovascular, 27,7% versus 26,1%. | Controle exploratório, bruto. As direções opostas tornam menos plausível que apenas uma redução geral no uso do SUS explique o achado. |
| Confundimento não medido | E-value de 1,35 para o HR 1,105 e de 1,16 para o limite inferior 1,029. | Um confundidor com associações dessa ordem com a exposição e o desfecho, na escala de razão de riscos e além do ajuste feito, poderia explicar a associação ou deslocar o intervalo até 1, respectivamente. |

O cálculo do E-value usou o HR antes de arredondar e a aproximação para desfecho comum, com RR ≈ (1 − 0,5^√HR)/(1 − 0,5^√(1/HR)) e E-value = RR + √[RR × (RR − 1)]. [Método de conversão](https://doi.org/10.1177/1536867X20909696).

## Sensibilidade por hospital

Reconstruímos um Cox de causa específica com empates de Breslow. A checagem da população reproduziu as 24.933 altas, 6.570 reinternações, 3.270 pacientes sem registro e os tamanhos dos grupos de multimorbidade. A análise pareada utilizou 24.930 altas com CNES índice identificado em 239 hospitais e 6.570 eventos. O ajuste inclui faixas etárias, sexo, região de residência, procedimento, diabetes até a alta, insuficiência cardíaca e diálise pré-índice, internação nos 365 dias anteriores e ambas as exposições. Os dois intervalos vêm da mesma reconstrução. O primeiro é convencional e o segundo utiliza a variância sanduíche por hospital.

| Exposição | HR | IC 95% convencional | IC 95% por CNES |
|---|---:|---:|---:|
| Sem registro prévio versus com registro | 1,10 | 1,03–1,19 | 1,02–1,20 |
| 2 grupos versus 1 | 0,94 | 0,88–1,01 | 0,87–1,01 |
| 3+ grupos versus 1 | 1,14 | 1,00–1,30 | 0,97–1,34 |

Os intervalos por CNES são mais largos. O resultado para três ou mais grupos é compatível com ausência de associação com reinternação. A análise é uma reconstrução independente da especificação principal. [Código de reprodução](../analises/cox_cnes.py) e [estimativas agregadas](../saidas/pci/complementos/B_cox_cnes.csv).
