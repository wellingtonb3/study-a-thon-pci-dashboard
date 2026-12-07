# Checklist RECORD/STROBE para estudo de coorte

Trajetória assistencial e reinternação cardiovascular após revascularização coronariana no SUS. Brasil, Nexus Cardiometabólico. Versão de 7 de dezembro de 2026.

As referências a “painel” apontam para a Entrega A, salvo indicação da Entrega B. “Resumo” e “auditoria” designam os documentos abstract.md e auditoria-coorte.md que acompanham o painel. “Parcial” identifica a informação que o leitor ainda não consegue verificar nestes materiais.

## Desenho e métodos

| Item STROBE / RECORD | Estado | Informação relatada e localização |
|---|---|---|
| 1 / R1.1–1.3 · Título e resumo | Relatado | Resumo, Métodos e Resultados. Coorte retrospectiva brasileira com dados administrativos vinculados do SIH/SUS e SIA/SUS. Admissões de janeiro de 2023 a setembro de 2024. |
| 2 · Contexto | Relatado | Resumo, Introdução. A transição após a alta é uma oportunidade de investigar continuidade assistencial e reinternação. |
| 3 · Objetivos | Relatado | Resumo, Objetivo e pergunta do painel. Duas exposições e um desfecho primário. A documentação disponível não estabelece registro prospectivo das hipóteses. |
| 4 · Desenho | Relatado | Resumo, Métodos. Coorte retrospectiva com seguimento a partir da alta viva. |
| 5 · Cenário e datas | Relatado | Painel, PICOT e fluxo. Dados de 2022–2025. O índice começa em 2023, e a última alta elegível é de 30/09/2024. |
| 6 / R6.1–6.3 · Participantes | Parcial | Auditoria, seleção do índice e calendário de elegibilidade. Nove códigos SIGTAP em qualquer linha da AIH, com desempate por identificador. O fluxo começa na Nexus já vinculada. Não há fluxograma nem taxas de pareamento entre as bases de origem. Coorte sem pareamento entre expostos. |
| 7 / R7.1 · Variáveis e códigos | Parcial | Auditoria, registro prévio, óbito e reinternação. Regras de exposição, códigos de seleção e CID-10 principal I00–I99 especificados. O código da sensibilidade por CNES explicita suas covariáveis. O script completo dos modelos principais não acompanha o painel. |
| 8 · Medições | Relatado | Painel, Dados e métodos. AIH por atendimento, SIA por competência e registro de dispensação pela APAC. As mesmas regras se aplicam aos grupos comparados. |
| 9 · Viés | Relatado | Auditoria, Sensibilidades. Avaliados o uso de dados futuros na elegibilidade, a competência do SIA, os possíveis retornos por transferência e o confundimento não medido. |
| 10 · Tamanho do estudo | Relatado | Fluxo do painel. Foram usadas todas as altas elegíveis disponíveis, 24.933. |
| 11 · Variáveis quantitativas | Relatado | Auditoria e código da sensibilidade por CNES. Contagem de grupos em 1, 2 e 3+, com 14 pacientes sem grupo incluídos na referência. Idade agrupada em 18–49, 50–64, 65–79 e 80+. |
| 12 / R12.1–12.3 · Análise, acesso e vinculação | Parcial | Resumo e auditoria descrevem ajuste, eventos competitivos, tempo, empates, sensibilidades e agrupamento por CNES. A equipe analisou seis Parquet da Nexus já vinculados por pessoa. AIHs repetidas são consolidadas. O desempenho da vinculação original e a perda individual por saída do sistema não estão disponíveis. |

## Resultados, discussão e transparência

| Item STROBE / RECORD | Estado | Informação relatada e localização |
|---|---|---|
| 13 / R13.1 · Fluxo de participantes | Relatado | Painel, Fluxo da população. De 519.015 pessoas na Nexus a 25.464 no índice. Foram excluídos 292 óbitos no índice e 239 altas fora do corte ou sem data elegível, restando 24.933. |
| 14 · Características e ausências | Parcial | Painel, tabela de trajetória e Entrega B. Grupos por exposição e região, 365 dias de janela administrativa. A auditoria explicita a inclusão com CNES identificado. Não há tabela completa de dados faltantes por covariável para todos os modelos. |
| 15 · Desfechos | Relatado | Resumo e tabela do painel. 2.355 pacientes tiveram reinternação cardiovascular registrada em 30 dias e 6.570 em 365. A auditoria distingue o indicador de óbito pela admissão do tempo até a saída. |
| 16 · Estimativas principais | Relatado | Resumo e painel, Associações ajustadas. Proporções, incidências, diferenças absolutas e estimativas relativas com IC 95%, comparadores e variáveis de ajuste. |
| 17 · Outras análises | Relatado | Painel, Análises de sensibilidade. Elegibilidade na alta, competências, transferências, recorte isolado, E-value, desfecho de controle e erros-padrão robustos por hospital. |
| 18 · Síntese | Relatado | Resumo, Conclusão. Um em quatro apresentou reinternação registrada em um ano. A associação mais consistente da multimorbidade foi com óbito hospitalar. |
| 19 / R19.1 · Limitações | Relatado | Auditoria e limitações do painel. Seleção da Nexus, confundimento residual, variação temporal, codificação administrativa e cobertura parcial de óbito, atenção básica e dispensação. Faltam medidas da magnitude de alguns vieses. |
| 20 · Interpretação | Relatado | Resumo, Conclusão. Interpretação observacional, intervalos nominais e resultados sensíveis à definição. O efeito de um programa pós-alta exigiria avaliação própria. |
| 21 · Generalização | Relatado | Resumo e auditoria. Os resultados descrevem adultos presentes na Nexus e com alta viva após procedimento registrado no SIH/SUS. A cobertura limita a extrapolação a outras populações. |
| 22 · Financiamento e papel do financiador | Não informado | Os materiais disponíveis identificam a origem dos dados e o evento. Não há declaração da equipe sobre financiamento ou papel de financiadores. |
| R22.1 · Acesso aos materiais | Parcial | O painel oferece resultados agregados e este checklist. O repositório da equipe contém regras, código do painel, reconstrução por CNES e saídas agregadas. Microdados, protocolo registrado e scripts de origem completos não são distribuídos com o painel. |

Critérios de relato adaptados das diretrizes STROBE para coortes e da extensão RECORD. [STROBE](https://www.strobe-statement.org/checklists/) e [RECORD](https://doi.org/10.1371/journal.pmed.1001885).
