# dev-ai-first 3.6.0

**Data:** 01/12/2026 · **Commit:** `91234bf` · **Comparada com:** 3.5.0 (`v3.5.0`, `441dd74`) · **O que mudou:** escopo negativo na description, verificadores corrigidos, exemplos e solução de problemas no `SKILL.md`, arquivo da tarefa só em demanda média ou grande, depois do feedback do Desafio Elevate da TLC.

## 0. Regras
`make verify` verde. A 3.5.0 é reprovada por três regras: description sem escopo negativo e `references/exemplos.md` e `references/plano.md` não citados.

## 1. Nota
| | 3.5.0 | 3.6.0 |
|---|---|---|
| TrustScore sem juiz | 88, bloqueada | 95, liberada |
| Na banca da TLC (juiz 73) | 89 | não avaliada |

Sem juiz, a fórmula tira o critério de qualidade e redistribui o peso; a nota não se compara com a da banca. O juiz desta versão ainda não rodou: falta uma sessão nova, sem o histórico da mudança, avaliando as duas versões sem saber qual é a nova.

## 2. Ativação
20 pedidos, 3 repetições por versão, ambiente isolado, `claude-sonnet-5-5`, US$ 4,17.

| | 3.5.0 | 3.6.0 |
|---|---|---|
| treino | 11/12 | 11/12 |
| validacao | 7/8 | **8/8** |
| negativos que ativaram | 0 de 10 | 0 de 10 |

Mudaram: "revise o diff desta branch contra os critérios da demanda" (0 → 0,67), "escreve a descrição do PR desta branch" (0,67 → 1) e "retoma a tarefa..." (0,67 → 1). Os 5 negativos novos são vizinhos de skills que vêm com o agente (code review, segurança, PRD, simplificação, notas de versão). "tem um bug... corrige" não ativou em nenhuma das duas.

## 3. Comportamento
9 casos, 3 execuções por versão alternadas, 60 execuções, nenhuma inválida. Ambiente isolado (sem CLAUDE.md, memória, plugins nem MCP de quem avalia), `claude-sonnet-5-5`, agente 2.1.328, US$ 11,70.

| | Execuções | Acerto | Custo médio (US$) | Tokens |
|---|---|---|---|---|
| 8 casos, 3.5.0 | 24 | 100% | 0,218 | 391 mil |
| 8 casos, 3.6.0 | 24 | 100% | 0,197 (−9,6%) | 321 mil (−18%) |
| demanda média, 3.5.0 | 3 | 100% | 0,210 | 334 mil |
| demanda média, 3.6.0 | 3 | 100% | 0,365 (**+74%**) | 767 mil |
| os 9 casos, ponderados | 27 × 27 | 100% × 100% | 0,217 × 0,216 | |

**Veredito:** aceita nos 8 casos; só com exceção na demanda média.

Nas entregas pequenas, a 3.6.0 deixou de criar o arquivo da tarefa (de 13 em 15 execuções para 0) e teve 2 comandos negados, contra 14. Na demanda média, as duas criaram o arquivo nas 3 execuções; a 3.6.0 fez a revisão por subagente que o roteiro pede em 2 delas, e a 3.5.0 em nenhuma. O código saiu certo nas duas: o caso é fácil demais para a revisão mostrar ganho.

O caso médio rodou numa cópia que juntava a 3.6.0 e o padrão de avaliação, porque ainda não estava na branch do padrão.

## 4. Projeto real às cegas
Não se aplica: nenhum modo novo nem processo novo.

## 5. Utilidade
Não se aplica: skill já publicada.

## Decisão
**Aceita com exceção.** Custo 74% maior na demanda média, porque o agente passou a seguir a revisão independente que o roteiro já exigia. Aprovada pelo dono em 01/12/2026. No total dos 9 casos o custo ficou igual.

## O que falhou e o que não foi medido
- **Gate `verificar-tarefa.sh`:** retirado. Rodou em 1 de 3 entregas médias e não pegou nada.
- **Medidas anteriores, no ambiente pessoal** (com Ponytail e regras globais): não valem para quem instala a skill e não se comparam com estas.
- **Não medido:** o juiz (camada 1); os casos de PR, retomar e retro; frontend; o pedido de bug que não ativa a skill.
- **Amostra:** 3 execuções por caso, num projeto sintético pequeno, com agente sem dev para responder.
