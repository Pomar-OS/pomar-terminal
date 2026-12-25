#!/usr/bin/env python3
"""Testes do Terminal (fork do QTerminal) sem tela: perfis e esquemas, tabela de atalhos (keyd app.conf × atalhos
do programa), menus, título "usuário — processo — 80×24", claro/escuro, --perfil, a janela de Ajustes e o instalador.

Uso: python3 teste_terminal.py [/usr/local/bin/macbook-terminal]     SO=trecho filtra; DEPURAR=1 mostra o traceback.
O programa roda offscreen (QT_QPA_PLATFORM=offscreen), num HOME temporário e num D-Bus próprio (dbus-run-session):
a configuração e o Terminal de verdade do usuário não são tocados. Sem o programa instalado, os casos dele são
pulados (contam como OK com aviso), e o resto roda.
"""
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import traceback
from pathlib import Path

AQUI = Path(__file__).resolve().parent
BIN = sys.argv[1] if len(sys.argv) > 1 and sys.argv[1] else '/usr/local/bin/macbook-terminal'
BASE = Path(tempfile.mkdtemp(prefix='teste-terminal-'))
CASA = BASE / 'casa'
DADOS = BASE / 'dados'          # cópia dos perfis e esquemas do repositório (o que o instalador põe no sistema)
os.environ.update(QT_QPA_PLATFORM='offscreen', HOME=str(CASA), XDG_CONFIG_HOME=str(CASA / '.config'),
                  XDG_DATA_HOME=str(CASA / '.local/share'), XDG_CACHE_HOME=str(CASA / '.cache'),
                  POMAR_TERMINAL_DADOS=str(DADOS), POMAR_TEMA='claro', POMAR_APARENCIA='claro')
os.environ.pop('XDG_RUNTIME_DIR', None)
casos = []


def caso(f):
    casos.append(f)
    return f


def preparar():
    shutil.rmtree(CASA, ignore_errors=True)
    (CASA / '.config').mkdir(parents=True)
    shutil.rmtree(DADOS, ignore_errors=True)
    DADOS.mkdir(parents=True)
    shutil.copytree(AQUI / 'perfis', DADOS / 'perfis')
    shutil.copytree(AQUI / 'color-schemes', DADOS / 'color-schemes')


def ini(arq):
    d, g = {}, None
    for l in open(arq, encoding='utf-8'):
        l = l.strip()
        if not l or l[0] in '#;':
            continue
        if l.startswith('['):
            g = l.strip('[]')
            d[g] = {}
        elif '=' in l and g:
            k, v = l.split('=', 1)
            d[g][k] = v
    return d


_INFO = {}
_APP = None


def info(*args, aparencia='claro', espera=1500):
    """Roda o Terminal com --pomar-info e devolve o JSON (menus, atalhos, título, perfis…)."""
    chave = (args, aparencia)
    if chave in _INFO:
        return _INFO[chave]
    if not os.access(BIN, os.X_OK):
        raise Pulado(f'{BIN} não instalado')
    env = dict(os.environ, POMAR_APARENCIA=aparencia, POMAR_TERMINAL_INFO='1',
               POMAR_TERMINAL_INFO_ESPERA=str(espera), SHELL='/bin/bash')
    r = subprocess.run(['dbus-run-session', '--', BIN, '--pomar-info', *args], capture_output=True, text=True,
                       timeout=60, env=env, cwd=str(CASA))
    linhas = [l for l in r.stdout.splitlines() if l.startswith('{')]
    assert linhas, f'sem JSON (código {r.returncode}): {r.stderr[-400:]}'
    _INFO[chave] = json.loads(linhas[-1])
    return _INFO[chave]


class Pulado(Exception):
    pass


# ---------------------------------------------------------------- perfis e esquemas
ANSI = ['0,0,0', '153,0,0', '0,166,0', '153,153,0', '0,0,178', '178,0,178', '0,166,178', '191,191,191']


