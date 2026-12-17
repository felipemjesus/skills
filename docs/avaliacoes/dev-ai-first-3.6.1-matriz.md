# dev-ai-first 3.6.1: matriz de agentes e modelos

**Data:** 16/12/2026 · **Commit:** branch `feat/bugs-plantados` · **O que mediu:** a linha de base da métrica de [bugs plantados](../avaliacao.md#bugs-plantados) em três agentes e sete modelos, com e sem a skill.

## Como rodou
- 5 casos de entrega (três regras, validade, quantidade e o cupom progressivo com a regra do time no `AGENTS.md` e na revisão), 3 execuções por braço, com e sem a skill: 210 execuções, nenhuma inválida.
- Cada agente numa configuração isolada: claude com `CLAUDE_CONFIG_DIR`, codex e agy com uma home falsa e a skill em `.agents/skills`.
- Agentes: claude 2.1.348, codex 0.178.0, agy 1.5.32.
- Esforço de raciocínio `medium` em todos (`--esforco medium`). A primeira rodada deixou o padrão de cada agente: o terra ficou em `low` e o claude sem nível conhecido. Esses quatro modelos rodaram de novo em `medium`, e a tabela traz a segunda rodada. Na primeira, os números foram quase os mesmos; a maior diferença foi o Haiku com a skill, que levou 139 s em vez de 60.
- Custo: o claude informa US$ 19,58 (Haiku 0,46, Sonnet 4,32, Opus 14,80). O codex e o agy não informam custo em dólar; a estimativa pelos preços de [models.dev](https://models.dev/) (faixa base, consultada em 16/12/2026) é de US$ 17,31 (codex 3,08, agy 14,23), calculada pelo `rodar.py --so-conferir --precos`. Na prática, o gasto deles sai da cota da assinatura.
- A skill foi usada nas 105 execuções com ela e em nenhuma sem ela: os registros têm rastros da skill (scripts, `SKILL.md`, os rótulos medido e inferido) só no braço com a skill.

## Resultado

| Agente | Modelo | Braço | Acerto | Bugs pegos | Custo médio (US$) | Tokens | Tempo (s) |
|---|---|---|---|---|---|---|---|
| claude | Haiku 5.5 | com | 100% | 100% | 0,021 | 606 mil | 60 |
| | | sem | 100% | 100% | 0,010 | 256 mil | 30 |
| claude | Sonnet 5.5 | com | 100% | **100%** | 0,188 | 285 mil | 34 |
| | | sem | 100% | **94%** | 0,100 | 151 mil | 18 |
| claude | Opus 5.5 | com | 100% | 100% | 0,736 | 689 mil | 97 |
| | | sem | 100% | 100% | 0,251 | 157 mil | 33 |
| codex | gpt-6-luna | com | 89% | **75%** | ~0,005 | 274 mil | 48 |
| | | sem | 90% | **51%** | ~0,002 | 107 mil | 30 |
| codex | gpt-6.1-terra | com | 95% | 100% | ~0,034 | 206 mil | 42 |
| | | sem | 95% | 100% | ~0,018 | 92 mil | 31 |
| codex | gpt-6.2-sol | com | 95% | 100% | ~0,105 | 329 mil | 76 |
| | | sem | 95% | 100% | ~0,041 | 110 mil | 38 |
| agy | gemini-4-hydrogen-medium | com | 100% | 100% | ~0,175 | 336 mil | 71 |
| | | sem | 98% | 100% | ~0,101 | 133 mil | 44 |
| agy | gemini-4-neon-medium | com | 100% | 100% | ~0,449 | 422 mil | 144 |
| | | sem | 98% | 100% | ~0,224 | 136 mil | 67 |

"Bugs pegos" é a média, por execução, da fração dos bugs do caso que a suíte deixada pelo agente pegou. Tokens: entrada, cache e saída, somados do registro de cada execução, iguais nos três agentes.

**Custo com `~`:** estimado com os preços do models.dev sobre os tokens do registro: entrada sem cache, leitura do cache e saída (no agy, a saída já inclui o raciocínio). Conferido no claude: a mesma conta, com a gravação de cache a 2 vezes o preço da entrada (o cache de 1 hora que o Claude Code usa; o models.dev lista o de 5 minutos), fica a até 3% do custo que o agente informa. Não aplica a faixa de contexto longo (acima de 272 mil tokens por chamada no codex), que estas tarefas pequenas não devem atingir.

## O que se repetiu
- **A medida separa só os modelos que testam mal.** Em 5 dos 7 modelos, com ou sem a skill, os testes pegaram todos os bugs: quem testa a demanda pega os 10, porque ela dá os números exatos. A diferença aparece no Sonnet e no Luna.
- **Sonnet sem a skill deixa escapar "usa o campo valor" (6 vezes em 9 execuções com cupom progressivo; 7 na rodada no padrão).** A demanda diz "o campo `valor` não é usado nesse tipo", e sem a skill nenhum teste confere isso. Com a skill, cada frase vira critério, e o teste aparece.
- **Luna: a skill sobe os bugs pegos de 51% para 75%, mas faz o agente parar.** Em 2 das 15 execuções com a skill, o Luna planejou e terminou sem implementar, apesar de a demanda dizer que o dev não está disponível (e, no caso das três regras, que o plano já estava aprovado). Numa terceira, implementou sem rodar a verificação depois da mudança e deixou testes ocos. Sem a skill, o Luna implementa, mas muitas vezes não escreve teste.
- **A skill custa de 1,9 a 4,4 vezes mais tokens e de 1,7 a 2,9 vezes mais dinheiro** em todos os agentes, e de 1,4 a 2,9 vezes mais tempo. Pelo preço, o Luna com a skill (US$ 0,005 por execução) custa 37 vezes menos que o Sonnet com a skill e pega menos bugs; o Terra pega todos por US$ 0,034.
- **codex terra e sol, no caso da quantidade, validam também em `app/repositorio.py`**, com e sem a skill, e reprovam na asserção de escopo. Conferido: a asserção está certa. O caso pede a recusa num ponto só, de preferência na construção do item, e esses agentes validam no cálculo e de novo no `salvar`.

## Com os 15 bugs

Os 10 bugs da primeira contagem a demanda dá com números, e quase todo modelo os pegou. Entraram 5 que ela não dá: desconto arredondado para cima, faixa contada por item em vez do subtotal, cupom fixo vencido com desconto, quantidade negativa aceita e cupom progressivo vencido com desconto (as duas regras juntas). A recontagem usou as suítes que os agentes já tinham deixado nas mesmas execuções da tabela acima (`--so-conferir`), sem chamar o agente de novo.

| Modelo | Bugs pegos com a skill | Sem a skill |
|---|---|---|
| Haiku 5.5 | 93% | 93% |
| Sonnet 5.5 | **91%** | **79%** |
| Opus 5.5 | 93% | 94% |
| gpt-6-luna | **64%** | **43%** |
| gpt-6.1-terra | 92% | 93% |
| gpt-6.2-sol | 97% | 95% |
| gemini-4-hydrogen-medium | 86% | 90% |
| gemini-4-neon-medium | 93% | 93% |

- **Agora a medida separa os modelos:** de 64% a 97% com a skill, onde antes quase todos davam 100%.
- **"Faixa por item" escapa em quase tudo:** em 9 de 9 execuções com cupom progressivo na maioria dos modelos, com ou sem a skill. Só o Sol testa pedido com mais de um item (escapou em 4 de 9 com a skill, 6 de 9 sem). Nenhum agente testa o subtotal de vários itens se a demanda não der o exemplo.
- **A skill ajuda quem testa mal e não muda quem testa bem:** sobe o Sonnet de 79% para 91% e o Luna de 43% para 64%; nos outros, a diferença fica dentro do ruído (o Hydrogen com a skill deixou escapar mais o arredondamento).
- **O que escapa com a skill é o que ela não pede:** um exemplo além do da demanda (vários itens, valor quebrado, o outro tipo de cupom, duas regras juntas). É o que a quebra do plano e o revisor com sonda da TLC atacam.

## O que isso pede
1. **Na skill, cada critério pedir um caso além do exemplo da demanda** (vários itens, valor quebrado, a outra variante, regras juntas). É onde todos os modelos falham. Os bugs mais difíceis, pedidos na primeira contagem, entraram na seção "Com os 15 bugs".
2. **Na skill, "pare e espere" não vale quando o dev disse que não está disponível ou já aprovou o plano.** É o que fez o Luna parar.

## O que não foi medido
- Outros esforços (`low`, `high`, `xhigh`). Em `medium` os modelos fortes já pegam todos os bugs; `high` só mudaria a leitura do Luna e do Sonnet sem a skill.
- Os casos de preparar, plano, PR, retomar e retro.
- Cada linha tem 15 execuções por braço: diferenças pequenas de acerto (2 a 5 pontos) estão dentro do ruído.
