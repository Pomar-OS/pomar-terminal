🇧🇷 Português · [🇺🇸 English](README.en.md)

# Pomar Terminal

O Terminal do Mac: perfis, abas, painel dividido e os atalhos de sempre, com o ⌃C livre para o shell.

Faz parte do **[Pomar OS](https://github.com/Pomar-OS/pomar-os)**, que dá o jeito do Mac a qualquer computador com Ubuntu 24.04, principalmente aos Macs antigos. O desenvolvimento acontece no `pomar-os`; este repositório é uma cópia sincronizada a cada versão, para quem quer estudar ou reaproveitar só este programa.

![Terminal](https://raw.githubusercontent.com/Pomar-OS/pomar-os/main/docs/imagens/terminal.webp)

## O que faz

- Fork do QTerminal 1.4.0 (LXQt, GPL-2.0+), compilado na instalação com os patches do Pomar
- Perfis do Mac: Básico (segue o claro/escuro), Pro, Homebrew, Oceano, Grama, Romance, Areias Vermelhas, Silver Aerogel, Man Page e Cores Sólidas
- Título como no Mac: “usuário — processo — 80×24”; o tamanho aparece no meio da janela ao redimensionar
- Abas no estilo do Mac, com o botão +; a barra só aparece com duas abas ou mais
- Menus Terminal, Shell, Editar, Visualizar, Janela e Ajuda na barra de menus; Usar Perfil troca o da aba
- Ajustes (⌘,) com Geral e Perfis: perfil padrão, perfil das janelas e abas novas, shell, cores, fonte, cursor e “Ao sair do shell”
- Arrastar um arquivo cola o caminho já escapado; clique direito com Copiar, Colar, Abrir Manual e Buscar no Google
- “Abrir Terminal” do Arquivos e os serviços “Novo Terminal na Pasta”; é o terminal padrão do sistema

## Atalhos

| Atalho | O que faz |
|---|---|
| ⌘N / ⌘T | nova janela / nova aba |
| ⌘W / ⇧⌘W | fechar aba / janela |
| ⌘D / ⇧⌘D | dividir painel / fechar o dividido |
| ⌘K | limpar até o início |
| ⌘C / ⌘V | copiar / colar |
| ⌃C | interromper (vai para o shell) |
| ⌘F / ⌘G | buscar / próximo |
| ⌘+ / ⌘− / ⌘0 | fonte maior / menor / padrão |
| ⇧⌘[ / ⇧⌘] | aba anterior / próxima |
| ⌘1 … ⌘9 | ir para a aba |
| ⌘, | ajustes |

## Usar

O jeito mais simples é instalar o Pomar OS inteiro: veja o [guia de instalação](https://github.com/Pomar-OS/pomar-os/blob/main/docs/INSTALAR.md).

Para estudar ou rodar só este programa num Ubuntu 24.04 com KDE Plasma 5, o código está em `src/` (com `src/comum/`, a biblioteca comum dos apps). As dependências de cada app estão na etapa `75-macos.sh` do pomar-os.

Os nomes que aparecem na tela vêm do pacote de marca (`src/comum/marca.py`).

## Testes

Os arquivos `teste_*.py` rodam sem tela (`QT_QPA_PLATFORM=offscreen`), com dados e serviços falsos.

## Licença e autores

GPL-3.0. Criado por **Alan Grossi** e **Claude** (Anthropic), 2026.

