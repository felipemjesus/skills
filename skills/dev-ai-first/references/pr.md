# Descrição do PR (ou MR)

Objetivo: uma descrição que o revisor humano confere contra o diff sem precisar perguntar nada. Toda afirmação dela é verificável no diff ou na saída de um comando.

## Coletar
1. Branch base: a principal do projeto (`AGENTS.md` ou `CONTRIBUTING.md`; senão `git symbolic-ref refs/remotes/origin/HEAD`).
2. `git log --oneline <base>..HEAD` e `git diff --stat <base>...HEAD`; leia o diff inteiro, não só o resumo. Alterações não commitadas: avise que ficam fora do PR.
3. O arquivo da tarefa (`.dev-ai-first/<branch>.md`) e o plano (`<branch>.plano.md`), se existirem: critérios, decisões, evidências, não verificado, a seção Entrega e o "Fora do escopo".
4. O modelo do projeto (`.github/pull_request_template.md`, `.gitlab/merge_request_templates/` ou equivalente). Sem modelo, use as seções abaixo.

## Escrever
Preencha o modelo do projeto; sem modelo, use:

- **O quê:** 1 a 3 frases.
- **Por quê:** a issue e o contexto que o código não mostra.
- **Como foi verificado:** antes e depois: a saída do RED (teste falhando pelo motivo certo antes da implementação) e a saída verde; comandos rodados e o que foi observado; em bug, a hipótese que se confirmou; por último, o que não foi verificado e por quê. "Testes verdes" sozinho é afirmação, não evidência.
- **Impacto, riscos e rollback:** primeira linha: porta de **mão única** ou **mão dupla** (dá para desfazer só com revert?) e raio de impacto em uma palavra (local, módulo, sistema, externo); migração, envio externo e deleção de dado são sempre mão única. Depois: dados e migrações, contratos públicos (endpoints, eventos, API de módulo), compatibilidade, como desfazer.
- **Checklist de design:** as respostas, uma linha cada.
- **Perguntar antes:** cada item do diff que exigia autorização (dependência, migração, contrato, configuração), com a autorização citada literalmente (a frase da demanda que o exige, a resposta do dev, ou a linha de "Decisões registradas" do `AGENTS.md`).

Regras:
- Sem dados do arquivo da tarefa (`/dev-ai-first pr` avulso), não invente o RED nem as decisões: escreva "não registrado" e pergunte ao dev o que souber.
- Confira cada frase contra o diff antes de entregar: afirmação que o diff não sustenta sai.
- PR com mais de ~400 linhas alteradas (sem gerados) ou com mais de um assunto: sugira dividir.
- Nenhuma menção a IA, agente ou ferramenta na descrição, no título ou nos commits (sem `Co-Authored-By` nem "gerado com").

## Entregar
Mostre a descrição ao dev e grave-a no arquivo da tarefa. Abra o PR/MR (`gh pr create`, `glab mr create`) só se o dev pedir; push é ação dele.
