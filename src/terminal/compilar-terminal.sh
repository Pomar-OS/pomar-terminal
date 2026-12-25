#!/usr/bin/env bash
# Compila o Terminal do Pomar: fork do QTerminal 1.4.0 + qtermwidget 1.4.0 (LXQt, Qt5, GPL-2.0-ou-posterior) com os
# nossos patches (qterminal-pomar.patch, qtermwidget-pomar.patch) e instala em /usr/local/lib/macbook-terminal.
# O programa é /usr/local/bin/macbook-terminal (link). A biblioteca fica na pasta própria (rpath), longe de qualquer
# qtermwidget do apt. Fonte: os .orig.tar.xz do Ubuntu 24.04 (iguais aos lançamentos 1.4.0 do LXQt), conferidos pelo sha256.
# Idempotente: não recompila se a versão e os patches instalados forem os mesmos.
# Uso (root): compilar-terminal.sh [--forcar]
#        compilar-terminal.sh --so-compilar DIR   compila e deixa a instalação em DIR, sem instalar (teste)
set -euo pipefail

VERSAO=1.4.0
SHA_QT=8313326ac3ef728924271cd60a8f79e17e5e755a6bfa4e4419a4b7a53528659f     # qterminal_1.4.0.orig.tar.xz
SHA_QTW=e7253065f74fa056843c95f9543e690bcaf7a03647ef5e02379eec4eb162026b    # qtermwidget_1.4.0.orig.tar.xz
POOL=http://archive.ubuntu.com/ubuntu/pool/universe/q
AQUI=$(cd "$(dirname "$0")" && pwd)
P_QT=$AQUI/qterminal-pomar.patch
P_QTW=$AQUI/qtermwidget-pomar.patch
PREFIXO=/usr/local/lib/macbook-terminal
DADOS=/usr/local/share/macbook-terminal
CACHE=/var/cache/macbook-terminal
MARCA=$PREFIXO/.instalado
DEPS="cmake g++ make pkg-config qtbase5-dev qttools5-dev qttools5-dev-tools libqt5x11extras5-dev lxqt-build-tools
      libx11-dev libcanberra-dev libqt5svg5 curl xz-utils"

[ "$(id -u)" = 0 ] || { echo "rode como root" >&2; exit 1; }
for p in "$P_QT" "$P_QTW"; do [ -f "$p" ] || { echo "falta $p" >&2; exit 1; }; done

SO_COMPILAR=
[ "${1:-}" = --so-compilar ] && { SO_COMPILAR=${2:?falta DIR}; mkdir -p "$SO_COMPILAR"; SO_COMPILAR=$(cd "$SO_COMPILAR" && pwd); }
ASSINATURA="$VERSAO $(cat "$P_QTW" "$P_QT" | sha256sum | cut -d' ' -f1)"
if [ -z "$SO_COMPILAR" ] && [ "${1:-}" != --forcar ] && [ -x $PREFIXO/bin/macbook-terminal ] && [ "$(cat "$MARCA" 2>/dev/null)" = "$ASSINATURA" ]; then
  echo "Terminal (QTerminal $VERSAO + patches do Pomar) já instalado"; exit 0
fi

# Dependências de compilação (outros scripts podem estar usando o apt ao mesmo tempo)
faltam=$(for p in $DEPS; do dpkg -s "$p" >/dev/null 2>&1 || echo "$p"; done)
[ -z "$faltam" ] || DEBIAN_FRONTEND=noninteractive apt-get -o DPkg::Lock::Timeout=300 install -y --no-install-recommends $faltam

mkdir -p "$CACHE"
baixar(){ local arq=$1 sha=$2 dir=$3
  if ! echo "$sha  $CACHE/$arq" | sha256sum -c --status 2>/dev/null; then
    curl -fsSL --retry 3 -o "$CACHE/$arq.part" "$POOL/$dir/$arq"
    mv "$CACHE/$arq.part" "$CACHE/$arq"
  fi
  echo "$sha  $CACHE/$arq" | sha256sum -c --status || { echo "sha256 errado: $arq" >&2; rm -f "$CACHE/$arq"; exit 1; }
}
baixar qtermwidget_$VERSAO.orig.tar.xz $SHA_QTW qtermwidget
baixar qterminal_$VERSAO.orig.tar.xz $SHA_QT qterminal

