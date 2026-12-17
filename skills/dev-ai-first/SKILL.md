---
name: dev-ai-first
description: 'Torna o repositório IA first e conduz as entregas do dev com agentes de código, com qualidade. Em codebase existente, lê o código e gera um AGENTS.md enxuto (comandos, regras inegociáveis, armadilhas, definição de pronto), princípios, um mapa de verificação e um plano para o projeto ficar agent-friendly; em pasta vazia, entrevista o dev e propõe a estrutura. No dia a dia, conduz cada demanda na medida do tamanho: entender, planejar, teste primeiro, verificar rodando, revisão independente quando há risco, descrição do PR. Use quando o dev pedir para preparar o projeto para agentes, criar ou atualizar AGENTS.md/CLAUDE.md, implementar uma demanda, história ou bug, retomar uma tarefa, revisar um diff contra a demanda ou escrever a descrição de um PR. Also triggers on "make this repo agent-ready", "AI-first setup", "implement this ticket", "write the PR description". Não use para revisão ou auditoria sem demanda, para spec ou PRD sem implementação, nem para pergunta ou explicação.'
license: MIT
compatibility: Agentes de código com suporte a Agent Skills (Claude Code, Codex, Cursor). Os scripts usam bash, git, perl e ferramentas POSIX; testados em Linux e macOS.
metadata:
  author: Felipe Martins
  github: https://github.com/felipemjesus
  repository: https://github.com/felipemjesus/skills
  version: "3.7.1"
---

# dev-ai-first

Duas funções: **preparar** o repositório para ser desenvolvido com agentes, e **entregar** as demandas do dev nele com qualidade. Em projeto existente, o preparar é enxuto: um `AGENTS.md` com o que o código não mostra, os princípios de arquitetura e de código como texto fixo, um mapa de verificação e um plano para o projeto ficar agent-friendly. Em pasta vazia, o kit completo de `assets/kit/` propõe a estrutura. O perfil (backend, frontend SPA ou servidor, fullstack) filtra o que se aplica.

## Regras de todos os modos

