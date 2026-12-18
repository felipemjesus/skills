#!/usr/bin/env bash
# Confere que a mudança não enfraqueceu os testes, comparando a pasta de trabalho (commits, stage,
# alterações e arquivos novos) com uma ref. Reprova quando:
#   - um arquivo de teste foi apagado, sem "Teste removido: <caminho> - <motivo>" na mensagem;
#   - uma linha nova de teste pula ou isola teste (.skip(, .only(, xit(, @pytest.mark.skip, @Disabled...);
#   - uma linha nova de código-fonte suprime lint ou tipos (@ts-ignore, eslint-disable, noqa...) sem issue ou link na mesma linha;
#   - o total de asserções nos arquivos de teste alterados caiu, sem "Teste reduzido: <motivo>" na mensagem.
# Teste afrouxado para passar é verificação corrigida no lugar do código.
#
# Uso: conferir-testes.sh [pasta] [--base ref] [--mensagem texto]
#   --base ref:       compara com esta ref (padrão HEAD); para a demanda inteira, a branch principal
#   --mensagem texto: a mensagem do commit (ou a justificativa dada ao dev), onde valem as exceções acima
# Códigos de saída: 0 ok; 1 teste enfraquecido; 2 uso errado (opção, pasta, ref, fora de repositório git).

set -uo pipefail
for _a in "$@"; do case "$_a" in -h|--help) awk 'NR > 1 && /^#/ { sub(/^# ?/, ""); print; next } NR > 1 { exit }' "$0"; exit 0 ;; esac; done

raiz='' ref=HEAD mensagem=''
while [ $# -gt 0 ]; do
  case "$1" in
    --base) ref="${2:-}"; [ -n "$ref" ] || { echo "erro: --base exige uma ref" >&2; exit 2; }; shift 2 ;;
    --mensagem) [ $# -gt 1 ] || { echo "erro: --mensagem exige um texto" >&2; exit 2; }; mensagem="$2"; shift 2 ;;
    -*) echo "erro: opção desconhecida: $1" >&2; exit 2 ;;
    *) [ -z "$raiz" ] || { echo "erro: mais de uma pasta informada" >&2; exit 2; }; raiz="$1"; shift ;;
  esac
done
raiz="${raiz:-.}"
[ -d "$raiz" ] || { echo "erro: '$raiz' não é uma pasta" >&2; exit 2; }
cd "$raiz" || { echo "erro: não foi possível entrar em '$raiz'" >&2; exit 2; }
git rev-parse --is-inside-work-tree >/dev/null 2>&1 || { echo "erro: '$raiz' não está num repositório git" >&2; exit 2; }
git rev-parse --verify -q "$ref^{commit}" >/dev/null || { echo "erro: ref '$ref' não existe (repositório sem commit?)" >&2; exit 2; }