@caso
def perfis_do_mac_com_esquemas_e_fonte():
    nomes = {}
    for f in sorted((AQUI / 'perfis').glob('*.perfil')):
        p = ini(f)['Perfil']
        assert re.fullmatch(r'[a-z0-9-]+', f.stem), f'id com caractere ruim: {f.stem}'
        nomes[f.stem] = p['Nome']
        for k in ('Esquema', 'EsquemaEscuro'):
            if k in p:
                assert (AQUI / 'color-schemes' / f'{p[k]}.colorscheme').is_file(), f'{f.stem}: falta {p[k]}'
        assert p['Fonte'] in ('DejaVu Sans Mono', 'Liberation Mono'), p['Fonte']
        assert p['Colunas'] == '80' and p['Linhas'] == '24', f.stem
        assert p['AoSair'] in ('fechar', 'fechar-se-ok', 'manter')
        assert p['Cursor'] in ('bloco', 'sublinhado', 'barra')
    esperados = {'basico': 'Básico', 'pro': 'Pro', 'homebrew': 'Homebrew', 'oceano': 'Oceano', 'grama': 'Grama',
                 'romance': 'Romance', 'areias-vermelhas': 'Areias Vermelhas', 'silver-aerogel': 'Silver Aerogel',
                 'man-page': 'Man Page'}
    for k, v in esperados.items():
        assert nomes.get(k) == v, f'{k}: {nomes.get(k)}'


@caso
def basico_segue_claro_escuro_e_paleta_do_terminal_app():
    p = ini(AQUI / 'perfis' / 'basico.perfil')['Perfil']
    assert p['Esquema'] == 'basico' and p['EsquemaEscuro'] == 'basico-escuro'
    claro = ini(AQUI / 'color-schemes' / 'basico.colorscheme')
    escuro = ini(AQUI / 'color-schemes' / 'basico-escuro.colorscheme')
    assert claro['Background']['Color'] == '255,255,255' and claro['Foreground']['Color'] == '0,0,0'
    assert escuro['Background']['Color'] == '30,30,30' and escuro['Foreground']['Color'] == '255,255,255'
    for i in (0, 1, 2, 3, 5, 6, 7):
        assert claro[f'Color{i}']['Color'] == ANSI[i], f'Color{i}'
    assert claro['Color4']['Color'] == ANSI[4]
    for f in (AQUI / 'color-schemes').glob('*.colorscheme'):
        assert ini(f)['General']['Opacity'] == '1', f'{f.name}: transparente'


# ---------------------------------------------------------------- atalhos
def app_conf():
    m = {}
    for l in open(AQUI / 'app.conf', encoding='utf-8'):
        l = l.split('#', 1)[0].strip()
        if '=' in l:
            k, v = [x.strip() for x in l.split('=', 1)]
            m[k] = v
    return m


def qt(seq):
    """Tecla do keyd (C-S-t, A-1, C-pageup) → texto do QKeySequence (Ctrl+Shift+T, Alt+1, Ctrl+PgUp)."""
    *mods, tecla = seq.split('-')
    nome = {'pageup': 'PgUp', 'pagedown': 'PgDown', 'comma': ',', 'f3': 'F3'}.get(tecla, tecla.upper())
    ordem = [x for x, k in (('Ctrl', 'C'), ('Alt', 'A'), ('Shift', 'S')) if k in mods]
    return '+'.join(ordem + [nome])


@caso
def app_conf_secao_do_terminal_sem_copiar_colar():
    texto = open(AQUI / 'app.conf', encoding='utf-8').read()
    assert '[macbook-terminal]' in texto and '# >>> pomar-terminal' in texto and '# <<< pomar-terminal' in texto
    m = app_conf()
    # ⌘C/⌘V são globais (keyd.conf: Ctrl+Insert/Shift+Insert); o Control nunca é remapeado
    assert 'cmd.c' not in m and 'cmd.v' not in m
    assert not [k for k in m if k.startswith('control')]
    for k in ('cmd.n', 'cmd.t', 'cmd.w', 'cmd.d', 'cmd+shift.d', 'cmd.k', 'cmd.f', 'cmd.a', 'cmd.1', 'cmd.9',
              'cmd+shift.leftbrace', 'cmd+shift.rightbrace'):
        assert k in m, f'falta {k}'