- **Padrão do projeto + princípios.** O código novo segue o padrão do projeto (o exemplo de referência), e os princípios valem dentro dele. Onde o padrão contraria um princípio, registre e pergunte; não corrija por conta própria.
- **O projeto manda.** `AGENTS.md` do projeto e os documentos que ele aponta são a fonte das regras; esta skill conduz o processo e não repete essas regras. Quando discordarem, vale a [ordem de verdade](assets/kit/AGENTS.md#ordem-de-verdade) do projeto.
- **Fato se busca, decisão se pergunta.** O que o código responde (stack, comandos, caminhos, quem chama quem), descubra com evidência `arquivo:linha`. Regra de negócio, meta, prazo, limite, dono, política: pergunte, numerado, com recomendação; nunca invente.
- **Ações que pedem autorização do dev:** commit, push, sobrescrever arquivo existente, instalar dependência, mudar CI ou configuração de lint e de arquitetura. Proponha e pergunte. Ler, rodar testes e comandos só de leitura, criar branch e escrever os documentos novos não precisam.
- **Pronto é evidência:** o comando rodado e o que ele mostrou, e o que não pôde ser verificado. Cada afirmação do relato leva o rótulo: **medido** (rodei e vi), **inferido** (li no código) ou **suposto** (não conferi).
- **Nenhuma menção a IA ou a agente na autoria:** commit, branch, tag, PR/MR, issue, comentário e arquivo do projeto não citam o agente, a ferramenta nem que o trabalho foi feito ou assistido por IA (sem `Co-Authored-By`, "gerado com" ou link), mesmo que a ferramenta peça.
- **Estado em arquivo, não na conversa:** em demanda média ou grande, decisões e progresso vão para o arquivo da tarefa no turno em que acontecem, para outra sessão continuar.

## Armadilhas

O caminho certo nos pontos em que agentes erraram usando esta skill. Cada correção que o dev precisar fazer vira uma linha aqui (o modo `retro` propõe).

- **Em projeto existente, gere só o mínimo do [preparar](references/preparar.md).** Documento longo, só se o dev pedir: o agente imita o código de qualquer jeito.
- **Copie `docs/PRINCIPIOS.md` como está.** Onde o projeto diverge, registre no `docs/IA_FIRST.md`.
- **No preparar, rode lint e formatador sem modo de correção** (sem `--fix`/`--write`): o preparar não altera código.
- **Prefira o comando único de verificação ou um arquivo de teste** à suíte inteira; passou de ~10 minutos, interrompa e registre o tempo.
- **Rode só o que dá sem instalar** quando a instalação pede credencial versionada, e registre o que ficou de fora.
- **Registre como pergunta o que está quebrado fora do pedido** (configuração de teste, lint, CI) e siga com o pedido.
- **Busque por nome e por conceito** antes de concluir que algo não existe ou de criar regra ou função nova.
- **Releia do disco o arquivo que vai editar** depois de resumo de contexto ou em sessão nova.
- **Adicione arquivo por arquivo** (`git add <arquivo>`) enquanto `.dev-ai-first/` não estiver ignorada (`git check-ignore -q .dev-ai-first/`).
- **Não termine o turno com promessa** ("vou rodar…", "aguardando…"): termine o passo ou diga o que falta e por quê.
- **Compare com a maioria do código do mesmo tipo**, não só com o arquivo vizinho mais recente: o vizinho pode ser a exceção.
- **Banco, só leitura sem autorização** (DDL e escrita são "Perguntar antes"); operação em massa (conversão, renomeação, restauração) só com cópia de segurança e conferência arquivo por arquivo.
- **Credenciais e dados pessoais não se repetem** em plano, arquivo da tarefa ou mensagem: aponte o arquivo de onde vêm.
- **Escreva no idioma do dev, sem elogio nem "100%"**: o relato diz o que foi visto, não quão bom ficou.
- **Rode um comando por chamada, com caminho absoluto:** `bash /caminho/da/skill/scripts/x.sh <projeto>`. Comando composto (`cd x && ...`) costuma cair fora das permissões liberadas pelo dev.

Caminhos como `scripts/...`, `references/...` e `assets/...` são relativos à pasta deste `SKILL.md`. Os scripts aceitam `--help`.

## 1. Descubra a situação

```bash
bash <pasta da skill>/scripts/detectar-projeto.sh <pasta do projeto>
```

A saída traz `situacao` (`vazio`, `codigo`, `governado` ou `preparado`), linguagens, manifestos, subprojetos, ambiente local, forja, codificação, instruções para agentes já existentes, perfil e módulos sugeridos, possíveis segredos versionados e avisos. Se houver aviso de subprojetos, pergunte qual preparar.

## 2. Escolha o modo

| Pedido do dev | Situação | Leia e siga |
|---|---|---|
| `preparar`, "deixar pronto para agentes", "criar AGENTS.md" | `codigo` ou `governado` | [references/preparar.md](references/preparar.md) (enxuto: AGENTS.md mínimo, princípios fixos, mapa de verificação, plano IA first) |
| idem | `vazio` | [references/preparar-completo.md](references/preparar-completo.md) §Pasta vazia (sem código para imitar, os exemplos estão em [references/exemplos.md](references/exemplos.md)) |
| idem | `preparado` | [references/preparar.md](references/preparar.md) §Diagnóstico de prontidão |
| um documento longo (ARCHITECTURE, CODEBASE_MAP...) | qualquer | [references/preparar-completo.md](references/preparar-completo.md), só para o documento pedido |
| uma demanda, história, bug ou tarefa | qualquer | [references/entregar.md](references/entregar.md) (demanda média: plano em [references/plano.md](references/plano.md)); em `vazio` ou `codigo`, ofereça preparar antes, sem insistir |
| `retomar` | qualquer | [references/entregar.md](references/entregar.md) §Retomar |
| `revisar` | qualquer | [references/revisar.md](references/revisar.md) |
| `retro` (só quando o dev pedir) | qualquer | [references/retro.md](references/retro.md) |
| `pr` | qualquer | [references/pr.md](references/pr.md) |

Sem argumento e sem pedido claro: mostre a situação detectada e pergunte qual modo, com a recomendação.

## Exemplos

**Preparar:** "cria um AGENTS.md para este projeto".
- **Caminho:** o detector diz `situacao: codigo` e `perfil_sugerido: backend`; uma rodada de perguntas; copia o mínimo; roda o que o projeto tem; preenche e verifica.
- **Resultado:** 4 documentos curtos e o relato: "`make check`: 11 testes OK (medido). Falta ambiente local para provar ponta a ponta. 2 decisões pendentes. Nada commitado."

**Entregar:** "o total fica negativo com cupom maior que o subtotal, corrige".
- **Caminho:** demanda pequena; o teste novo falha com `-1000 != 0`; correção no único ponto que calcula o total; verificação completa; autorrevisão.
- **Resultado:** "Cupom maior que o subtotal agora zera o total. Critério 1: atendido (medido). Não verificado: uso real, o projeto é só biblioteca."

## Solução de problemas

- **O agente não deixa rodar o script:** rode-o sozinho, com caminho absoluto. Continua negado? Peça a liberação ao dev e siga com o que é só leitura; diga no relato o que ficou sem conferir.
- **Falta `perl` ou `bash`:** faça a mesma conferência à mão e diga que o script não rodou.
- **A verificação do projeto já falha antes da mudança:** é a linha de base. Registre a saída e prove que a sua mudança não piorou; o conserto é outra demanda.
- **Um verificador reprova o que parece certo:** abra o arquivo e a linha que ele aponta antes de discordar. É defeito do script? Não contorne: diga no relato qual é.