T=$(mktemp -d /tmp/terminal-compilar.XXXXXX)
trap 'rm -rf "$T"' EXIT
tar -xf "$CACHE/qtermwidget_$VERSAO.orig.tar.xz" -C "$T"
tar -xf "$CACHE/qterminal_$VERSAO.orig.tar.xz" -C "$T"
patch -d "$T/qtermwidget-$VERSAO" -p1 -s < "$P_QTW"
patch -d "$T/qterminal-$VERSAO" -p1 -s < "$P_QT"

LOG=$T/compilar.log
R=$T/raiz
falhou(){ tail -40 "$LOG" >&2; echo "Terminal: falhou em $1 (o Konsole continua instalado)" >&2; exit 1; }
comum=(-DCMAKE_BUILD_TYPE=Release -DCMAKE_INSTALL_PREFIX=$PREFIXO -DCMAKE_INSTALL_LIBDIR=lib
       -DCMAKE_INSTALL_RPATH=$PREFIXO/lib -DCMAKE_BUILD_WITH_INSTALL_RPATH=ON)
mkdir -p "$T/b1" "$T/b2"
# Tarefas do make pela memória livre (~700 MB por g++ com Qt): no MacBook (16 GB) dá 4; numa VM pequena, menos
JOBS=$(awk -v n="$(nproc)" '/^MemAvailable:/ {j=int($2/716800); if (j>n) j=n; if (j>4) j=4; if (j<1) j=1; print j}' /proc/meminfo)
( cd "$T/b1" && cmake "$T/qtermwidget-$VERSAO" "${comum[@]}" ) >"$LOG" 2>&1 || falhou "cmake (qtermwidget)"
nice -n 10 make -C "$T/b1" -s -j"$JOBS" >>"$LOG" 2>&1 || falhou "make (qtermwidget)"
make -C "$T/b1" -s install DESTDIR="$R" >>"$LOG" 2>&1 || falhou "make install (qtermwidget)"
# o qterminal compila contra o qtermwidget recém-instalado na raiz temporária
( cd "$T/b2" && cmake "$T/qterminal-$VERSAO" "${comum[@]}" -DBUILD_TESTS=OFF -DCMAKE_PREFIX_PATH="$R$PREFIXO" \
    -DPOMAR_DADOS_DIR=$DADOS ) >>"$LOG" 2>&1 || falhou "cmake (qterminal)"
nice -n 10 make -C "$T/b2" -s -j"$JOBS" >>"$LOG" 2>&1 || falhou "make (qterminal)"
make -C "$T/b2" -s install DESTDIR="$R" >>"$LOG" 2>&1 || falhou "make install (qterminal)"
mv "$R$PREFIXO/bin/qterminal" "$R$PREFIXO/bin/macbook-terminal"
# o que não usamos: cabeçalhos, cmake, .desktop e ícones do QTerminal (o nosso .desktop é o macbook-terminal)
rm -rf "$R$PREFIXO/include" "$R$PREFIXO/lib/cmake" "$R$PREFIXO/lib/pkgconfig" "$R$PREFIXO/share/applications" \
       "$R$PREFIXO/share/icons" "$R$PREFIXO/share/metainfo"

if [ -n "$SO_COMPILAR" ]; then
  rm -rf "$SO_COMPILAR/raiz"; cp -a "$R" "$SO_COMPILAR/raiz"
  echo "compilado em $SO_COMPILAR/raiz"; exit 0
fi

# Troca de uma vez (um Terminal aberto continua com os arquivos antigos até fechar)
rm -rf "$PREFIXO.novo"; cp -a "$R$PREFIXO" "$PREFIXO.novo"
rm -rf "$PREFIXO.velho"; [ -d "$PREFIXO" ] && mv "$PREFIXO" "$PREFIXO.velho"
mv "$PREFIXO.novo" "$PREFIXO"; rm -rf "$PREFIXO.velho"
ln -sfn $PREFIXO/bin/macbook-terminal /usr/local/bin/macbook-terminal

# Confere: usa a nossa libqtermwidget e responde
ldd $PREFIXO/bin/macbook-terminal | grep -q "$PREFIXO/lib/libqtermwidget5.so" || { echo "o Terminal não acha $PREFIXO/lib/libqtermwidget5.so" >&2; exit 1; }
QT_QPA_PLATFORM=offscreen /usr/local/bin/macbook-terminal --version >/dev/null
echo "$ASSINATURA" > "$MARCA"     # só depois de conferido: se falhar, a próxima chamada compila de novo
echo "Terminal (QTerminal $VERSAO + patches do Pomar) instalado em $PREFIXO"
