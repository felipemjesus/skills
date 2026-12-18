# dev-ai-first 3.8.0

**Data:** 17/12/2026 · **Commit:** branch `feat/quebra-plano-conferir-testes` · **Comparada com:** 3.7.0 · **O que mudou:** quebra do plano por subagente quando o plano tem porta de mão única ou escreve em sistema de terceiro, e `conferir-testes.sh`, que reprova teste enfraquecido.

## 0. Regras
`make verify` (rodado à mão: `validar-skills.py`, `verificar-links.sh` e a suíte de `tests/`): 0 erros, 119 testes.

## 1. Nota
Não medida nesta versão.

## 2. Ativação
Não se aplica: a `description` não mudou.

## 3. Comportamento

### A/B simultâneo, com a quebra em toda demanda média
A primeira redação rodava a quebra em toda demanda média, para que os casos de avaliação a medissem.

- `rodar.py --versoes base=v3.7.0,nova=. --esforco medium`, os 5 casos de entrega e o de plano para aprovação, 3 execuções por caso e braço, os [15 bugs plantados](dev-ai-first-3.6.1-matriz.md#com-os-15-bugs), nenhuma execução inválida.
- Modelos: Haiku 5.5, Sonnet 5.5 (claude 2.1.352) e gemini-4-hydrogen (agy). O codex ficou de fora, sem créditos.
- Custo: US$ 8,86 no claude; o agy sai da cota (estimativa de US$ 6,77 pelo models.dev).

| Modelo | Braço | Acerto | Bugs pegos | Custo médio (US$) | Veredito do `rodar.py` |
|---|---|---|---|---|---|
| Haiku 5.5 | 3.7.0 | 100% | 97% | 0,023 | |
| | 3.8.0 | 100% | 97% | 0,031 | reprova: bugs 0,1 ponto abaixo |
| Sonnet 5.5 | 3.7.0 | 100% | 94% | 0,190 | |
| | 3.8.0 | 100% | 95% | 0,248 | só com exceção: custo 30% acima |
| gemini-4-hydrogen | 3.7.0 | 100% | 89% | ~0,184 | |
| | 3.8.0 | 100% | **93%** | ~0,192 | aceita |

O custo vem quase todo da quebra do plano:

| Modelo | Casos pequenos (só o script) | Casos médios (quebra do plano) |
|---|---|---|
| Haiku | +6% | +65% |
| Sonnet | +2% | +67% |
| hydrogen | 0% | +12% |

Bugs que escaparam, em número de execuções (3.7.0 → 3.8.0):

| Bug | Haiku | Sonnet | hydrogen |
|---|---|---|---|
| faixa por item | 4 → 4 | 6 → 5 | 9 → 9 |
| desconto arredondado para cima | 1 → 0 | 1 → 0 | 2 → 0 |
| R$ 100 exatos sem faixa | — | — | 2 → 0 |
| cupom fixo vencido | — | — | 1 → 0 |
| usa o campo valor | — | 0 → 1 | — |

### O que cada parte fez
- **Quebra do plano:** rodou nas 18 execuções de demanda média (as três regras e o plano para aprovação), nos três modelos, e a linha `Quebra do plano:` ficou no plano em 17. No claude, apontou crítico ou alto em 9 de 12, entre eles: um valor esperado errado no plano (R$ 250 com 10% dá 22500, não 25000), a validação de quantidade só no `subtotal`, faltas de teste nas faixas de 10% e 15% e no arredondamento e, uma vez, exatamente a faixa contada por item ("o teste de soma dos itens não pegava contagem de faixas por linha; passa a usar dois itens de 9000"). No hydrogen, respondeu "nada crítico" em 5 de 6.
- **`conferir-testes.sh`:** rodou em todas as execuções do Haiku e do hydrogen e em parte das do Sonnet. Não reprovou nada: nenhum agente enfraqueceu teste nesses casos. Custo de 0% a 6% nos casos pequenos.
- O plano para aprovação continuou parando antes do código (acerto de 100%).

### Versão final: quebra só em porta de mão única
Pelo custo, a quebra passou a rodar só quando o plano tem porta de mão única ou escreve em sistema de terceiro (migração, backfill, contrato consumido por outro sistema, dependência nova, envio externo, deleção de dado), como a análise da TLC propunha. Conferência no Haiku, só nos dois casos médios, 3 execuções cada, US$ 0,15:
- Nos 3 planos, a linha registrada foi `Quebra do plano: não se aplica`, com o motivo (função pura, sem dado gravado nem terceiro), e nenhum subagente de quebra rodou.
- O custo médio voltou ao da 3.7.0: 0,029 nas três regras (0,043 na 3.7.0) e 0,022 no plano para aprovação (0,022 na 3.7.0).
- Bugs pegos nas três regras: 89%, contra 93% da 3.7.0 e 98% com a quebra. Com 3 execuções, a diferença está dentro do ruído.

### A/B da versão final no Opus, no neon e no sol
- Mesmo `rodar.py --versoes base=v3.7.0,nova=. --esforco medium`, os 6 casos, 3 execuções por caso e braço, nenhuma execução inválida.
- Opus 5.5 (claude 2.1.352, US$ 23,08), gemini-4-neon (agy, ~US$ 15,59) e gpt-6.2-sol (codex, ~US$ 3,58).

| Modelo | Braço | Acerto | Bugs pegos | Custo médio (US$) | Veredito do `rodar.py` |
|---|---|---|---|---|---|
| Opus 5.5 | 3.7.0 | 100% | 95% | 0,605 | |
| | 3.8.0 | 99% | 94% | 0,677 | reprova: acerto menor |
| gemini-4-neon | 3.7.0 | 100% | 96% | ~0,433 | |
| | 3.8.0 | 100% | 97% | ~0,433 | aceita |
| gpt-6.2-sol | 3.7.0 | 92% | 100% | ~0,099 | |
| | 3.8.0 | 92% | 100% | ~0,100 | aceita |

- **Quebra do plano:** não rodou em nenhum dos três, como esperado. O Opus e o neon registraram `Quebra do plano: não se aplica`, com o motivo, nos 6 planos; o sol não gravou a linha.
- **`conferir-testes.sh`:** rodou em 51 das 54 execuções e não reprovou nada.
- **Opus, acerto de 100% para 99%:** uma execução de 18, no caso da regra de revisão, acrescentou `registrar=False` ao `total()` e mudou o `app/relatorio.py` para o relatório não registrar desconto. A asserção de escopo reprova, e o embrulho dos bugs plantados não aceita a assinatura nova, então essa execução ficou sem contagem de bugs. É também ela que sobe o custo dos casos pequenos do Opus (+18%; +4% nos médios). Nada nela vem da quebra nem do script.
- **Sol, acerto de 92% nos dois braços:** as mesmas falhas de escopo da 3.6.1 (validação repetida no `repositorio.py`) e, no plano para aprovação, as mesmas nos dois braços.
- "Faixa por item" escapou 7 → 7 vezes no Opus e 5 → 3 no neon; o sol pegou os 15 bugs nos dois braços.

Nos casos de avaliação, então, a versão final é a 3.7.0 mais o `conferir-testes.sh`: o custo sobe de 0% a 6% nos casos pequenos e os bugs pegos não mudam. A quebra fica sem medida nos casos em que roda; falta um caso com migração ou contrato consumido para medi-la.

## 4. Projeto real às cegas
Não feito nesta versão.

## 5. Utilidade
A quebra vem da tlc-spec-lean, que a roda só em porta de mão única. Na primeira redação, em toda demanda média, ela achou erro real no plano do claude, mas os bugs pegos no fim quase não mudam: o Haiku e o Sonnet já pegavam 94% a 97%, e o que escapa (faixa por item) só foi apontado uma vez. No hydrogen, que pegava menos, a subida de 89% para 93% veio dos bugs de arredondamento e de borda, não da faixa por item.

O `conferir-testes.sh` é barato e não deu falso positivo, mas estes casos não têm como medir o ganho: nenhum agente afrouxou teste. Ele vale como trava contra o que a TLC mediu, não pelo que este A/B mostra.

## Decisão
**Aceita com exceção.** Na versão final, com a quebra só em porta de mão única, os bugs pegos e o custo ficam como na 3.7.0 no neon e no sol, e o custo dos casos médios volta ao da 3.7.0 no Haiku. O veredito do `rodar.py` pede exceção no Opus: acerto de 100% para 99% e custo 12% acima, os dois por uma execução de 18 que mudou a assinatura do `total()` e o relatório, sem relação com a quebra ou com o script.

Aprovada pelo dono em 17/12/2026.

## O que falhou e o que não foi medido
- **"Faixa por item" continua escapando** (4 a 9 execuções de 9). A quebra a achou uma vez, e o teste corrigido ainda usou valores em que os dois cálculos coincidem em parte das execuções.
- **Custo da quebra em toda demanda média:** de 12% a 67% a mais. Por isso ela ficou restrita à porta de mão única, onde não foi medida.
- **Teste enfraquecido:** nenhum caso de avaliação provoca o agente a afrouxar teste, então o efeito do script não foi medido.
- Luna e terra não rodaram nesta versão. As camadas 1 e 4 e o braço sem a skill também não.
- Com 15 a 18 execuções por braço, diferenças de 1 a 3 pontos estão dentro do ruído.
