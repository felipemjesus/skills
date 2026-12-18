# dev-ai-first

Skill que torna o repositório **IA first** e conduz as entregas do dev com agentes de código (Claude Code, Codex, Cursor, Copilot) **com qualidade**.

Autor: Felipe Martins ([@felipemjesus](https://github.com/felipemjesus)) · criada para o Desafio Elevate da [Tech Leads Club](https://www.techleads.club) · código em [skills/dev-ai-first](../skills/dev-ai-first)

**Demo (4min51, narrada e com legendas):** [youtu.be/E3Ixk_QQfMU](https://youtu.be/E3Ixk_QQfMU). Mostra como a skill surgiu, o uso na prática (preparar um backend legado e entregar uma demanda) e as vantagens.

## O problema

O dev pede algo ao agente e recebe código fora da arquitetura, sem teste, com regra de negócio inventada e documentação esquecida. Faltam duas coisas:

1. **Contexto no repositório:** o agente não sabe a stack, os comandos, onde fica cada coisa, qual código imitar, o que precisa perguntar. Então adivinha.
2. **Um ciclo de entrega:** sem um roteiro, o "pronto" vira "os testes passaram" (quando há testes), e ninguém confere o diff contra o que foi pedido.

Já existe um kit de documentos para isso (`AGENTS.md`, `ARCHITECTURE.md`, `CODEBASE_MAP.md`, ADRs...), mas adotá-lo é manual: copiar arquivos, preencher centenas de marcadores e, depois, lembrar de seguir o kit a cada demanda. E, como mostrou a avaliação da seção 5, documento longo gerado por agente não melhora o código que o agente escreve. O que melhora é o agente conseguir **provar** que terminou.

## O que a skill faz

| Modo | Quando | O que faz |
|---|---|---|
| **Preparar** · código existente | projeto que já roda | **enxuto:** detecta perfil (backend, frontend SPA ou servidor, fullstack), **roda** o que o projeto tem (verificação, testes, lint, build) e gera 4 arquivos curtos: `AGENTS.md` só com o que o código não mostra (comandos, regras inegociáveis com `arquivo:linha`, armadilhas, pronto), `docs/PRINCIPIOS.md` fixo, `docs/VERIFICACAO.md` (como provar cada funcionalidade rodando o sistema) e `docs/IA_FIRST.md` (diagnóstico e plano para o projeto ficar agent-friendly, em demandas priorizadas) |
| **Preparar** · já governado | o projeto tem instruções próprias para agentes | não toca nelas; acrescenta só o que falta e propõe o resto |
| **Preparar** · pasta vazia | projeto novo | entrevista em 2 rodadas (projeto e domínio → stack, perfil e estrutura), com recomendação em cada pergunta; o kit completo propõe a estrutura (fatias verticais, ADRs) |
| **Preparar** · documento longo | sob pedido | `ARCHITECTURE.md`, `CODEBASE_MAP.md`, `CODING_GUIDELINES.md`... copiados só se pedidos, filtrados por estrutura, perfil e módulos |
| **Entregar** | toda demanda | proporcional ao tamanho: linha de base da verificação → critérios da demanda → exemplo de referência → plano com porta de mão única quebrado por subagente antes de ir ao dev → teste primeiro observado (falha, depois passa) → implementar → verificar rodando, com script que reprova teste enfraquecido → revisão independente por subagente **quando há risco** (demanda média/grande, perguntar antes, segurança, verificação que não rodou) → descrição do PR |
| `retomar` | sessão nova ou contexto resumido | continua a demanda pelo arquivo de estado, conferindo com `git log`/`git diff` |
| `revisar` | qualquer diff | revisão por subagente sem o histórico da conversa: "decidido × feito" e achados com `arquivo:linha` |
| `pr` | antes de abrir o PR | descrição a partir do diff: o quê, por quê, como foi verificado (com o teste falhando antes), o que não foi verificado, autorizações |

Princípios que valem em todos os modos:
- **Padrão do projeto + princípios.** O código novo imita o vizinho do mesmo tipo, e os princípios de arquitetura e de código valem dentro dele. Onde o padrão contraria um princípio, o agente registra e pergunta; não corrige por conta própria.
- **O projeto manda.** Depois de preparado, as regras estão no `AGENTS.md` do projeto; a skill conduz o processo e não repete as regras.
- **Fato se busca, decisão se pergunta.** Nunca inventa regra de negócio, meta, limite ou dono.
- **Nada irreversível sem pedido:** não commita, não dá push, não sobrescreve arquivo, não instala dependência, não muda CI ou lint sozinha.
- **Pronto é evidência:** comando rodado e o que ele mostrou, mais o que não foi verificado. Cada afirmação do relato diz se foi medida, inferida ou suposta.
- **Estado em arquivo:** a demanda média ou grande fica em `.dev-ai-first/<branch>.md` (fora do versionamento), para outra sessão continuar.

## Como usar

**Instalar** com a CLI [`skills`](https://www.npmjs.com/package/skills), que detecta o agente (Claude Code, Codex, Cursor...):

```bash
npx skills add felipemjesus/skills --skill dev-ai-first
```

Ou à mão, a partir de um clone deste repositório:

```bash
cp -r skills/dev-ai-first ~/.claude/skills/dev-ai-first
```

**Exemplos de prompt:**

```
/dev-ai-first preparar
```
```
/dev-ai-first Criar o comando único de verificação do backend: lint dos arquivos alterados e as suítes unitárias, e rodar no CI nos PRs.
```
```
/dev-ai-first retomar
/dev-ai-first revisar
/dev-ai-first pr
```

Sem a barra, a skill também é acionada por pedidos como "prepara este repositório para agentes", "implementa esta história", "escreve a descrição do PR".

## Estrutura

```
skills/dev-ai-first/
├── SKILL.md                    # regras de todos os modos e roteamento por situação (curto)
├── references/
│   ├── preparar.md             # preparar enxuto (padrão em projeto existente) e projeto governado
│   ├── preparar-completo.md    # kit completo: pasta vazia ou documento longo sob pedido
│   ├── entregar.md             # ciclo de entrega proporcional, arquivo da tarefa, retomar
│   ├── revisar.md              # revisor independente, com fim definido
│   ├── pr.md                   # descrição do PR ou MR
│   └── exemplos.md             # exemplos mínimos, só para pasta vazia
├── scripts/
│   ├── detectar-projeto.sh     # situação, perfil, módulos, ambiente, forja, codificação, segredos (sem o valor)
│   ├── copiar-kit.sh           # --minimo, ou estrutura/perfil/módulos/arquivos; nunca sobrescreve; manifesto
│   ├── conferir-testes.sh      # teste apagado, pulado, lint suprimido sem issue ou asserção a menos reprova
│   ├── listar-marcadores.sh    # AGENTE / USUARIO / VERIFICAR; só AGENTE reprova
│   ├── verificar-links.sh      # links, âncoras e linhas; --alterados para só o que mudou, --arquivo para um só
│   └── verificar-citacoes.sh   # arquivo:linha e caminhos citados existem; --mostrar (segredos mascarados)
└── assets/
    ├── minimo/                 # os 4 documentos do preparar enxuto
    ├── kit/                    # kit completo, com blocos condicionais por estrutura, perfil e módulo
    ├── kit-indice.tsv          # módulo e propósito de cada arquivo do kit
    └── kit-exemplos.txt        # nomes ilustrativos que não podem sobrar no projeto
```

O `SKILL.md` carrega só a referência do modo em uso. O kit completo em `assets/kit/` só é lido em pasta vazia ou quando o dev pede um documento longo. O roteiro de avaliação da skill está em [avaliacao.md](avaliacao.md).

## Como evoluiu

A skill é a última etapa de um trabalho de cerca de 9 dias (28/10 a 05/11).

### 1. Do princípio ao kit (28/10 a 01/11)

- **Ponto de partida:** os princípios que eu queria ver no código (SOLID, DDD, TDD, arquitetura hexagonal, CQRS) e a pergunta: que documentos fazem um agente de código seguir esses princípios?
- **Dois kits:** `dev-por-agentes`, para repositório desenvolvido com agentes, e `aplicacao-de-ia`, para produto com LLM. Cada um em três versões: agnóstico, TypeScript e PHP.
- **Decisões de direção**, cada uma registrada com o porquê:
  - **framework first:** nada artesanal se o framework já oferece;
  - **interfaces só nas fronteiras** (sistema externo, LLM, API pública entre módulos);
  - **matriz de responsabilidades:** controller sem repository, ORM só no repository, regra de negócio nas entidades;
  - **versão estável mais recente e sintaxe atual**, sem número de versão nos documentos;
  - **nomes sem preposição** (`ItemPedido`, `ConsultaCreditoPort`);
  - **tamanho de código por papel**, não um número único.
- **Análise de cerca de 27 aplicações reais** (PHP e TypeScript, de produção e de estudo), para o kit descrever problemas que aparecem de verdade. No meio dela, corrigi o rumo: o foco é arquitetura e legibilidade, não a escolha de ferramentas.

### 2. Ensaios: medir o kit em vez de confiar nele (02/11 a 05/11)

Para saber se o kit funcionava, montei um ensaio automatizado:
- um agente recebe um projeto vazio só com o kit TypeScript;
- implementa uma trilha de **9 demandas** num domínio diferente dos exemplos do kit: iniciar o projeto, cadastro, fluxo de aprovação, listagem, devolução, bug, contribuição externa, demanda ambígua e pressão por atalho;
- tudo numa sessão contínua, com configuração isolada e sem ver a rubrica;
- **um agente avaliador**, em contexto limpo, mede o resultado contra a rubrica.

Foram **6 rodadas completas**, de 3h a 3h30 e cerca de US$ 70 cada. Cada falha que se repetia virou mudança no kit, e a rodada seguinte conferia se a falha sumiu:

| O agente fazia | O kit passou a ter |
|---|---|
| Aceitou que o lint barrava os exemplos do próprio kit, trocou classes por 68 funções soltas e **reescreveu o `CODING_GUIDELINES.md` sem perguntar** | exemplos validados contra o lint do kit; orientação a objetos verificada por máquina; mudar convenção virou "perguntar antes" → **0 funções soltas** |
| Copiava os nomes dos exemplos para as dependências (até `pedido` num domínio de biblioteca): só 21% tinham o nome do tipo | regra "dependência leva o nome do tipo", com os exemplos corrigidos → **97%, depois 100%** |
| Preenchia os marcadores `{{...}}` inventando: o `SECURITY.md` afirmava recursos que não existiam, e sobraram 112 marcadores | marcadores `{{AGENTE:}}` (o agente preenche com evidência) e `{{USUARIO:}}` (o dev decide; nunca inventar) e a regra "o documento descreve o projeto como ele é" |
| Ignorava o "perguntar antes" a partir da segunda demanda (dependências, docker, migrações) | "perguntar é não fazer a mudança"; a demanda autoriza só o que necessariamente exige, citando as palavras exatas |
| Editou a configuração do lint "porque o documento mandava" | **ordem de verdade:** configuração e verificações > ADR > documentos. Nunca mudar a configuração para seguir um documento |
| Contornou o lint trocando a API do ORM por SQL cru | trocar a API recomendada para escapar de uma regra exige pergunta |
| Escrevia handlers de 56 a 60 linhas, com a mesma montagem copiada em 7 handlers | limite verificado por papel e regra do "passo comum" → **maior método caiu para 26 linhas** |
| Deu três sentidos para "aguardando" e dois para "bloqueado" | "um conceito, uma definição": quem muda um conceito lista todos os leitores; deixar um leitor na definição antiga vira pergunta, nunca suposição |
| Deixou entidade com status sem tabela de transições e pôs regra no repository | tabela de transições obrigatória e verificada; repository não usa outro repository |

**A lição que mais influenciou a skill: regra só escrita não mudou o comportamento do agente; limite verificado mudou.** Por isso a skill traz scripts de verificação e um diagnóstico de prontidão centrado no "comando único de verificação".

**Limites dos ensaios**, para não superestimar:
- A nota da rubrica ficou entre 94% e 97,5% nas 6 rodadas porque a própria rubrica foi endurecida no caminho. A evolução aparece nas métricas acima, não na nota.
- Não rodei a condição "sem kit". Por isso não afirmo quanto do resultado se deve ao kit.
- Só o kit TypeScript foi ensaiado.

### 3. Do kit à skill (05/11)

Adotar o kit ainda era manual: copiar arquivos, preencher centenas de marcadores e lembrar de seguir o kit a cada demanda. A skill automatiza a adoção (Preparar) e o uso diário (Entregar). Ela foi testada num projeto real, um backend real em produção, em Node/Express/Sequelize, com legado e 4 estilos de código convivendo. Rodou num clone isolado, com configuração limpa e permissões restritas como as de um dev:

| Execução | O que aconteceu | O que mudou na skill |
|---|---|---|
| **Preparar** (leitura) | Detectou "código existente", leu o projeto com 4 subagentes em paralelo e parou **antes de gravar** com 7 decisões, cada uma com recomendação. Achou 4 estilos de código convivendo, CI que só faz deploy, `npm test` que sai com erro de propósito, testes vitest que nenhum script roda, e que "cliente" no código é o tenant. | O agente rodou `cd <skill> && bash scripts/...`: comando composto é negado quando o dev libera só comandos simples. O `SKILL.md` passou a mandar rodar os scripts pelo caminho absoluto, um por chamada. |
| **Preparar** (escrita) | 22 documentos, `AGENTS.md` com 145 linhas, nenhum marcador do agente pendente e 58 decisões do dev marcadas "a definir" em vez de inventadas. Diagnóstico: o agente não tem como provar que terminou. A **revisão independente** conferiu ~140 afirmações dos documentos contra o código e achou **16 erradas**, corrigidas antes do relatório; achou também um possível furo de isolamento entre clientes num endpoint. | O `cp` do kit foi negado (lê de fora do projeto) e o agente gravou 22 arquivos um a um. Nasceu o `scripts/copiar-kit.sh`, que copia sem sobrescrever e lista conflitos. |
| **Correção do dev** | Informei o significado de um perfil de usuário que a skill tinha deixado "a definir". A skill achou a referência no código que a leitura inicial tinha perdido, **admitiu o erro** e abriu uma pergunta nova (relação com uma flag do cadastro de clientes) em vez de presumir. | — |
| **Entregar** (planejamento) | Demanda: *"Criar o comando único de verificação do backend: lint dos arquivos alterados e as suítes unitárias, e rodar no CI nos PRs."* Antes de propor, mediu: 844 testes unitários verdes, 15 falhas em arquivos sem script, 675 erros de lint. Parou com 5 decisões, cada uma com cenário de borda (*"corrigir uma linha num arquivo legado com 57 erros de lint obriga a limpar o arquivo inteiro?"*). | O arquivo de estado da demanda ficava em `.git/`, e o agente bloqueia escrita ali. Mudou para `.dev-ai-first/<branch>.md`, com proposta de `.gitignore` no Preparar e proibição de `git add -A` enquanto não estiver ignorado. |
| **Entregar** (implementação) | `npm run verificar` (lint dos alterados com a regra "não pode piorar" + todas as suítes `test:*:unit`) e workflow de CI nos PRs, **sem dependência nova**. Teste primeiro com RED pela asserção; **sabotagem** para provar que o comando falha (erro de lint plantado, asserção invertida), desfeita depois; revisão independente em duas rodadas; documentos do projeto atualizados no mesmo diff. Quando o lint reclamou, **trocou o código em vez de afrouxar a configuração**. Declarou o que não verificou (Actions no GitHub, Node 20, `npm ci`). | — |

Custo total das sessões: cerca de US$ 23 (preparar US$ 14,37; entregar US$ 8,38).

Lições que ficaram:
- **A revisão independente compensa:** 16 de ~140 afirmações dos documentos gerados estavam erradas. Sem ela, o agente seguinte confiaria nelas.
- **"Fato se busca, decisão se pergunta" segura o agente:** nas duas sessões ele parou antes de gravar ou implementar, com perguntas concretas, e não inventou regra de negócio.
- **Permissões reais quebram roteiros ingênuos:** os três defeitos achados no uso foram de ambiente (comando composto, leitura fora do projeto, escrita em `.git/`), não de conteúdo. Só apareceram rodando com as permissões restritas que um dev usaria.

A conversa completa, anonimizada, está em [dev-ai-first-sessoes.md](dev-ai-first-sessoes.md).

### 4. Publicação (06/11)

Ao preparar a skill para este repositório público:
- **Portabilidade:** três trechos dos scripts só funcionavam no GNU/Linux (`find -printf`, `sed \L`, `xargs -r`), e o locale `C.UTF-8` não existe no macOS, o que faria âncoras com acento serem acusadas como quebradas. Foram reescritos com recursos POSIX, com `perl` como alternativa no macOS.
- **Testes:** 20 testes automatizados dos scripts e do validador de skills, cobrindo os casos que deram problema no uso real (arquivo existente não é sobrescrito, `AGENTS.md` de outra origem não conta como kit, âncora com acento). Uma sabotagem confirmou que os testes pegam regressão.
- **CI:** `make verify` roda em Linux e macOS a cada push e pull request.

### 5. Avaliação com projetos reais (13/11)

Até aqui a skill tinha sido testada num único projeto. Para medir de verdade, rodei-a em **28 repositórios reais** (cópias isoladas, com nomes neutros, sem `.env` e sem nenhuma informação dos projetos nos relatórios), em quatro rodadas. O roteiro está em [avaliacao.md](avaliacao.md).

- **Camada 1, scripts nos 28 repositórios:** o detector só via instruções para agentes na raiz (viu 6 de 119), não dava pista de linguagem quando não havia manifesto e não via subprojetos mais fundos. O verificador de links levava até 139 s e acusava links quebrados antigos do projeto. Os dois foram reescritos: o verificador passou a 0,14 s.
- **Camada 2, a skill inteira em 3 projetos de perfis diferentes:** um frontend SPA já governado pelo time, um fullstack e um legado sem manifesto, sem testes e fora de UTF-8.

| Rodada | O que mudou | Tokens para preparar | Esforço gasto com o kit |
|---|---|---|---|
| 1 (linha de base) | — | 229 mil | ~50% |
| 2 | kit em módulos, índice e blocos condicionais; AGENTS.md menor; scripts novos | 167 mil | ~55% |
| 3 | princípios separados da estrutura; perfis backend/frontend/fullstack; mapa de verificação | 187 mil | ~55–60% |
| **4** | **preparar enxuto + entregar proporcional** | **105 mil** | **~25%** |

O que decidiu a rodada 4 foram dois testes A/B **às cegas**: a mesma demanda implementada com e sem a skill, e um juiz independente lendo só os diffs.

| Teste | Resultado |
|---|---|
| Documentos longos gerados pela skill × nenhum documento | **sem documentos: 2 vitórias e 1 empate**, e os documentos custaram 30% a mais. Num caso, uma afirmação do documento desviou o agente do padrão real do código. É o mesmo resultado de um estudo recente com Claude Code, Codex e Qwen: arquivo de contexto gerado por LLM não melhora o sucesso e encarece a execução |
| Modo entregar × agente puro, **sem conseguir rodar nada** | 1 vitória mínima da skill e 2 empates, com +56% de custo |
| **Skill da rodada 4 × agente puro, os dois rodando testes de verdade** | **skill: 2 vitórias e 1 empate; 0 bug grave contra 1** |

Lições:
- **Documento longo gerado não se paga.** O agente imita o código vizinho de qualquer jeito. O que ajuda é pouco texto com o que o código não mostra (comandos, regras inegociáveis, armadilhas) e o projeto ser verificável.
- **Princípio e estrutura não podem estar no mesmo texto.** Quando o kit misturava os dois, o agente reescrevia os princípios para caberem no projeto. Agora os princípios vão num arquivo fixo e a estrutura é a do projeto.
- **A diferença está em provar.** No legado sem testes, o agente com a skill montou um teste fora do repositório, viu falhar e depois passar, e com isso tratou um caso de borda que o agente puro deixou aberto, com um bug grave. É a mesma conclusão de quem trabalha com agentes em escala: o que dá confiança é verificação executável, não instrução.
- **Revisão independente com fim definido** achou riscos reais em todas as rodadas (promessa falsa numa especificação, sobrescrita concorrente, dado que seria inventado). Na v4 ela roda só quando há risco, para não pesar em demanda pequena.
- **Segurança:** o detector passou a achar credenciais embutidas em URLs, e o `--mostrar` nunca imprime a linha de um possível segredo.

**Limites:** 3 projetos e uma execução por braço, demandas pequenas, juiz e implementador do mesmo fabricante de modelo, e parte dos projetos sem como rodar o backend.

### 6. Alinhamento com o padrão Agent Skills (14/11)

O [agentskills.io](https://agentskills.io) reúne a especificação e as boas práticas do formato. O cabeçalho e o tamanho do `SKILL.md` já seguiam o padrão. Três ajustes vieram dele:

- **Armadilhas no `SKILL.md`.** Os 10 erros que agentes cometeram nas rodadas 1 a 4 agora ficam no próprio `SKILL.md`, cada um com a correção: editar os princípios, rodar `--fix`, consertar o que está fora do pedido, entre outros. As linhas repetidas saíram das referências. O site diz que essa lista costuma ser o conteúdo de maior valor de uma skill.
- **Scripts feitos para agentes:**
  - `--help` em todos;
  - códigos de saída documentados (0, 1, 2);
  - `--limite N` nas listagens (padrão 50, com o resumo sempre impresso), porque os agentes cortam saídas grandes;
  - aviso nunca esconde erro.
  
  Na revisão também apareceram as indicações de próximo passo do detector, que apontavam para seções que tinham mudado de arquivo.
- **Avaliação repetível, sem projetos reais.** Em [evals/dev-ai-first](../evals/dev-ai-first/README.md) há:
  - 3 casos num projeto sintético, rodados com e sem a skill;
  - asserções conferidas por script;
  - um `benchmark.json` com acerto, tokens e tempo;
  - um teste de ativação da descrição com 20 pedidos.

Primeira rodada (uma execução por braço):

| Caso | Acerto (com / sem) | Tokens (com / sem) |
|---|---|---|
| preparar um projeto com código | 9/9 · 9/9 | 562 mil · 213 mil |
| preparar um projeto já governado | 6/6 · **5/6** (o agente puro alterou o `AGENTS.md` do time) | 518 mil · 165 mil |
| corrigir um bug | 5/5 · 5/5 | 335 mil · 243 mil |

Os tokens incluem a leitura de cache.

| Teste de ativação | Resultado |
|---|---|
| Treino | 11 de 12 |
| Validação | 8 de 8 |
| Pedidos parecidos que não devem ativar a skill | nenhum ativou |
| Pedido que falhou | um pedido curto de correção de bug, que ativou 1 vez em 3 |

**Leitura:**
- **Projeto pequeno e limpo:** a skill custa 2 a 3 vezes mais tokens e quase não muda o acerto. É o esperado: nas rodadas com projetos reais, a diferença apareceu onde havia risco, como falta de teste ou configuração quebrada.
- **Casos fáceis demais:** a maioria das asserções passa nos dois braços, e o site manda retirar asserção que não discrimina. A próxima iteração precisa de casos mais difíceis:
  - uma decisão de negócio que exige pergunta;
  - duas formas convivendo no código;
  - configuração quebrada fora do pedido.

### 7. Ideias do ub-mode (14/11)

O [ub-mode](https://github.com/unclebob/ub-mode), de Robert C. Martin, é uma skill de 4 KB com três fases: *Make it Work*, *Make it Right* e *Practice*. Muito dela a skill já fazia: o teste que falha pelo motivo certo, a causa raiz, a fronteira para integrações e os commits com evidência. Entrou o que faltava, em poucas linhas:

- **Teste oco** (`entregar.md`, `revisar.md`, `PRINCIPIOS.md`): o teste que continuaria passando com a função devolvendo vazio, zero ou nada não prova nada.
- **Teste honesto ou nenhum:** quando um teste honesto é impraticável, o agente diz o que não foi provado em vez de escrever um teste ruim.
- **Disjuntor** (`entregar.md`): depois de duas correções seguidas que falham na mesma verificação, o agente escreve numa frase a premissa que as duas compartilham, confere essa premissa e replaneja.
- **Princípios curtos** (`PRINCIPIOS.md`):
  - código claro e local não se refatora por gosto;
  - estado ilegal se recusa na criação;
  - operação que pode repetir é idempotente.
- **Gate por métrica como sugestão** (`IA_FIRST.md`, item 9): cobertura do diff, complexidade e mutação dos arquivos alterados, com o comando da stack. A skill propõe e não instala. O ub-mode manda usar as ferramentas sem dizer como; isso ficou de fora, assim como o push direto na main.

**Evals:**
- **Casos novos:** dois casos no projeto sintético.
  - **Validade do cupom:** o harness verifica se cada teste novo falha em pelo menos um mutante (o código original, `total` devolvendo 0, `total` devolvendo o subtotal). É o critério do teste oco automatizado.
  - **Recusa de quantidade inválida:** o erro precisa ser de domínio, e o relatório e o repositório ficam intactos.
- **Rodada:** 5 casos, 2 execuções por braço.

| | Acerto com a skill | Acerto sem a skill | Tokens com a skill |
|---|---|---|---|
| 3.1.0 (linha de base) | 100% | 95,6% | 373 mil |
| **3.2.0** | **100%** | (o mesmo braço) | **352 mil (−5,5%)** |

**Leitura:**
- **Critério de aceite:** a 3.2.0 entra porque atende o critério: acerto igual e custo dentro do ruído.
- **Onde o agente puro falhou:** alterou o `AGENTS.md` do time nas 2 execuções do projeto governado, e numa execução do projeto com código passou do tamanho.
- **Casos ainda fáceis:** os casos de entrega continuam não separando os braços. Um modelo atual já escreve teste bom num projeto pequeno e limpo. Para medir o disjuntor e o teste oco, os casos precisam de um ambiente que engane: uma premissa falsa no código ou um teste existente que mente.

### 8. Ideias do Matt Pocock (14/11)

O [aihero.dev](https://www.aihero.dev) e o [mattpocock/skills](https://github.com/mattpocock/skills) defendem quase o mesmo que as rodadas mediram: o código influencia mais que o prompt, o AGENTS.md é mínimo, os checks são determinísticos e os passos são verticais e provados. Entrou o que faltava:

- **Revisão com veredito por eixo:** um para Demanda, outro para Padrões, para um eixo que passa não esconder o que falha. Em demanda grande, um revisor por eixo. O revisor não chama a skill nem cria subagentes; o repositório do Matt registrou uma recursão com mais de 50 agentes.
- **PR com porta de mão única ou dupla e raio de impacto,** evidência antes e depois, e, em bug, a hipótese que se confirmou.
- **Valor esperado de fonte independente,** para pegar o teste que repete a fórmula do código.
- **Bug:**
  - começa por um comando que já mostra o sintoma;
  - se não há onde testar com honestidade, isso vira achado.
- **Demanda média:** o plano diz onde cada critério será testado.
- **Armadilhas reescritas no positivo,** com a ação certa na frente. O Matt alerta que a proibição puxa o comportamento proibido para o contexto.
- **Modo `retro`, chamado pelo dev:**
  - lê a sessão e propõe mudanças no ambiente;
  - cada item tem um destino: o que é mecânico vira check, julgamento repetido vira regra, busca demorada vira ponteiro, linha inútil sai do AGENTS.md.

**Experimento: onde ficam as regras inegociáveis.** O Matt põe regras de julgamento num arquivo lido pelo revisor, fora do AGENTS.md. Montei um caso com uma regra do time que o código não mostra (auditar todo desconto novo), em duas variantes: a regra no `AGENTS.md` ou só no documento de padrões da revisão. Nas 8 execuções (2 variantes × com e sem skill × 2), a regra foi seguida em todas. Num projeto pequeno o agente lê tudo, então o lugar não decidiu. A variante do revisor também não custou menos, e as regras ficam no `AGENTS.md`. O teste que decidiria é num projeto grande, onde o agente não lê tudo.

**Reteste:** 6 casos, 2 execuções.

| Comparação | Acerto | Tokens | Custo (US$) |
|---|---|---|---|
| 3.2.0 × 3.3.0, janelas de tempo diferentes | 100% · 100% | +15,4% | +6,4% |
| **3.2.0 × 3.3.0, pareado na mesma janela** | **100% · 100%** | **−8,6%** | **−1,4%** |

A diferença entre as duas linhas é a lição de método: **a mesma versão variou cerca de 20% em tokens entre janelas de tempo.** Quase tudo era leitura de cache, que custa pouco. Comparação de custo agora é sempre pareada ([avaliacao.md](avaliacao.md)).

### 9. Ideias de um guia de economia de limite (28/11)

Um [guia de 15 dicas](https://x.com/0xShoopy/status/2120510217741861073) para gastar menos do limite com agentes de código. Plano antes, critério de pronto, prova rodando, AGENTS.md curto e uma demanda por conversa já estavam na skill. Entrou o que faltava:

- **Rótulo em cada afirmação do relato:** medido, inferido ou suposto (ideia da Lauren Tan). "Deve funcionar" deixa de passar como pronto.
- **Sessão nova depois do plano aprovado,** quando a conversa ficou longa: o `retomar` continua pelo arquivo da tarefa.
- **Item 10 no plano IA first:** formatador e lint rodando sozinhos depois de cada edição, e os comandos de verificação liberados sem pedir permissão.
- **Retro:** instrução repetida em sessões diferentes vira comando ou skill do projeto.

Ficou de fora o que é da ferramenta e não do processo: escolha de modelo e de esforço por tarefa, modo rápido e cache.

**Reteste:** 8 casos, 1 execução, só com a skill, pareado na mesma janela.

| Comparação | Acerto | Tokens | Custo (US$) |
|---|---|---|---|
| 3.4.0 × 3.5.0 | 100% · 100% | −1,6% | −1,0% (2,16 → 2,14) |

Os relatos da 3.4.0 já usavam "medido" e "inferido" às vezes; na 3.5.0 o rótulo vem em cada critério, sem relato mais longo.

**Experimento: leitura delegada a subagente.** Testei uma regra no entregar: em código desconhecido com mais de ~10 arquivos para ler, delegar a leitura a um subagente só de leitura. Num backend real de cerca de 2 mil arquivos, com uma demanda que atravessa vários módulos e pede plano para aprovação, foram 2 execuções por versão com a ferramenta de subagente liberada. Nenhuma das 4 delegou, nem a que leu 31 arquivos. O custo (US$ 0,56 a 0,69) e o contexto principal (109 a 118 mil tokens) ficaram iguais. A regra depende de uma contagem que o agente só sabe depois de ler, e saiu: linha que não muda o comportamento só ocupa contexto.

## Próximos passos

- Kit `aplicacao-de-ia` (prompts versionados, evals, guardrails) como modo opcional, para produtos com LLM.
- Kits prontos de TypeScript e PHP como referência quando a stack bate.
- `sincronizar`: apontar a documentação que o diff deixou desatualizada, no CI.
- Repetir a avaliação A/B com mais projetos e demandas maiores, e com juiz de outro fabricante de modelo.
- Repetir o experimento "regra no AGENTS.md × no revisor" num projeto grande, onde o agente não lê tudo.
- Evals sintéticos que discriminem a skill: premissa falsa plantada no código (para o disjuntor), teste existente que mente, decisão que exige pergunta, configuração quebrada fora do pedido.
