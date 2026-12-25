#!/usr/bin/env bash
# Terminal do Pomar OS: fork do QTerminal (LXQt) com a cara e os atalhos do Terminal do Mac. Idempotente.
#   compilar-terminal.sh         → /usr/local/lib/macbook-terminal + /usr/local/bin/macbook-terminal
#   perfis/ color-schemes/       → /usr/local/share/macbook-terminal (Básico segue o claro/escuro, Pro, Homebrew…)
#   ajustes.py                   → /usr/local/bin/macbook-terminal-ajustes (Terminal ▸ Ajustes…, ⌘,)
#   macbook-terminal-sino        → /usr/local/bin (o "beep" toca o som de alerta do sistema)
#   macbook-terminal-atalhos     → /usr/local/bin (início da sessão: keyd-application-mapper, ⌘T ⌘W ⌘K…)
#   macbook-terminal.desktop     → /usr/local/share/applications; servico-pasta.desktop → kio/servicemenus
#   terminal padrão: x-terminal-emulator, kdeglobals [General] TerminalApplication/TerminalService
#   Dock: o item do Konsole vira o do Terminal na MESMA posição (plank fechado durante a troca)
#   Konsole: fica instalado de reserva, fora do Launchpad e da Dock (NoDisplay)
# Uso (root): instalar.sh [usuário]          instalar.sh --remover [usuário]
#             instalar.sh --sem-compilar [usuário]   (testes: não compila; usa o que já está em /usr/local)
set -euo pipefail
AQUI=$(cd "$(dirname "$0")" && pwd)
remover=0; compilar=1
while [ $# -gt 0 ]; do case $1 in --remover) remover=1; shift;; --sem-compilar) compilar=0; shift;; *) break;; esac; done
[ "$(id -u)" = 0 ] || { echo "ERRO: execute como root" >&2; exit 1; }
U=${1:-${DESKTOP_USER:-}}
[ -n "$U" ] && UHOME=$(getent passwd "$U" | cut -d: -f6) || { echo "ERRO: informe o usuário" >&2; exit 1; }
UID_=$(id -u "$U"); GID_=$(id -g "$U")
APPS=/usr/local/share/applications
DADOS=/usr/local/share/macbook-terminal
SERV=/usr/local/share/kio/servicemenus/macbook-terminal-pasta.desktop
L=$UHOME/.config/plank/dock1/launchers
MARCA='pomar-terminal'
cu(){ runuser -u "$U" -- env HOME="$UHOME" XDG_CONFIG_HOME="$UHOME/.config" XDG_DATA_HOME="$UHOME/.local/share" "$@"; }
# na sessão gráfica do usuário (se houver): D-Bus para o gsettings da Dock e o systemd --user
ub(){ runuser -u "$U" -- env HOME="$UHOME" XDG_RUNTIME_DIR="/run/user/$UID_" DBUS_SESSION_BUS_ADDRESS="unix:path=/run/user/$UID_/bus" "$@"; }
sem_bloco(){ [ -f "$1" ] || return 0; sed -i "/^# >>> $MARCA/,/^# <<< $MARCA/d" "$1"; }
CHAVE_DOCK=net.launchpad.plank.dock.settings:/net/launchpad/plank/docks/dock1/

# Troca um item da Dock por outro na mesma posição. Com o plank aberto, apagar e criar arquivo leva o item
# novo para o fim (o plank vigia a pasta): fecha o plank, troca o arquivo e o nome em dock-items, e reabre.
trocar_dock(){ local de=$1 para=$2 lanc=$3 f novo aberto= itens
  f=$(ls "$L"/*-"$de".dockitem 2>/dev/null | head -1 || true)
  [ -n "$f" ] || return 0
  novo="${f%-"$de".dockitem}-$para.dockitem"
  if pgrep -u "$U" -x plank >/dev/null; then
    aberto=1; pkill -u "$U" -x plank || true
    for _ in $(seq 50); do pgrep -u "$U" -x plank >/dev/null || break; sleep 0.1; done
  fi
  printf '[PlankDockItemPreferences]\nLauncher=file://%s\n' "$lanc" > "$novo"
  chown "$UID_:$GID_" "$novo"; rm -f "$f"
  itens=$(ub gsettings get $CHAVE_DOCK dock-items 2>/dev/null || true)
  if [ -n "$itens" ] && [[ $itens == *"'$(basename "$f")'"* ]]; then
    ub gsettings set $CHAVE_DOCK dock-items "${itens//"'$(basename "$f")'"/"'$(basename "$novo")'"}" 2>/dev/null || true
  fi
  [ -z "$aberto" ] || ub systemd-run --user --collect --quiet -u "macbook-plank-$(date +%s%N | cut -c1-13)" \
    -p KillMode=process -E PATH=/usr/local/bin:/usr/bin:/bin plank >/dev/null 2>&1 || true
}

# Restos da versão anterior (Konsole com perfis do Pomar): saem os arquivos que ela pôs no usuário
limpar_konsole_antigo(){
  local K=$UHOME/.local/share/konsole G=$UHOME/.local/share/kxmlgui5/konsole SD=$UHOME/.config/systemd/user
  rm -f "$K"/Pomar-{Basico,Escuro,Pro}.{profile,colorscheme}
  for f in konsoleui.rc sessionui.rc; do
    if [ -f "$G/$f" ] && grep -q 'Pomar OS' "$G/$f"; then rm -f "$G/$f"; [ -f "$G/$f.antes-pomar" ] && mv "$G/$f.antes-pomar" "$G/$f"; fi
  done
  case $(cu kreadconfig5 --file konsolerc --group 'Desktop Entry' --key DefaultProfile 2>/dev/null) in
    Pomar-*) cu kwriteconfig5 --file konsolerc --group 'Desktop Entry' --key DefaultProfile --delete;;
  esac
  sem_bloco "$UHOME/.bashrc"
  rm -f "$UHOME/.config/pomar/terminal.bashrc" "$UHOME/.local/bin/macbook-terminal-tema" /usr/local/bin/macbook-terminal-tema \
        "$SD/pomar-terminal-tema.path" "$SD/pomar-terminal-tema.service" "$SD/default.target.wants/pomar-terminal-tema.path"
}

if [ $remover = 1 ]; then
  [ -f "$APPS/macbook-terminal.desktop" ] && trocar_dock macbook-terminal org.kde.konsole /usr/share/applications/org.kde.konsole.desktop
  update-alternatives --remove x-terminal-emulator /usr/local/bin/macbook-terminal 2>/dev/null || true
  rm -rf /usr/local/lib/macbook-terminal "$DADOS"
  rm -f /usr/local/bin/macbook-terminal{,-ajustes,-sino,-atalhos} "$APPS/macbook-terminal.desktop" "$APPS/org.kde.konsole.desktop" "$SERV"
  sem_bloco "$UHOME/.config/keyd/app.conf"
  rm -f "$UHOME/.config/autostart/pomar-keyd-apps.desktop"
  [ "$(cu kreadconfig5 --file kdeglobals --group General --key TerminalApplication)" = macbook-terminal ] && {
    cu kwriteconfig5 --file kdeglobals --group General --key TerminalApplication --delete
    cu kwriteconfig5 --file kdeglobals --group General --key TerminalService --delete; }
  update-desktop-database "$APPS" 2>/dev/null || true
  echo "terminal: removido (o Konsole volta a ser o terminal; ~/.config/macbook-terminal fica)"; exit 0
fi

# ---------------------------------------------------------------- sistema
[ $compilar = 0 ] || bash "$AQUI/compilar-terminal.sh"
[ -x /usr/local/bin/macbook-terminal ] || { echo "ERRO: /usr/local/bin/macbook-terminal não existe" >&2; exit 1; }
rm -rf "$DADOS.novo"; mkdir -p "$DADOS.novo"
cp -r "$AQUI/perfis" "$AQUI/color-schemes" "$DADOS.novo/"
chmod -R a+rX "$DADOS.novo"; rm -rf "$DADOS"; mv "$DADOS.novo" "$DADOS"
install -Dm755 "$AQUI/ajustes.py" /usr/local/bin/macbook-terminal-ajustes
install -Dm755 "$AQUI/macbook-terminal-sino" /usr/local/bin/macbook-terminal-sino
install -Dm755 "$AQUI/macbook-terminal-atalhos" /usr/local/bin/macbook-terminal-atalhos
install -Dm644 "$AQUI/macbook-terminal.desktop" "$APPS/macbook-terminal.desktop"
install -Dm755 "$AQUI/servico-pasta.desktop" "$SERV"     # fora de /usr/share o KIO pede o bit de execução
python3 -m py_compile /usr/local/bin/macbook-terminal-ajustes; rm -rf /usr/local/bin/__pycache__
# Konsole de reserva: fora do Launchpad e do menu (continua em /usr/bin/konsole)
if [ -f /usr/share/applications/org.kde.konsole.desktop ]; then
  grep -v '^NoDisplay=' /usr/share/applications/org.kde.konsole.desktop \
    | sed '0,/^\[Desktop Entry\]/s//[Desktop Entry]\nNoDisplay=true/' > "$APPS/org.kde.konsole.desktop"
fi
update-alternatives --install /usr/bin/x-terminal-emulator x-terminal-emulator /usr/local/bin/macbook-terminal 60 >/dev/null
update-alternatives --set x-terminal-emulator /usr/local/bin/macbook-terminal >/dev/null
update-desktop-database "$APPS" 2>/dev/null || true
# ⌘T/⌘W/⌘K… só no Terminal: o keyd-application-mapper fala com /var/run/keyd.socket (grupo keyd); vale no próximo login
getent group keyd >/dev/null || groupadd -r keyd
id -nG "$U" | tr ' ' '\n' | grep -qx keyd || usermod -aG keyd "$U"

# ---------------------------------------------------------------- usuário
limpar_konsole_antigo
cu mkdir -p "$UHOME/.config/keyd" "$UHOME/.config/autostart"
sem_bloco "$UHOME/.config/keyd/app.conf"
# o bloco antigo ([konsole], com a mesma marca) sai junto; o novo é o [macbook-terminal]
{ [ -s "$UHOME/.config/keyd/app.conf" ] && echo; cat "$AQUI/app.conf"; } >> "$UHOME/.config/keyd/app.conf"
chown "$UID_:$GID_" "$UHOME/.config/keyd/app.conf"
cat > "$UHOME/.config/autostart/pomar-keyd-apps.desktop" <<EOF
[Desktop Entry]
Type=Application
Name=Atalhos do Mac por aplicativo
Comment=Pomar OS: Cmd do Terminal (keyd-application-mapper, lê ~/.config/keyd/app.conf)
Exec=/usr/local/bin/macbook-terminal-atalhos
NoDisplay=true
X-KDE-autostart-phase=2
EOF
chown "$UID_:$GID_" "$UHOME/.config/autostart/pomar-keyd-apps.desktop"
# terminal do KDE (Dolphin "Abrir Terminal", F4, KRunner, Exec com Terminal=true)
cu kwriteconfig5 --file kdeglobals --group General --key TerminalApplication macbook-terminal
cu kwriteconfig5 --file kdeglobals --group General --key TerminalService macbook-terminal.desktop
# Dock: Konsole → Terminal no mesmo lugar
trocar_dock org.kde.konsole macbook-terminal "$APPS/macbook-terminal.desktop"
# mapeador (e o vigia dele) nesta sessão, já com o app.conf novo, se o usuário já está no grupo keyd
if pgrep -u "$U" -x plasmashell >/dev/null && id -nG "$U" | tr ' ' '\n' | grep -qx keyd && [ -S "/run/user/$UID_/bus" ]; then
  ub systemd-run --user --collect --quiet -u "pomar-keyd-apps-$(date +%s)" -p KillMode=mixed \
    /usr/local/bin/macbook-terminal-atalhos --reiniciar >/dev/null 2>&1 || true
fi
echo "terminal: instalado para $U (Terminal padrão; Konsole de reserva)"
