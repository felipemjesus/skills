# Entregar uma demanda

Objetivo: a demanda do dev pronta com qualidade e com evidência. Cada passo termina em algo verificável, e o estado fica num arquivo para qualquer sessão continuar.

As regras do projeto estão no `AGENTS.md` dele e nos documentos que ele aponta. Este roteiro diz **quando** usar cada uma; não as repita nem as substitua. Se o projeto não foi preparado, siga o mesmo roteiro com o que existir (README, scripts do manifesto, testes vizinhos) e diga no relato o que faltou.

## Sumário
- [0. Começar](#0-começar)
- [1. Entender](#1-entender)
- [2. Planejar](#2-planejar)
- [3. Teste primeiro](#3-teste-primeiro)
- [4. Implementar](#4-implementar)
- [5. Verificar](#5-verificar)
- [6. Revisar](#6-revisar)
- [7. Fechar](#7-fechar)
- [Arquivo da tarefa](#arquivo-da-tarefa)
- [Retomar](#retomar)

## 0. Começar
1. Leia o `AGENTS.md` do projeto inteiro (é curto de propósito).
2. Se há alterações não commitadas que não são desta demanda, pergunte antes de seguir.
3. Crie a branch no formato do `CONTRIBUTING.md` do projeto (no kit: `<tipo>/<issue>-<descricao-curta>`) a partir da branch principal atualizada.
4. Dimensione a demanda ([passo 2](#2-planejar)) e guarde-a **literal**, como o dev escreveu. Média ou grande: no [arquivo da tarefa](#arquivo-da-tarefa), criado agora. Pequena: sem arquivo; onde este roteiro diz "arquivo da tarefa", vale o relato final. Cresceu, ou vai parar antes de terminar? Crie o arquivo com o que já tem.
5. Rode a verificação do projeto (`CMD_CHECK`, ou os testes) antes de mudar qualquer coisa: é a linha de base. Se não roda, anote o motivo; ele limita o que você vai poder provar.

## 1. Entender
- Releia o pedido frase a frase: cada frase vira um **critério de aceitação** no arquivo da tarefa. A frase que não cai em lugar nenhum é requisito que some.
- Leia o código do módulo afetado e os testes existentes (e o `CODEBASE_MAP.md`, se o projeto tiver).
- Ache o **exemplo de referência** do tipo de operação (no `CODEBASE_MAP.md`, se houver; senão, o vizinho mais parecido no código) e um segundo vizinho do mesmo tipo. O código novo segue esse padrão, e os princípios do projeto valem dentro dele. Se o padrão contraria um princípio no trecho que você vai mexer, não corrija por conta própria: siga o padrão e registre a divergência como pergunta no plano.

## 2. Planejar
1. **Dimensione** a demanda. O processo cresce com ela:

   | Tamanho | Sinal | Plano | Revisão independente |
   |---|---|---|---|
   | pequena | até ~3 arquivos, um comportamento, padrão vizinho claro | critérios + checklist só dos itens que se aplicam, em poucas linhas | só se houver risco (passo 6) |
   | média | vários comportamentos (mesmo em poucos arquivos) ou camadas, migração de funcionalidade, história de usuário, refatoração ampla | [plano para aprovação](plano.md); no arquivo da tarefa, o checklist e o plano "passo → como verificar", cada passo uma fatia completa; onde cada critério será testado (o ponto mais alto que pegue o comportamento, de preferência um só) e o que esse teste deixa passar | sim |
   | grande | decisão de arquitetura, várias semanas, contrato novo | design doc em `docs/design-docs/` com 2 ou 3 alternativas e uma recomendação | sim |

   O dev pediu plano ("plano", "para eu aprovar", "não faça nada", `/plan`)? É média no mínimo, seja qual for o tamanho. Bug com o sintoma claro e sem decisão segue como pequena. Em migração ou reescrita, levante antes as regras do comportamento atual (permissões, estados, mensagens exatas, efeitos colaterais) e, se houver documentação funcional, confira nela: a tabela de paridade do plano sai daí.
2. **Responda o checklist de design** do projeto (`docs/CHECKLIST_DESIGN.md`, se existir; senão, confira o plano contra `docs/PRINCIPIOS.md`), no arquivo da tarefa:
   - **fato** (quem chama, onde está o teste, qual transição existe): você responde, com `arquivo:linha`;
   - **decisão** (regra de negócio com mais de uma resposta defensável, contrato, dependência nova, item de "Perguntar antes"): vira pergunta.
3. **Quebre o plano** quando ele tem porta de mão única ou escreve em sistema de terceiro (migração, backfill, contrato consumido por outro sistema, dependência nova, envio externo, deleção de dado): uma rodada num subagente sem o histórico da conversa, antes de mostrar o plano, mesmo que ele já esteja aprovado de antemão. Siga [plano.md §Quebrar o plano](plano.md#quebrar-o-plano).
4. **Pergunte em rodadas** (como no `CODING_GUIDELINES.md` §8 do projeto): numeradas, só as que não dependem de outra ainda aberta, cada uma com um cenário de borda concreto e redigida para que "sim" aceite a recomendação. Mostre o plano junto; na demanda média, as perguntas são a seção Decisões do [plano](plano.md).
5. **Pare e espere** quando houver pergunta ou plano para aprovar. Siga com o que não depende dele (ler, preparar o teste) e termine a resposta com "aguardando decisão", listando o que ficou parado. Urgência não transforma decisão em suposição, e pergunta do dev não é aprovação.
6. Cada resposta do dev vai para o arquivo da tarefa no turno em que chega, com as palavras dele (e, se houver plano, para `## Decisões confirmadas` nele).

Plano aprovado depois de uma conversa longa: proponha seguir numa sessão nova com [`retomar`](#retomar); o arquivo da tarefa leva o estado.

Demanda pequena e sem decisão: mostre o checklist e o plano em poucas linhas e siga sem esperar.

## 3. Teste primeiro
- Todo comportamento novo começa por um teste que **falha pelo motivo certo**: unitário no domínio e integração no caso de uso, conforme o `TESTING.md` do projeto.
- **Bug:** antes de qualquer hipótese, um comando que já rodou e mostra o sintoma (rápido, determinístico, que você roda sozinho); o teste reproduz o sintoma exato relatado; hipóteses ordenadas antes de instrumentar; a que se confirmar vai para o arquivo da tarefa e para o PR; depois procure a mesma causa nos outros pontos que usam o conceito (`TESTING.md` §9 do projeto). Não reproduziu? Isso é o achado: relate e pergunte o dado que falta. Não há ponto do código onde um teste honesto pegue o bug? Também é achado: registre no `docs/IA_FIRST.md`.
- **Teste oco não prova:** se o teste continuaria passando com a função devolvendo vazio, zero ou nada, reescreva-o para afirmar o resultado que o usuário veria. O valor esperado vem de fora do código testado (a demanda, um exemplo calculado à mão, um literal conhecido), nunca da mesma fórmula da implementação.
- **Um caso além do exemplo:** o exemplo da demanda prova só o exemplo. Para cada critério, teste também o caso que ela não deu com número e que um erro comum trocaria: a coleção com mais de um elemento (valor agregado, como soma, subtotal ou contagem, montado no teste com duas partes ou mais; validação conferida num elemento que não é o primeiro), o valor que não fecha a conta (arredondamento, divisão), a outra variante do mesmo conceito (o outro tipo, o outro estado), a borda dos dois lados e as regras da demanda juntas no mesmo cenário. Na demanda média, esses casos entram no plano, ao lado de onde cada critério será testado.
- **Teste honesto impraticável** (efeito externo sem fronteira, ambiente ausente): não escreva um teste ruim; registre o que não foi provado e por quê.
- Guarde a saída do teste falhando (RED) no arquivo da tarefa. Se a infraestrutura de teste ainda não existe, o RED é o primeiro teste que roda: diga isso.

## 4. Implementar
- O mínimo para o teste passar, imitando o exemplo de referência; depois refatore com os testes verdes.
- Um passo do plano por vez. Ao concluir um passo, marque-o no arquivo da tarefa com o comando que o verificou. Sugira um commit por passo verificado, com o `conferir-testes.sh` do [passo 5](#5-verificar) passando (Conventional Commits, escopo = módulo, só a linha de assunto, sem corpo, salvo outra convenção no `CONTRIBUTING.md` do projeto).
- Ação de "Perguntar antes" que surgir no meio: pare, pergunte, siga com o resto.
- **Disjuntor:** duas correções seguidas falharam na mesma verificação, ou apareceu um sinal do "Replanejar se:" do plano? Não tente a terceira nem improvise além do plano. Escreva numa frase a premissa que as tentativas compartilham (ex.: "o valor chega já validado"), confira-a no código ou com um teste e replaneje a partir do que achar: no arquivo da tarefa, o que foi feito, o que foi verificado, o que falhou (com o erro), as opções com uma recomendada e só os passos restantes. Premissa que é regra de negócio, ou mudança no plano aprovado, vira pergunta ao dev.
- **Mudou de contrato** (nome, enum, código, rota, formato)? Procure os valores antigos no repositório inteiro antes de dar o passo por feito, e corrija os chamadores irmãos que usam o mesmo conceito.

## 5. Verificar
Do mais rápido ao completo: o teste do arquivo → o teste de integração da fatia → o comando de verificação completa do projeto (`CMD_CHECK` no `AGENTS.md`) → **rodar o sistema como o usuário usa**, pela linha da funcionalidade em `docs/VERIFICACAO.md` (sem a linha, crie-a), quando a mudança é visível ao usuário.
- Falhou? Corrija o código, nunca a verificação: não pule teste, não afrouxe asserção, lint, tipos ou baseline. Não mude código de produção para o teste passar.
- **Testes não enfraquecidos:** rode `bash <pasta da skill>/scripts/conferir-testes.sh <projeto> --base <branch principal>`. Ele reprova teste apagado, teste pulado ou isolado, supressão de lint ou de tipos sem issue e asserção a menos. Se reprovar, desfaça o enfraquecimento. Remoção legítima é decisão do dev: aprovada, ela vai para a mensagem do commit como `Teste removido: <caminho> - <motivo>` ou `Teste reduzido: <motivo>`, e o script roda de novo com `--mensagem "<mensagem>"`.
- **Teste verde não é pronto** quando a mudança é visível ao usuário ou depende do que o teste não exercita (configuração, cache, rota, serialização, banco real): rode o fluxo como o usuário usa (navegador, endpoint, comando real) e, se grava algo, reabra e confira que ficou gravado.
- Registre o que foi **observado** (saída, resposta da API), não só "passou", e o que não pôde ser rodado e por quê. Verificação prevista no plano que não rodou aparece como **pendente**, nunca como feita.

## 6. Revisar
**Revisão independente** ([revisar.md](revisar.md)): um subagente sem o histórico da conversa confere o diff contra os critérios e as regras do projeto. Uma rodada de correção; o que continuar divergindo vai ao dev como decisão. Faça quando:
- a demanda é média ou grande;
- ou o diff toca algo de "Perguntar antes" (dependência, dados ou migração, contrato público, configuração de verificação, segredos), autorização ou segurança;
- ou a verificação não pôde rodar.

Fora disso (pequena, sem risco e verificada), faça a **autorrevisão:** releia o diff contra cada critério e contra o exemplo de referência, e registre o resultado no arquivo da tarefa.

## 7. Fechar
1. **Documentação:** atualize só os documentos que o projeto tem e que a mudança invalidou. Percorra a lista "Mantendo a documentação" do `AGENTS.md`, se houver (termo novo no `docs/DOMAIN.md`, evento no `docs/EVENTS.md`, comando no `AGENTS.md`...). Atualize a linha da funcionalidade em `docs/VERIFICACAO.md`. Se a revisão apontou algo que uma ferramenta pegaria (lint, tipos, teste de arquitetura), proponha a regra automática no `docs/IA_FIRST.md` (ou na tabela "regra → garantida por" do `ARCHITECTURE.md` §9, se existir). Se a mudança trouxe algo que o projeto não tinha (primeiro evento, primeira tela, primeira API), acrescente o documento do módulo com `bash <pasta da skill>/scripts/copiar-kit.sh <projeto> <as mesmas flags de .dev-ai-first/kit.lst> --modulos <novo> --arquivos <arquivo do módulo>`. Rode `bash <pasta da skill>/scripts/verificar-links.sh <projeto> --alterados <branch principal>` e `bash <pasta da skill>/scripts/verificar-citacoes.sh <projeto> --alterados <branch principal>`.
2. **Definição de pronto:** confira cada item da seção do `AGENTS.md` do projeto, com evidência.
3. **Descrição do PR:** siga [pr.md](pr.md).
4. **Entrega** no arquivo da tarefa, se houver (seção `## Entrega`, reescrita a cada rodada de ajuste, como estado atual): alterações por camada, cada arquivo com link e uma linha do que mudou; verificação com o comando e a saída observada; o que não foi verificado; e, se o feito divergiu do plano aprovado, a divergência. A descrição do PR parte dela.
5. **Relato final ao dev**, nesta ordem: resultado em uma frase → critérios (atendido, parcial, ausente, cada um com o rótulo) → como foi verificado → o que não foi verificado → ações de "Perguntar antes" executadas, cada uma com a autorização citada → próximos passos ou "aguardando decisão". Curto: se há Entrega, aponte para ela em vez de repeti-la.

## Arquivo da tarefa

Guarda o estado da demanda média ou grande para que outra sessão continue lendo só arquivos.

- **Onde:** `.dev-ai-first/<branch>.md` na raiz do projeto, com `/` da branch trocada por `-` (sem git: o nome da demanda). Não grave dentro de `.git/`: os agentes costumam bloquear escrita ali. Crie-o com a ferramenta de escrita, num passo só dele. A pasta não é versionada: se `.dev-ai-first/` não está ignorada, proponha ao dev a linha no `.gitignore`, em outro passo; negado, o arquivo fica e o relato diz que falta ignorá-lo. Demanda grande usa o design doc versionado em `docs/design-docs/`, e o arquivo da tarefa só aponta para ele.
- **Formato:**

```markdown
# <demanda em uma linha>
Branch: <branch> · Tamanho: pequena | média | grande · Status: planejando | aguardando decisão | implementando | revisando | pronta

## Demanda (literal)
## Critérios de aceitação
| # | Critério (frase da demanda) | Teste que prova | Status |
|---|---|---|---|
| 1 | <frase> | <nome exato do teste, ou o comando ou fluxo que prova; `-` se não há> | atendido, parcial ou ausente · medido, inferido ou suposto |
## Checklist de design
## Decisões (pergunta → resposta do dev, com as palavras dele, e data)
## Plano
Plano para aprovação: <link para .dev-ai-first/<branch>.plano.md, se houver> · aprovado em <data, com as palavras do dev>
- [ ] passo → como verificar
## Evidências (RED, verificação, revisão)
## Não verificado
## Entrega
```

## Retomar
`/dev-ai-first retomar` (ou sessão nova, ou contexto resumido):
1. Ache o arquivo da tarefa da branch atual (`git branch --show-current`); se houver mais de um candidato, pergunte. Não há (demanda pequena)? Parta do `git diff` e peça ao dev a demanda.
2. Releia do disco o arquivo da tarefa, o plano ou o design doc se houver, e os arquivos que vai editar.
3. Confira o estado real com `git log` e `git diff` contra a branch principal: commit é fato; o arquivo da tarefa é intenção. Divergiu? Vale o código; atualize o arquivo e diga o que divergiu.
4. Rode o teste do último passo marcado para confirmar que ele ainda passa.
5. Diga ao dev em duas linhas onde a demanda está e qual o próximo passo; siga.