@caso
def cada_atalho_do_app_conf_existe_no_terminal():
    d = info()
    todas = {s: nome for nome, seqs in d['atalhos'].items() for s in seqs}
    acao = {'cmd.n': 'New Window', 'cmd.t': 'Add Tab', 'cmd.w': 'Close Tab', 'cmd+shift.w': 'Close Window',
            'cmd.d': 'Split Pane', 'cmd+shift.d': 'Collapse Subterminal', 'cmd.k': 'Clear Active Terminal',
            'cmd.f': 'Find', 'cmd.g': 'Find Next', 'cmd+shift.g': 'Find Previous', 'cmd.a': 'Select All',
            'cmd.s': 'Export Text', 'cmd+shift.leftbrace': 'Previous Tab', 'cmd+shift.rightbrace': 'Next Tab',
            'cmd.1': 'Tab 1', 'cmd.9': 'Tab 9'}
    for k, v in app_conf().items():
        s = qt(v)
        assert s in todas, f'{k} = {v} ({s}) não é atalho do Terminal'
        if k in acao:
            assert todas[s] == acao[k], f'{k}: {s} faz {todas[s]}, esperado {acao[k]}'
    # ⌘C ⌘V (keyd: Ctrl+Insert / Shift+Insert) e ⌘+ ⌘− ⌘0 ⌘, (chegam como Ctrl)
    for s, nome in (('Ctrl+Ins', 'Copy Selection'), ('Shift+Ins', 'Paste Clipboard'), ('Ctrl++', 'Zoom in'),
                    ('Ctrl+=', 'Zoom in'), ('Ctrl+-', 'Zoom out'), ('Ctrl+0', 'Zoom reset'),
                    ('Ctrl+,', 'Preferences...'), ('Ctrl+Tab', 'Next Tab')):
        assert todas.get(s) == nome, f'{s}: {todas.get(s)}'


@caso
def control_fica_para_o_shell():
    d = info()
    proibidos = {f'Ctrl+{c}' for c in 'ABCDEFGHIJKLMNOPQRSTUVWXYZ'}   # ⌃C ⌃W ⌃K ⌃R… são do shell
    for nome, seqs in d['atalhos'].items():
        for s in seqs:
            assert s not in proibidos, f'{nome} usa {s}: tiraria a tecla do shell'


# ---------------------------------------------------------------- janela, menus, título
@caso
def menus_do_terminal_do_mac_em_portugues():
    d = info()
    titulos = [m['titulo'] for m in d['menus']]
    assert titulos == ['Terminal', 'Shell', 'Editar', 'Visualizar', 'Janela', 'Ajuda'], titulos
    texto = json.dumps(d['menus'], ensure_ascii=False)
    for t in ('Sobre o Terminal', 'Ajustes…', 'Encerrar Terminal', 'Nova Janela', 'Nova Aba', 'Fechar Aba',
              'Fechar Janela', 'Exportar Texto Como…', 'Copiar', 'Colar', 'Selecionar Tudo', 'Limpar até o Início',
              'Buscar…', 'Buscar Próximo', 'Dividir Painel', 'Fechar Painel Dividido', 'Tamanho Padrão da Fonte',
              'Mostrar Barra de Abas', 'Mostrar Próxima Aba', 'Minimizar', 'Ajuda do Terminal', 'Usar Perfil',
              'Areias Vermelhas', 'Nova Janela com o Perfil – Básico'):
        assert t in texto, f'falta "{t}" nos menus'


@caso
def titulo_usuario_processo_80x24():
    d = info()
    usuario = os.environ.get('USER') or subprocess.run(['id', '-un'], capture_output=True, text=True).stdout.strip()
    assert d['titulo'] == f'{usuario} — bash — 80×24', d['titulo']
    assert (d['colunas'], d['linhas']) == (80, 24)
    assert d['classe'] == 'macbook-terminal' and d['versao'].endswith('-pomar')
    assert d['ini'] == str(CASA / '.config/macbook-terminal/macbook-terminal.ini'), d['ini']
    assert d['escapado'] == '/tmp/Meu\\ Arquivo\\ \\(1\\).txt', d['escapado']


