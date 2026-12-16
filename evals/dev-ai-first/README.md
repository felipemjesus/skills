# Casos da dev-ai-first

Seguem o [padrão de avaliação](../../docs/avaliacao.md), com **projetos sintéticos**: nenhum projeto real entra aqui. Ficam fora da pasta da skill, para a skill instalada não carregar estes arquivos.

| Arquivo | O que é |
|---|---|
| `evals.json` | 9 casos (preparar com código, preparar projeto governado, corrigir um bug, validade do cupom, recusa de quantidade, três regras numa demanda média com o plano já aprovado, cupom progressivo com uma regra do time que o código não mostra, em duas variantes: regra no `AGENTS.md` ou só no documento de padrões da revisão, e o mesmo cupom pedido como plano para aprovação, que precisa parar antes de mexer no código), cada um com asserções conferidas por script; a do teste oco roda os testes novos contra mutantes |
| `assercoes.py` | as asserções e os 15 [bugs plantados](../../docs/avaliacao.md#bugs-plantados) nas três regras (progressivo 7, validade 4, quantidade 3, e 1 da combinação de progressivo com validade); o campo `bugs` de cada caso diz quais regras contam |
| `ativacao.json` | 20 pedidos: 10 que devem ativar a skill e 10 parecidos que não devem, separados em treino e validação |
| `projetos/pedidos/` | projeto sintético em Python, só biblioteca padrão; tem um bug conhecido e um trecho duplicado fora do escopo |
| `projetos/governado/`, `regra-a/`, `regra-b/` | camadas sobre `pedidos/` com o `AGENTS.md` do time (e, em `regra-b/`, o `docs/PADROES.md`) |

Como rodar e as regras: [docs/avaliacao.md](../../docs/avaliacao.md#camada-3-comportamento).
