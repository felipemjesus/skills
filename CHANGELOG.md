# Changelog

O que mudou em cada versão, da mais nova para a mais antiga, no formato [Keep a Changelog](https://keepachangelog.com/pt-BR/1.1.0/). Os motivos e as medições estão em [docs/dev-ai-first.md](docs/dev-ai-first.md#como-evoluiu) e em [docs/avaliacoes/](docs/avaliacoes/MODELO.md). Toda versão nova entra aqui: o `make verify` reprova a versão do `SKILL.md` que não estiver nesta página.

## Repositório

### 16/12/2026

#### Adicionado
- `--retomar` no `evals/rodar.py`, e parada quando a cota ou os créditos do agente acabam: as execuções seguintes não chamam o agente, o veredito fica inconclusivo, e `--retomar` refaz só as inválidas e as que faltaram.
- 5 bugs plantados que a demanda não dá com números (arredondamento, faixa por item, cupom fixo vencido, quantidade negativa e progressivo vencido): agora são 15, e a medida separa os modelos de 64% a 97% ([registro](docs/avaliacoes/dev-ai-first-3.6.1-matriz.md#com-os-15-bugs)).
- `--agente codex|agy` no `evals/rodar.py`: o mesmo caso roda no codex e no agy, cada um com uma home falsa e a skill em `.agents/skills`.
- `--esforco` no `evals/rodar.py`: o mesmo nível de raciocínio nos três agentes, gravado no `benchmark.json`. A matriz da 3.6.1 rodou toda em `medium`.
- `--precos` no `evals/rodar.py`: com o `api.json` do [models.dev](https://models.dev/), o custo do codex e do agy é estimado pelos tokens do registro. Conferido no claude: a mesma conta fica a até 3% do custo que ele informa. `--so-conferir` agora refaz a medida a partir do registro.
- Matriz da 3.6.1 em três agentes e sete modelos, com e sem a skill ([registro](docs/avaliacoes/dev-ai-first-3.6.1-matriz.md)).

### 15/12/2026

#### Adicionado
- Bugs plantados nos evals: 10 bugs nas três regras do projeto `pedidos`, rodados contra a suíte que o agente deixou. A coluna "Bugs pegos" entra nas tabelas do `rodar.py`, e pegar menos que a referência reprova ([docs/avaliacao.md](docs/avaliacao.md#bugs-plantados)).

### 01/12/2026

#### Adicionado
- Padrão de avaliação das skills ([docs/avaliacao.md](docs/avaliacao.md)): seis camadas, critério de aceite e registro por versão ([#9](https://github.com/felipemjesus/skills/pull/9)).
- Regras duras no `make verify` (description com "Use quando" e "Não use", referências citadas, `evals/<skill>/` obrigatório), `make nota` com o skill-validator da TLC em versão fixa e motor comum de evals num ambiente isolado ([#9](https://github.com/felipemjesus/skills/pull/9)).
- Este changelog, com a verificação de que a versão de cada skill está nele.

## dev-ai-first

### [3.8.0] - 17/12/2026

#### Adicionado
- `plano.md` e `entregar.md`, planejar: **quebra do plano**. Quando o plano tem porta de mão única ou escreve em sistema de terceiro (migração, backfill, contrato consumido por outro sistema, dependência nova, envio externo, deleção de dado), antes de ele ir ao dev, um subagente sem o histórico da conversa recebe só a demanda e o plano e procura cenários com valores em que o código planejado erraria ou os testes planejados deixariam passar um erro. Uma rodada; o que se confirma muda o plano, o que é regra de negócio vira decisão. O plano registra a linha `Quebra do plano:`.
- `scripts/conferir-testes.sh`: compara a mudança com a branch principal e reprova teste apagado, teste pulado ou isolado, supressão de lint ou de tipos sem issue e asserção a menos, salvo `Teste removido:` ou `Teste reduzido:` na mensagem do commit. O `entregar.md` o roda no passo 5 e antes de cada commit sugerido.

Avaliação: [registro da 3.8.0](docs/avaliacoes/dev-ai-first-3.8.0.md). No A/B com a 3.7.0 em seis modelos, os bugs pegos e o custo não mudam nos casos de avaliação, que não têm porta de mão única nem teste afrouxado. Com a quebra em toda demanda média, ela achou erro real no plano, mas custou de 12% a 67% a mais. Aceita com exceção: acerto do Opus 1 ponto abaixo e custo 12% acima, por uma execução.

### [3.7.0] - 16/12/2026

#### Adicionado
- `entregar.md`, teste primeiro: **um caso além do exemplo**. Cada critério ganha um teste do caso que a demanda não deu com número e que um erro comum trocaria (coleção com mais de um elemento, valor que não fecha a conta, a outra variante, a borda dos dois lados, as regras juntas). O resultado esperado do plano passa a pedir esse caso. Motivo: na matriz da 3.6.1, o que escapava dos testes com a skill era justamente isso ([registro](docs/avaliacoes/dev-ai-first-3.6.1-matriz.md)).

Avaliação: [registro da 3.7.0](docs/avaliacoes/dev-ai-first-3.7.0.md). No A/B simultâneo com a 3.6.2, os bugs pegos sobem no Haiku (91% para 97%), no Sonnet (91% para 93%) e no Hydrogen (86% para 94%). Aceita com exceção: acerto do Sonnet 2 pontos abaixo (uma execução) e custo do Hydrogen 12% acima.

### [3.6.2] - 16/12/2026

A skill não mudou: esta versão marca a avaliação nova ([#13](https://github.com/felipemjesus/skills/pull/13)).

#### Adicionado
- Evals com bugs plantados, rodados também no codex e no agy, com esforço fixo e custo estimado pelo models.dev (ver a seção Repositório, 15 e 16/12/2026).

Avaliação: [matriz da 3.6.1 em três agentes e sete modelos](docs/avaliacoes/dev-ai-first-3.6.1-matriz.md).

### [3.6.1] - 01/12/2026

#### Corrigido
- `preparar.md`: "item 9" apontava para o passo 9; agora diz que é o item da tabela do `IA_FIRST.md` ([#10](https://github.com/felipemjesus/skills/pull/10)).
- `preparar-completo.md`: a tabela do diagnóstico punha os itens 14 e 15 antes do 11 ([#10](https://github.com/felipemjesus/skills/pull/10)).

Avaliação: [registro da 3.6.1](docs/avaliacoes/dev-ai-first-3.6.1.md).

### [3.6.0] - 01/12/2026

A partir do feedback do Desafio Elevate da Tech Leads Club ([#8](https://github.com/felipemjesus/skills/pull/8)).

#### Adicionado
- "Não use para…" na description; sem ele, o catálogo da TLC bloqueava a skill.
- Exemplos e solução de problemas no `SKILL.md`.
- `--arquivo` em `verificar-links.sh` e `verificar-citacoes.sh`, para conferir o plano gravado.

#### Alterado
- Arquivo da tarefa só em demanda média ou grande, criado num passo só dele; vários comportamentos contam como demanda média.
- Caminho completo em todo comando de script; regras repetidas ficam num lugar só.

#### Corrigido
- `--alterados` saía com 1 quando nenhum `.md` tinha mudado; link de linha (`arquivo#L10`) era reprovado mesmo válido.
- `preparar.md` mandava refazer o passo 7 em vez do 8.

Avaliação: [registro da 3.6.0](docs/avaliacoes/dev-ai-first-3.6.0.md).

### [3.5.0] - 28/11/2026

#### Adicionado
- Rótulo em cada afirmação do relato: medido, inferido ou suposto ([#7](https://github.com/felipemjesus/skills/pull/7)).
- Sessão nova depois do plano aprovado, quando a conversa ficou longa.
- Item 10 no `IA_FIRST.md`: formatador e lint automáticos e comandos de verificação liberados.
- No `retro`: instrução repetida em sessões diferentes vira comando ou skill do projeto.

### [3.4.0] - 27/11/2026

#### Adicionado
- Plano para aprovação (`references/plano.md`), com fatos citando a linha, decisões numeradas, mudanças por camada e "Replanejar se:" ([#6](https://github.com/felipemjesus/skills/pull/6)).
- Seção Entrega no arquivo da tarefa; a descrição do PR parte dela.
- Regras: nenhuma menção a IA em commit, branch ou PR; não terminar o turno com promessa; banco só para leitura sem autorização.

#### Alterado
- O agente para até a aprovação do plano, e uma pergunta do dev não conta como aprovação.
- Pronto exige rodar ponta a ponta quando a mudança é visível ou depende de configuração; verificação que não rodou aparece como pendente.
- Commit só com a linha de assunto.

### [3.3.0] - 15/11/2026

#### Adicionado
- Modo `retro`, só sob pedido: propõe mudanças no ambiente do agente a partir da sessão ([#5](https://github.com/felipemjesus/skills/pull/5)).
- Na revisão, veredito separado para Demanda e Padrões.
- No PR, porta de mão única ou dupla e evidência antes e depois.

### [3.2.0] - 14/11/2026

#### Adicionado
- Teste oco: teste que passaria com a função devolvendo vazio não prova nada ([#4](https://github.com/felipemjesus/skills/pull/4)).
- Disjuntor: depois de duas correções que falham, conferir a premissa e replanejar.
- Gate por métrica no diff como sugestão no `IA_FIRST.md`.

### [3.1.0] - 14/11/2026

#### Adicionado
- Seção Armadilhas no `SKILL.md`, com os erros que agentes cometeram nas avaliações ([#3](https://github.com/felipemjesus/skills/pull/3)).
- `--help`, códigos de saída e `--limite` em todos os scripts.
- Evals sintéticos e teste de ativação em `evals/dev-ai-first/`.

#### Corrigido
- A description sem aspas tornava o YAML do frontmatter inválido para parsers estritos ([#2](https://github.com/felipemjesus/skills/pull/2)).

### [3.0.0] - 13/11/2026

Depois de quatro rodadas em projetos reais, com A/B às cegas: documento longo gerado por agente não melhorou o código ([#1](https://github.com/felipemjesus/skills/pull/1)).

#### Alterado
- Preparar enxuto em projeto existente: `AGENTS.md` curto, `PRINCIPIOS.md`, `VERIFICACAO.md` e `IA_FIRST.md`. O kit completo fica para pasta vazia ou documento pedido.
- Entrega proporcional ao tamanho da demanda; revisão independente só quando há risco.

#### Adicionado
- Situação `governado`, para projetos que já têm instruções para agentes.
- `verificar-citacoes.sh`, que confere `arquivo:linha` e caminhos citados.

### [1.0.0] - 05/11/2026

Primeira versão publicada: a enviada ao Desafio Elevate, com metadados e ajustes para os scripts rodarem também no macOS. Não houve versão 2.x publicada.

#### Adicionado
- Modos preparar (pasta vazia ou código existente) e entregar (entender, planejar, teste primeiro, verificar, revisar, PR), com os atalhos `retomar`, `revisar` e `pr`.
- Kit de documentos para agentes em `assets/kit/` e os scripts `detectar-projeto.sh`, `copiar-kit.sh`, `listar-marcadores.sh` e `verificar-links.sh`.

[3.8.0]: https://github.com/felipemjesus/skills/releases/tag/v3.8.0
[3.7.0]: https://github.com/felipemjesus/skills/releases/tag/v3.7.0
[3.6.2]: https://github.com/felipemjesus/skills/releases/tag/v3.6.2
[3.6.1]: https://github.com/felipemjesus/skills/releases/tag/v3.6.1
[3.6.0]: https://github.com/felipemjesus/skills/releases/tag/v3.6.0
[3.5.0]: https://github.com/felipemjesus/skills/releases/tag/v3.5.0
[3.4.0]: https://github.com/felipemjesus/skills/releases/tag/v3.4.0
[3.3.0]: https://github.com/felipemjesus/skills/releases/tag/v3.3.0
[3.2.0]: https://github.com/felipemjesus/skills/releases/tag/v3.2.0
[3.1.0]: https://github.com/felipemjesus/skills/releases/tag/v3.1.0
[3.0.0]: https://github.com/felipemjesus/skills/releases/tag/v3.0.0
[1.0.0]: https://github.com/felipemjesus/skills/releases/tag/v1.0.0