@caso
def perfil_padrao_claro_escuro_e_perfil_escolhido():
    d = info()
    assert d['perfil'] == 'basico' and d['padrao'] == 'basico'
    basico = next(p for p in d['perfis'] if p['id'] == 'basico')
    assert basico['esquema'].endswith('/basico.colorscheme') and basico['fonte'] == 'DejaVu Sans Mono'
    e = info(aparencia='escuro')
    assert e['escuro'] is True
    assert next(p for p in e['perfis'] if p['id'] == 'basico')['esquema'].endswith('/basico-escuro.colorscheme')
    assert next(p for p in e['perfis'] if p['id'] == 'pro')['esquema'].endswith('/pro.colorscheme')
    assert info('--perfil', 'homebrew')['perfil'] == 'homebrew'


@caso
def perfil_do_usuario_e_padrao_dos_ajustes_valem():
    preparar()
    _INFO.clear()
    usu = CASA / '.local/share/macbook-terminal/perfis'
    usu.mkdir(parents=True)
    texto = open(DADOS / 'perfis' / 'oceano.perfil', encoding='utf-8').read().replace('Colunas=80', 'Colunas=100')
    (usu / 'oceano.perfil').write_text(texto, encoding='utf-8')
    cfg = CASA / '.config/macbook-terminal'
    cfg.mkdir(parents=True)
    (cfg / 'macbook-terminal.ini').write_text('[Pomar]\nPerfilPadrao=oceano\n', encoding='utf-8')
    d = info()
    assert d['padrao'] == 'oceano' and d['perfil'] == 'oceano', (d['padrao'], d['perfil'])
    assert d['colunas'] == 100, d['colunas']
    assert re.search(r' — 100×24$', d['titulo']), d['titulo']
    _INFO.clear()
    preparar()


# ---------------------------------------------------------------- Ajustes (macbook-terminal-ajustes)
def ajustes():
    from importlib.machinery import SourceFileLoader
    from importlib.util import module_from_spec, spec_from_file_location
    from PyQt5.QtWidgets import QApplication
    global _APP
    _APP = QApplication.instance() or QApplication([])
    loader = SourceFileLoader('ajustes_terminal', str(AQUI / 'ajustes.py'))
    spec = spec_from_file_location('ajustes_terminal', str(AQUI / 'ajustes.py'), loader=loader)
    m = module_from_spec(spec)
    loader.exec_module(m)
    return m


@caso
def ajustes_geral_e_perfis_como_no_mac():
    preparar()
    m = ajustes()
    j = m.Ajustes()
    assert j.b_geral.text() == 'Geral' and j.b_perfis.text() == 'Perfis'
    assert [j.abas.tabText(i) for i in range(j.abas.count())] == ['Texto', 'Janela', 'Shell', 'Avançado']
    nomes = [j.lista.item(i).text() for i in range(j.lista.count())]
    assert nomes[0] == 'Básico  (Padrão)' and 'Areias Vermelhas' in nomes, nomes
    j.mostrar(1)
    assert j.windowTitle() == 'Perfis'
    j.close()


@caso
def ajustes_gravam_o_que_o_terminal_le():
    preparar()
    m = ajustes()
    j = m.Ajustes()
    # perfil Pro: muda o cursor e o tamanho → cópia do usuário; o sistema fica intacto
    for i in range(j.lista.count()):
        if j.lista.item(i).data(0x0100) == 'pro':
            j.lista.setCurrentRow(i)
    assert j.perfil_atual() == 'pro'
    j.g_cursor.button(2).click()
    j.s_col.setValue(120)
    usu = CASA / '.local/share/macbook-terminal/perfis/pro.perfil'
    p = ini(usu)['Perfil']
    assert p['Cursor'] == 'barra' and p['Colunas'] == '120' and p['Nome'] == 'Pro', p
    assert ini(DADOS / 'perfis/pro.perfil')['Perfil']['Colunas'] == '80'
    assert j.b_restaurar.isEnabled()
    j.restaurar_perfil()
    assert not usu.exists()
    # Padrão e Geral → [Pomar] do .ini
    j.tornar_padrao()
    j.c_aba_pasta.setCurrentIndex(0)
    j.r_comando.setChecked(True)
    j.e_comando.setText('/bin/sh')
    j.gravar_geral()
    g = ini(CASA / '.config/macbook-terminal/macbook-terminal.ini')['Pomar']
    assert g['PerfilPadrao'] == 'pro' and g['NovasAbasPasta'] == 'inicio', g
    assert g['Shell'] == 'comando' and g['Comando'] == '/bin/sh', g
    # novo perfil (cópia) e apagar
    antes = j.lista.count()
    j.novo_perfil()
    assert j.lista.count() == antes + 1 and j.perfil_atual().startswith('perfil-')
    novo = j.perfil_atual()
    m.QMessageBox.question = staticmethod(lambda *a, **k: m.QMessageBox.Yes)
    j.apagar_perfil()
    assert j.lista.count() == antes and not (CASA / f'.local/share/macbook-terminal/perfis/{novo}.perfil').exists()
    j.close()
    preparar()


