#!/usr/bin/env bash
# Confere se os links relativos dos documentos Markdown apontam para arquivos
# e âncoras que existem. Documento com link quebrado ensina caminho errado ao agente.
#
# Uso: verificar-links.sh [pasta] [--alterados [ref] | --arquivo F] [--limite N]
#   sem opção:    todos os .md da pasta
#   --alterados:  só os .md alterados ou novos em relação a ref (padrão HEAD), num repositório git;
#                 use para conferir o que você gerou sem herdar links quebrados antigos do projeto
#   --arquivo F:  só este .md, com o caminho a partir da pasta, mesmo ignorado pelo git (plano e arquivo da tarefa)
#   --limite N: imprime no máximo N links quebrados (padrão 50; 0 = todas); o resumo sai sempre
# Códigos de saída: 0 ok; 1 há link quebrado (útil no CI); 2 uso errado (opção, pasta).
# Link de linha (arquivo#L10-L20) confere o intervalo. Em .dev-ai-first/, o caminho também vale a partir da raiz
# e as linhas [NEW] e [DELETE] do plano ficam de fora.
# Ignora: links externos (http, mailto), links com marcador {{...}}, blocos de código e pastas de dependências.

set -uo pipefail
for _a in "$@"; do case "$_a" in -h|--help) awk 'NR > 1 && /^#/ { sub(/^# ?/, ""); print; next } NR > 1 { exit }' "$0"; exit 0 ;; esac; done

raiz='' alterados='' arquivo='' ref=HEAD limite=50
while [ $# -gt 0 ]; do
  case "$1" in
    --alterados) alterados=1
                 if [ $# -gt 1 ] && [ "${2#-}" = "$2" ] && [ ! -d "$2" ]; then ref="$2"; shift; fi
                 shift ;;
    --arquivo) arquivo="${2:-}"; [ -n "$arquivo" ] || { echo "erro: --arquivo exige um caminho" >&2; exit 2; }; shift 2 ;;
    --limite) limite="${2:-}"; shift 2 || { echo "erro: --limite exige um número" >&2; exit 2; } ;;
    -*) echo "erro: opção desconhecida: $1" >&2; exit 2 ;;
    *) [ -z "$raiz" ] || { echo "erro: mais de uma pasta informada" >&2; exit 2; }; raiz="$1"; shift ;;
  esac
done
case "$limite" in ''|*[!0-9]*) echo "erro: --limite exige um número" >&2; exit 2 ;; esac
raiz="${raiz:-.}"
cd "$raiz" || exit 2

if [ -n "$arquivo" ]; then
  [ -f "$arquivo" ] || { echo "erro: arquivo não existe no projeto: $arquivo" >&2; exit 2; }
  lista="${arquivo#./}"
elif [ -n "$alterados" ]; then
  git rev-parse --is-inside-work-tree >/dev/null 2>&1 || { echo "erro: --alterados exige repositório git" >&2; exit 2; }
  lista=$( { git diff --name-only --relative "$ref" -- '*.md' 2>/dev/null
             git ls-files --others --exclude-standard -- '*.md'; } | sort -u)
else
  lista=$(find . \( -name node_modules -o -name vendor -o -name .git \) -prune -o -type f -name '*.md' -print | sed 's|^\./||')
fi

printf '%s\n' "$lista" | sed '/^$/d' | LIMITE="$limite" perl -CO -Mutf8 -e '
  use strict; use warnings;
  use Encode qw(decode);
  use File::Basename qw(dirname);
  use File::Spec;
  my %ancoras;  # cache: arquivo -> { slug => 1 }
  my ($lim, $impressos, $omitidos) = ($ENV{LIMITE} // 50, 0, 0);
  sub relata { if (!$lim || $impressos < $lim) { print @_; $impressos++ } else { $omitidos++ } }

  sub slug {
    my $t = lc shift;
    $t =~ s/`//g;
    $t =~ s/\[([^\]]*)\]\([^)]*\)/$1/g;
    $t =~ s/[^\p{L}\p{N} _-]//g;
    $t =~ s/ /-/g;
    return $t;
  }
  sub ancoras_de {
    my $arq = shift;
    return $ancoras{$arq} if $ancoras{$arq};
    my %s; my $codigo = 0;
    if (open my $fh, "<", $arq) {
      while (my $l = <$fh>) {
        $l = decode("UTF-8", $l);  # arquivo fora de UTF-8: caractere inválido vira U+FFFD, sem abortar
        if ($l =~ /^```/) { $codigo = !$codigo; next }
        next if $codigo;
        if ($l =~ /^#+\s+(.*?)\s*$/) { $s{ slug($1) } = 1 }
      }
    }
    return $ancoras{$arq} = \%s;
  }

  sub n_linhas { my $n = 0; if (open my $fh, "<", shift) { $n++ while <$fh> } return $n }

  my ($total, $quebrados) = (0, 0);
  while (my $arq = <STDIN>) {
    chomp $arq;
    next unless -f $arq;
    open my $fh, "<", $arq or next;
    my $dir = dirname($arq);
    my $nome = decode("UTF-8", $arq);
    my $codigo = 0;
    my $estado = $arq =~ m{^\.dev-ai-first/};  # plano e arquivo da tarefa
    while (my $l = <$fh>) {
      $l = decode("UTF-8", $l);
      if ($l =~ /^```/) { $codigo = !$codigo; next }
      next if $codigo || ($estado && $l =~ /\[(NEW|DELETE)\]/);
      while ($l =~ /\]\(([^)\s]+)\)/g) {
        my $link = $1;
        next if $link =~ /^(https?:|mailto:)/ || $link =~ /\{\{/;
        $total++;
        my ($caminho, $ancora) = split /#/, $link, 2;
        my $alvo = $caminho eq "" ? $arq : File::Spec->catfile($dir, Encode::encode("UTF-8", $caminho));
        $alvo = Encode::encode("UTF-8", $caminho) if $estado && $caminho ne "" && !-e $alvo;
        if (!-e $alvo) { relata "$nome: arquivo não existe: $link\n"; $quebrados++; next }
        if (($ancora // "") =~ /^L(\d+)(?:-L?(\d+))?$/ && -f $alvo) {
          my ($ini, $fim, $n) = ($1, $2 // $1, n_linhas($alvo));
          if ($ini < 1 || $fim < $ini || $fim > $n) { relata "$nome: linha fora do arquivo ($n linhas): $link\n"; $quebrados++ }
          next;
        }
        if (defined $ancora && $ancora ne "" && -f $alvo && !ancoras_de($alvo)->{$ancora}) {
          relata "$nome: âncora não existe: $link\n"; $quebrados++;
        }
      }
    }
  }
  print "... (+$omitidos linhas; --limite 0 para todas)\n" if $omitidos;
  print "links verificados: $total, quebrados: $quebrados\n";
  exit($quebrados ? 1 : 0);
'
