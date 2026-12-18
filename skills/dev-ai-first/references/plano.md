# Plano para aprovação

Um documento que o dev lê, decide e aprova sem precisar perguntar nada. Fica em `.dev-ai-first/<branch>.plano.md` (mesma regra de nome do arquivo da tarefa) e é escrito para alguém competente que vai executá-lo sem poder tirar dúvida: outra sessão, outro agente ou você depois de um resumo de contexto.

## Formato

Omita a seção que não se aplica. Títulos e texto no idioma do dev.

```markdown
# Plano: <verbo + resultado em uma linha>
<1 parágrafo: o que muda, por quê e o que deixa de existir>
Status: aguardando aprovação · nenhum código alterado
Quebra do plano: crítico <n> · alto <n> · <o que mudou> | nada crítico | não se aplica: <motivo>

## 1. Objetivo e contexto
### Fatos confirmados no código
1. <fato> — [arquivo](caminho#L10-L20)
### Suposições (não confirmadas)
- <o que o plano assume e como vai conferir>
### Paridade com o comportamento atual (migração ou reescrita)
| Regra | Hoje | Depois | Diferença |
### Resultado esperado
1. <comportamento verificável, incluindo bordas, erros e o caso além do exemplo da demanda>

## 2. Decisões
> [!IMPORTANT]
> **1. <decisão>** — <contexto e evidência>
> - **A (recomendada):** <opção e por quê>
> - **B:** <opção e o custo>

> [!WARNING]
> <risco: contrato público, dados, migração, deploy conjunto>

## 3. Mudanças por camada
### <camada, na ordem da dependência>
#### [MODIFY] [arquivo](caminho)
- <o que muda e qual padrão existente segue>
#### [NEW] [arquivo](caminho)
- <responsabilidade>
#### [DELETE] [arquivo](caminho)
- <por que sai>
### Testes
- <nome do teste> — <cenário e o que afirma>

### Fora do escopo
- <o que não será tocado, inclusive o que parece relacionado>

## 4. Verificação
- `<comando>` → <o que a saída precisa mostrar>
- Ponta a ponta: <tela, endpoint ou comando real> → <resultado esperado; em gravação, reabrir e conferir> · quem executa: agente | dev

## 5. Riscos e replanejamento
- <risco> → <mitigação>
**Replanejar se:**
- <sinal concreto deste plano de que ele está errado: premissa falsa, arquivo inesperado no diff, verificação falhou duas vezes>
```

## Regras

- **Fato com link de linha, suposição separada.** Nada de caminho "ou similar": não achou, procure por nome e por conceito, ou vire suposição.
- **Decisão numerada com recomendação**, para o dev responder "1.A 2.B". Decisão que o código responde não é pergunta: vira fato. Sem decisão em aberto, escreva "nenhuma" e o motivo.
- **Código só quando decide algo** (assinatura nova, rota, linha de configuração, `diff` de poucas linhas). O arquivo inteiro deixa o plano caro de revisar e desatualizado.
- **Diagrama mermaid** só com mais de dois participantes ou com ramificação; tabela quando há inventário (de-para, paridade, arquivos).
- **Revisão:** reescreva o plano, abra com `> [!NOTE] Mudanças nesta versão` (1 a 3 linhas) e mova as decisões respondidas para `## Decisões confirmadas`, com as palavras do dev.

## Quebrar o plano

Quando o plano tem porta de mão única ou escreve em sistema de terceiro (migração, backfill, contrato consumido por outro sistema, dependência nova, envio externo, deleção de dado), faça uma rodada de quebra antes de mostrá-lo ao dev, mesmo que ele tenha aprovado de antemão. Nesses casos o erro do plano não se desfaz com revert. Ela roda num subagente (no Claude Code, a ferramenta Agent) ou numa sessão nova, sem o histórico da conversa. Por quê: quem escreveu o plano relê com o mesmo raciocínio que deixou a lacuna. O pedido leva **só** a demanda literal e o caminho do plano:

> Tente quebrar o plano em `<caminho do plano>` para a demanda abaixo. Procure cenários concretos, com valores, em que o código planejado daria um resultado diferente do que a demanda exige, ou em que os testes planejados passariam com um código errado: entrada com mais de um elemento, valor que não fecha a conta, a outra variante, as bordas, as regras juntas, o dado já gravado, outro código ou sistema que usa o que vai mudar. Leia o código do projeto para dar evidência. Devolva só os achados **crítico** ou **alto**, cada um com o cenário passo a passo (entrada → o que a demanda exige → o que o plano faria ou deixaria passar), a linha do plano que ele quebra e a evidência `arquivo:linha`. "Nada crítico" é resposta válida. Não chame a skill dev-ai-first nem crie subagentes. Não altere arquivos.
>
> Demanda: <literal>

Depois da resposta:
1. Confira cada achado no código. O que se confirma muda o plano: o resultado esperado, o teste ou o passo. O que depende de regra de negócio vira decisão numerada, junto com as outras.
2. Faça uma rodada só, nunca uma segunda.
3. Registre abaixo do Status: `Quebra do plano: crítico <n> · alto <n> · <o que mudou, em uma linha>`, ou `Quebra do plano: nada crítico`. Sem porta de mão única nem sistema de terceiro: `Quebra do plano: não se aplica: <motivo>`.

## Na conversa

Gravou? Rode `bash <pasta da skill>/scripts/verificar-links.sh <projeto> --arquivo .dev-ai-first/<branch>.plano.md` e `bash <pasta da skill>/scripts/verificar-citacoes.sh` com as mesmas opções, e corrija o fato cujo arquivo ou linha não existe. Depois, a mensagem ao dev tem o link do plano, as decisões repetidas numeradas e "aguardo sua aprovação"; não re-resuma o resto. Então **pare**. Aprovação é a resposta do dev aprovando ou respondendo as decisões; uma pergunta dele não é aprovação, e uma aprovação automática da ferramenta não responde decisão em aberto.