{
  git -c core.quotepath=false diff -U0 --no-color --no-ext-diff -M --relative "$ref" --
  # Arquivos novos fora do git entram como diff de arquivo criado.
  git -c core.quotepath=false ls-files --others --exclude-standard | while IFS= read -r f; do
    [ -f "$f" ] || continue
    printf 'diff --git a/%s b/%s\n--- /dev/null\n+++ b/%s\n@@ -0,0 +1 @@\n' "$f" "$f" "$f"
    sed 's/^/+/' "$f"
  done
} | MENSAGEM="$mensagem" perl -e '
  use strict; use warnings;
  my $msg = $ENV{MENSAGEM} // "";
  my $teste = qr{(?:^|/)(?:tests?|__tests__|specs?)/|(?:^|/)test_[^/]*\.py$|_test\.(?:py|go|rb|exs?)$|\.(?:test|spec)\.[cm]?[jt]sx?$|(?:Tests?|Spec)\.(?:java|kt|cs|php|scala|swift)$|_spec\.rb$};
  my $pula = qr{\.(?:skip|only|todo)\s*\(|\b(?:xit|xdescribe|xtest|fit|fdescribe)\s*\(|\@pytest\.mark\.(?:skip|xfail)|\@unittest\.(?:skip|expectedFailure)|\bskipTest\s*\(|\bpytest\.skip\s*\(|\@Disabled\b|\@Ignore\b|\[Ignore\]|\#\[ignore\]|markTestSkipped|markTestIncomplete|\bt\.Skip(?:Now|f)?\s*\(|\bSkip\s*=\s*"};
  my $suprime = qr{\@ts-(?:ignore|expect-error|nocheck)|eslint-disable|\#\s*noqa|\#\s*type:\s*ignore|pylint:\s*disable|\@phpstan-ignore|\@psalm-suppress|\@SuppressWarnings|\#pragma\s+warning\s+disable|//\s*nolint|rubocop:disable|NOSONAR|istanbul\s+ignore|c8\s+ignore|pragma:\s*no\s+cover};
  my $codigo = qr{\.(?:[cm]?[jt]sx?|vue|svelte|py|php|java|kts?|scala|cs|go|rb|swift|rs|c|cc|cpp|h|hpp|m)$}i;  # onde as diretivas valem
  my $referencia = qr{https?://|\#\d+\b|\b[A-Z][A-Z0-9]+-\d+\b};
  my $assercao = qr{\bassert\w*|XCTAssert\w*|\bexpect\s*\(|\.should\b|\bt\.(?:Error|Errorf|Fatal|Fatalf|Fail|FailNow)\s*\(|\bself\.fail\s*\(|\bpytest\.raises\b}i;
  my ($velho, $novo, $num, $hunk, $ignora) = (undef, undef, 0, 0, 0);
  my ($antes, $depois, @prob, %testes) = (0, 0);
  while (my $l = <STDIN>) {
    chomp $l;
    if ($l =~ /^diff --git /) { ($velho, $novo, $hunk, $ignora) = (undef, undef, 0, 0); next }
    if (!$hunk) {
      if ($l =~ m{^--- (?:a/(.*)|/dev/null)$}) { $velho = $1; next }
      if ($l =~ m{^\+\+\+ (?:b/(.*)|/dev/null)$}) {
        $novo = $1;
        if (!defined $novo && defined $velho && $velho =~ $teste) {  # arquivo de teste apagado
          $testes{$velho} = 1;
          if (index($msg, "Teste removido: $velho") >= 0) { $ignora = 1 }
          else { push @prob, "$velho: arquivo de teste apagado, sem \"Teste removido: $velho - <motivo>\" na mensagem" }
        }
        next;
      }
    }
    if ($l =~ /^\@\@ -\d+(?:,\d+)? \+(\d+)/) { ($num, $hunk) = ($1, 1); next }
    next unless $hunk;
    my $arq = $novo // $velho;
    next unless defined $arq;
    my $e_teste = $arq =~ $teste;
    if ($l =~ /^\+(.*)/) {
      my $t = $1;
      if ($e_teste) {
        $testes{$arq} = 1;
        $depois += () = $t =~ /$assercao/g;
        push @prob, "$arq:$num: pula ou isola teste: $1" if $t =~ /($pula)/;
      }
      push @prob, "$arq:$num: suprime lint ou tipos sem issue ou link na mesma linha: $1"
        if $arq =~ $codigo && $t =~ /($suprime)/ && $t !~ $referencia;
      $num++;
    } elsif ($l =~ /^-(.*)/ && $e_teste && !$ignora) {
      $testes{$arq} = 1;
      $antes += () = $1 =~ /$assercao/g;
    }
  }
  push @prob, "asserções nos testes: " . ($antes - $depois) . " a menos que na base, sem \"Teste reduzido: <motivo>\" na mensagem"
    if $depois < $antes && index($msg, "Teste reduzido:") < 0;
  print "reprovado: $_\n" for @prob;
  printf "arquivos de teste alterados: %d · asserções em linhas removidas: %d, em linhas novas: %d · problemas: %d\n", scalar(keys %testes), $antes, $depois, scalar @prob;
  exit(@prob ? 1 : 0);
'