# ---------------------------------------------------------------- instalação
@caso
def instalador_e_compilacao_fixos():
    for s in ('instalar.sh', 'compilar-terminal.sh', 'macbook-terminal-sino', 'macbook-terminal-atalhos'):
        r = subprocess.run(['bash', '-n', str(AQUI / s)], capture_output=True, text=True)
        assert r.returncode == 0, f'{s}: {r.stderr}'
    c = open(AQUI / 'compilar-terminal.sh', encoding='utf-8').read()
    assert re.search(r'^VERSAO=1\.4\.0$', c, re.M)
    assert re.search(r'^SHA_QT=[0-9a-f]{64}', c, re.M) and re.search(r'^SHA_QTW=[0-9a-f]{64}', c, re.M)
    for p in ('qterminal-pomar.patch', 'qtermwidget-pomar.patch'):
        t = open(AQUI / p, encoding='utf-8').read()
        assert t.startswith('diff --git'), p
    i = open(AQUI / 'instalar.sh', encoding='utf-8').read()
    assert 'x-terminal-emulator' in i and 'TerminalApplication' in i and 'trocar_dock org.kde.konsole' in i
    dsk = open(AQUI / 'macbook-terminal.desktop', encoding='utf-8').read()
    assert 'StartupWMClass=macbook-terminal' in dsk and 'Categories=System;TerminalEmulator;' in dsk


@caso
def patches_aplicam_no_codigo_fixo():
    cache = Path('/var/cache/macbook-terminal')
    tars = {'qterminal': cache / 'qterminal_1.4.0.orig.tar.xz', 'qtermwidget': cache / 'qtermwidget_1.4.0.orig.tar.xz'}
    if not all(t.is_file() for t in tars.values()):
        raise Pulado('código-fonte não baixado (o compilar-terminal.sh baixa)')
    for nome, tar in tars.items():
        d = BASE / f'fonte-{nome}'
        d.mkdir()
        subprocess.run(['tar', '-xf', str(tar), '-C', str(d)], check=True)
        r = subprocess.run(['patch', '--dry-run', '-p1', '-s', '-d', str(d / f'{nome}-1.4.0'), '-i',
                            str(AQUI / f'{nome}-pomar.patch')], capture_output=True, text=True)
        assert r.returncode == 0, f'{nome}: {r.stdout[-300:]}{r.stderr[-300:]}'


def main():
    preparar()
    so = os.environ.get('SO', '')
    sel = [c for c in casos if so in c.__name__]
    ok = 0
    for c in sel:
        nome = c.__name__.replace('_', ' ')
        try:
            c()
            ok += 1
            print(f'OK    terminal: {nome}')
        except Pulado as e:
            ok += 1
            print(f'OK    terminal: {nome} (pulado: {e})')
        except Exception as e:
            print(f'FALHA terminal: {nome}\n        → {e}')
            if os.environ.get('DEPURAR'):
                traceback.print_exc()
    print(f'== Terminal: {ok}/{len(sel)} OK')
    shutil.rmtree(BASE, ignore_errors=True)
    return 0 if ok == len(sel) else 1


if __name__ == '__main__':
    sys.exit(main())
