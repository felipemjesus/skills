# dev-ai-first 3.7.0

**Data:** 16/12/2026 · **Commit:** branch `feat/caso-alem-exemplo` · **Comparada com:** 3.6.1 (a 3.6.2 tem o mesmo texto de skill) · **O que mudou:** o teste primeiro pede, em cada critério, um caso além do exemplo da demanda.

## 0. Regras
`make verify` (rodado à mão: `validar-skills.py`, `verificar-links.sh` e a suíte de `tests/`): 0 erros.

## 1. Nota
Não medida nesta versão: a mudança é um parágrafo do `entregar.md` e uma linha do modelo de plano.

## 2. Ativação
Não se aplica: a `description` não mudou.

## 3. Comportamento

### A/B simultâneo (decide)
- `rodar.py --versoes base=v3.6.2,nova=. --esforco medium`, os 5 casos de entrega, 3 execuções por caso e braço, os [15 bugs plantados](dev-ai-first-3.6.1-matriz.md), nenhuma execução inválida.
- Modelos: Haiku 5.5, Sonnet 5.5 (claude 2.1.348) e gemini-4-hydrogen (agy 1.5.32). O codex ficou de fora porque o workspace estava sem créditos.
- Custo: US$ 6,25 no claude; o agy sai da cota (estimativa de US$ 5,63 pelo models.dev).

| Modelo | Braço | Acerto | Bugs pegos | Custo médio (US$) | Tokens | Veredito do `rodar.py` |
|---|---|---|---|---|---|---|
| Haiku 5.5 | 3.6.2 | 100% | 91% | 0,023 | 708 mil | |
| | 3.7.0 | 100% | **97%** | 0,025 | 723 mil | aceita |
| Sonnet 5.5 | 3.6.2 | 100% | 91% | 0,179 | 268 mil | |
| | 3.7.0 | 98% | **93%** | 0,190 | 295 mil | reprova: acerto menor |
| gemini-4-hydrogen | 3.6.2 | 100% | 86% | ~0,177 | 340 mil | |
| | 3.7.0 | 100% | **94%** | ~0,198 | 359 mil | só com exceção: custo 12% acima |

Bugs que escaparam, em número de execuções (3.6.2 → 3.7.0):

| Bug | Haiku | Sonnet | Hydrogen |
|---|---|---|---|
| faixa por item | 8 → 5 | 9 → 8 | 9 → 7 |
| desconto arredondado para cima | 3 → 0 | 3 → 0 | 7 → 1 |
| cupom fixo vencido | 1 → 0 | 1 → 0 | 2 → 1 |
| progressivo vencido | 2 → 0 | — | 2 → 0 |

- **Sonnet, acerto de 100% para 98%:** uma execução de 15, no caso da quantidade, validou em dois pontos (no cálculo e de novo no `salvar` do repositório), e a asserção de escopo reprova isso. O mesmo aconteceu com o terra e o sol na 3.6.1, com e sem a skill. A regra nova não fala de onde validar.
- **Hydrogen, custo 12% acima:** são os testes a mais que a regra pede (6% mais tokens).

### Primeira medida (só a 3.7.0, contra a matriz da 3.6.1)
Antes do A/B, a 3.7.0 rodou sozinha em sete modelos e foi comparada com as execuções da matriz da 3.6.1. Os bugs pegos subiram em todos: Haiku de 93% para 96%, Sonnet de 91% para 94%, luna de 64% para 79% (acerto de 89% para 99%), terra de 92% para 93%, sol de 97% para 100%, hydrogen de 86% para 93% e neon de 93% para 95%. 4 execuções do sol e 2 do neon foram inválidas por cota. Essa rodada usou a primeira redação da regra; o A/B acima usou a redação final, que detalha o valor agregado.

### Opus (só a 3.7.0 final, contra a matriz da 3.6.1)
Mesmas condições (medium, 15 execuções, nenhuma inválida, US$ 11,08). Sem mudança: acerto de 100%, bugs pegos 93% (eram 93% com a 3.6.1 e 94% sem a skill), custo médio de US$ 0,739 (era 0,736). O único bug que escapa é "faixa por item", em 8 das 9 execuções com cupom progressivo, como antes. A diferença está no teste: com a 3.7.0, as 8 têm teste com vários itens; com a 3.6.1, só 3 tinham.

### Por que "faixa por item" ainda escapa
O bug calcula as faixas em cada item e soma, em vez de calcular no subtotal. Ele só aparece quando as sobras dos itens, somadas, atravessam uma faixa: dois itens de R$ 60 dão uma faixa no subtotal (R$ 120) e nenhuma por item. Um teste com itens de R$ 150 e R$ 100, ou de R$ 200 e R$ 50, dá o mesmo valor nos dois cálculos e não pega.

Nas execuções em que o bug escapou com a 3.7.0, quase todas já tinham teste com vários itens: Opus 8 de 8, Haiku 5 de 5, Sonnet 7 de 8, hydrogen 7 de 7 e neon 5 de 5. Com a 3.6.1, eram 3 ou 4 por modelo. A regra mudou o comportamento que pede; o que falta é escolher valores que não fecham com a faixa em cada parte. Nos modelos do codex, ela não mudou o teste: luna 0 de 8, terra 2 de 8.

## 4. Projeto real às cegas
Não feito nesta versão.

## 5. Utilidade
O problema é o que a matriz da 3.6.1 mostrou: com a skill, o que escapava dos testes era o caso que a demanda não dá com número. A regra nova vale para qualquer demanda, e os exemplos dela são genéricos: coleção, arredondamento, variante, borda, regras juntas.

**Contra ensinar para a prova:** um agente independente recebeu só o projeto e as demandas, sem a skill e sem a lista de bugs, e propôs 6 bugs que um testador cuidadoso deveria pegar. Os 6 coincidem com bugs que já estavam plantados: sem teto, faixa parcial, último dia, vencido só no percentual, zero aceito e erro genérico. A alternativa que ele sugeriu, "valida só o primeiro item", é do mesmo tipo de "faixa por item". O conjunto de bugs reflete o que um testador cuidadoso espera, não a redação da regra. Mesmo assim, não é uma prova fora da amostra: isso pede outro projeto.

## Decisão
**Aceita com exceção.** Os bugs pegos sobem nos três modelos do A/B. O veredito do `rodar.py` pede exceção em dois deles:
- Sonnet: acerto 2 pontos abaixo, por uma execução que validou em dois pontos, falha que já aparecia sem a regra;
- Hydrogen: custo 12% acima, pelos testes a mais que a regra pede.

Aprovada pelo dono em 16/12/2026. No Opus, a 3.7.0 não muda acerto, bugs nem custo.

## O que falhou e o que não foi medido
- **"Faixa por item" ainda escapa em mais da metade das execuções com cupom progressivo.** Os agentes já montam o teste com vários itens, mas com valores redondos em cada item (ver acima). Pedir na regra "partes que só cruzam a borda somadas" seria ajustar o texto a esse bug; o caminho mais geral é a quebra do plano ou o revisor com sonda (PRs 2 e 3 da análise).
- **Prova fora da amostra:** feita só a conferência com o agente independente, no mesmo projeto. Falta um segundo projeto de eval.
- O codex não entrou no A/B (sem créditos). O Opus rodou só a 3.7.0, sem A/B. As camadas 1 e 4 e o braço sem a skill não rodaram nesta versão.
- Com 15 execuções por braço, diferenças de 1 a 3 pontos estão dentro do ruído.
