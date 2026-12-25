# Terminal do Pomar OS

Fork do **QTerminal 1.4.0 + QTermWidget 1.4.0** (LXQt, Qt5, GPL-2.0-or-later) com a cara e o uso do Terminal do
Mac. Como o plank: versão fixa do código de cima, os nossos patches aqui e compilação na instalação.

| Arquivo | Para quê |
|---|---|
| `compilar-terminal.sh` | baixa os `.orig.tar.xz` do Ubuntu (SHA-256 fixo), aplica os patches, compila em `/usr/local/lib/macbook-terminal` e liga `/usr/local/bin/macbook-terminal`; não recompila se nada mudou (`--forcar`) |
| `qtermwidget-pomar.patch` | soltar arquivo cola o caminho escapado; aviso "80 × 24" ao redimensionar; código de saída do shell; busca, Selecionar Tudo, Limpar até o Início; menus de link em português |
| `qterminal-pomar.patch` | perfis (`src/pomar.cpp`), título "usuário — processo — 80×24", abas do Mac com "+", menus Terminal/Shell/Editar/Visualizar/Janela/Ajuda, atalhos sem ⌃ sozinho, Usar Perfil, Ao sair do shell, instância única por D-Bus (`br.pomar.Terminal-<pid>`), `--pomar-info` e `pomarEstado`/`pomarAcao` para os testes |
| `perfis/*.perfil`, `color-schemes/` | Básico (segue o claro/escuro), Pro, Homebrew, Oceano, Grama, Romance, Areias Vermelhas, Silver Aerogel, Man Page, Cores Sólidas |
| `ajustes.py` | `macbook-terminal-ajustes` (⌘,): Geral e Perfis; grava em `~/.config/macbook-terminal/macbook-terminal.ini` ([Pomar]) e em `~/.local/share/macbook-terminal/perfis/` |
| `app.conf` | bloco `[macbook-terminal]` do `~/.config/keyd/app.conf`: ⌘T ⌘N ⌘W ⌘D ⌘K ⌘F ⌘G ⌘A ⌘S ⌘1…9 ⌘⇧[ ⌘⇧] |
| `macbook-terminal-atalhos` | início da sessão: `keyd-application-mapper` (usuário no grupo keyd) |
| `macbook-terminal-sino` | o "beep" toca o som de alerta da marca |
| `macbook-terminal.desktop`, `servico-pasta.desktop` | o app (Nova Janela, Nova Aba) e os serviços "Novo Terminal na Pasta" do Dolphin |
| `instalar.sh` | chamado pelo `75-macos.sh`: compila, instala, terminal padrão (x-terminal-emulator, kdeglobals), troca o Konsole pelo Terminal na Dock na mesma posição, Konsole de reserva (NoDisplay); `--remover` desfaz |
| `teste_terminal.py` | sem tela (offscreen): perfis, tabela de atalhos × app.conf, menus, título, claro/escuro, Ajustes, patches |

O teste de ponta a ponta, com teclado real, fica em `testes/completo/secoes/terminal.py`.

## Atalhos
O keyd entrega ⌘ como ⌃. O Terminal só usa ⌃⇧ e ⌃⌥⇧ nos seus atalhos, e o mapeador por app traduz ⌘T → ⌃⇧T etc.
Assim ⌃C, ⌃W, ⌃K, ⌃R… continuam indo para o shell. ⌘C/⌘V já são ⌃Insert/⇧Insert no keyd global; ⌘+ ⌘− ⌘0 ⌘,
chegam como ⌃ e o Terminal os aceita direto.

## Mexer no código
Extraia os dois `.orig.tar.xz` (o compilar guarda em `/var/cache/macbook-terminal`), `git init` e commit,
aplique o patch, mude, e gere de novo com `git add -A && git diff --cached > qterminal-pomar.patch`.
`compilar-terminal.sh --so-compilar DIR` compila numa pasta à parte, sem instalar.
