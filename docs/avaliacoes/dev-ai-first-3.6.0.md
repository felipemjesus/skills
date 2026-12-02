# dev-ai-first 3.6.0

**Data:** 01/12/2026 · **Commit:** `91234bf` · **Comparada com:** 3.5.0 (`v3.5.0`, `441dd74`) · **O que mudou:** escopo negativo na description, verificadores corrigidos, exemplos e solução de problemas no `SKILL.md`, arquivo da tarefa só em demanda média ou grande, depois do feedback do Desafio Elevate da TLC.

## 0. Regras
`make verify` verde. A 3.5.0 é reprovada por três regras: description sem escopo negativo e `references/exemplos.md` e `references/plano.md` não citados.

## 1. Nota
| | 3.5.0 | 3.6.0 |
|---|---|---|
| Juiz (média de 7 critérios) | 68,6 | **82,9** |
| TrustScore com o juiz | 86, bloqueada | **93**, liberada |
| Na banca da TLC (outro juiz: 73) | 89 | não avaliada |

**Juiz:** uma sessão nova do `claude-opus-5-5`, no ambiente isolado, só com leitura, sem a skill instalada e sem acesso ao histórico da mudança. Recebeu as duas versões como A e B, sorteadas e sem o número de versão, e leu o `SKILL.md` e todas as references das duas (US$ 0,93). Os juízes são diferentes, então a coluna da banca não se compara com as outras.

| Critério | 3.5.0 | 3.6.0 | Justificativa do juiz para a 3.6.0 |
|---|---|---|---|
| clareza | 70 | 80 | instruções ramificadas; "sugira o gate no diff (item 9)" no passo 8 do `preparar.md` parece apontar para o passo 9, mas é o item 9 do `IA_FIRST.md` |
| completude | 70 | 85 | cobre os modos e os erros (solução de problemas, retomar sem arquivo); o ambiente local do preparar enxuto é pouco detalhado |
| precisão | 65 | 85 | flags e âncoras conferem com os scripts; a tabela do diagnóstico em `preparar-completo.md` põe os itens 14 e 15 antes do 11 |
| estrutura | 80 | 85 | roteamento em tabela e references numeradas; Armadilhas é uma lista longa sem grupos |
| exemplos | 55 | 80 | dois pares pedido → resultado no `SKILL.md`; faltam revisar, pr e retomar |
| boas práticas | 80 | 90 | teste primeiro, teste oco, disjuntor, revisão sem as justificativas do autor |
| concisão | 60 | 75 | ainda há repetição entre o `SKILL.md` e as references |

O juiz errou num ponto: citou "~10 minutos" como repetido na 3.6.0, mas ele aparece uma vez só. Os dois defeitos de texto que ele achou (o "item 9" ambíguo e a ordem da tabela) já existiam na 3.5.0 e ficam para a próxima versão.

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
- **Juiz:** uma rodada só, de um modelo do mesmo fornecedor que executa a skill.
- **Não medido:** os casos de PR, retomar e retro; frontend; o pedido de bug que não ativa a skill.
- **Amostra:** 3 execuções por caso, num projeto sintético pequeno, com agente sem dev para responder.
