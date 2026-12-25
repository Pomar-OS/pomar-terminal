#!/usr/bin/env python3
"""Ajustes do Terminal (⌘,): Geral e Perfis, como a janela de Ajustes do Terminal do Mac.

Instalado como /usr/local/bin/macbook-terminal-ajustes; o Terminal (macbook-terminal) o abre pelo menu
Terminal ▸ Ajustes… e relê tudo sozinho quando um arquivo muda (não há botão OK: vale na hora, como no Mac).

Onde fica cada coisa (o mesmo que o Terminal lê, ver src/pomar.cpp do patch):
- Escolhas gerais: grupo [Pomar] de ~/.config/macbook-terminal/macbook-terminal.ini (QSettings, formato INI).
- Perfis do sistema: /usr/local/share/macbook-terminal/perfis/<id>.perfil (e color-schemes/<nome>.colorscheme).
- Perfis do usuário: ~/.local/share/macbook-terminal/perfis/<id>.perfil; o mesmo id substitui o do sistema.
  Mudar um perfil do sistema grava uma cópia do usuário; "Restaurar" apaga a cópia.
Ambiente (testes): POMAR_TERMINAL_DADOS (pasta do sistema), POMAR_TEMA (claro|escuro).
"""
import os
import sys

from PyQt5.QtCore import QRectF, QSettings, QSize, Qt, pyqtSignal
from PyQt5.QtGui import QColor, QFont, QIcon, QPainter, QPainterPath, QPalette, QPen, QPixmap
from PyQt5.QtNetwork import QLocalServer, QLocalSocket
from PyQt5.QtWidgets import (QApplication, QButtonGroup, QCheckBox, QComboBox, QFontDialog, QFormLayout, QFrame,
                             QHBoxLayout, QLabel, QLineEdit, QListWidget, QListWidgetItem, QMainWindow, QMessageBox,
                             QPushButton, QRadioButton, QSlider, QSpinBox, QStackedWidget, QTabWidget, QToolButton,
                             QVBoxLayout, QWidget)

__version__ = '1.0'

SISTEMA = os.environ.get('POMAR_TERMINAL_DADOS') or '/usr/local/share/macbook-terminal'
AZUL = QColor(0, 122, 255)
CURSORES = [('bloco', 'Bloco'), ('sublinhado', 'Sublinhado'), ('barra', 'Barra vertical')]
AO_SAIR = [('fechar', 'Fechar a janela'), ('fechar-se-ok', 'Fechar se o shell tiver saído sem erros'),
           ('manter', 'Não fechar a janela')]
CHAVES = ['Nome', 'Ordem', 'Esquema', 'EsquemaEscuro', 'Fonte', 'Tamanho', 'Cursor', 'Piscar', 'Colunas', 'Linhas',
          'AoSair', 'Opacidade', 'NegritoBrilhante', 'Sino']


# ---------------------------------------------------------------- dados
def dados_usuario():
    base = os.environ.get('XDG_DATA_HOME') or os.path.expanduser('~/.local/share')
    return os.path.join(base, 'macbook-terminal')


def config():
    """QSettings do Terminal (~/.config/macbook-terminal/macbook-terminal.ini), o mesmo arquivo do programa."""
    s = QSettings(QSettings.IniFormat, QSettings.UserScope, 'macbook-terminal', 'macbook-terminal')
    s.setIniCodec('UTF-8')
    return s


def ler_ini(arq):
    """Lê o grupo [Perfil] de um .perfil (formato INI simples, UTF-8)."""
    d, grupo = {}, None
    try:
        with open(arq, encoding='utf-8') as f:
            for linha in f:
                linha = linha.strip()
                if not linha or linha[0] in '#;':
                    continue
                if linha.startswith('['):
                    grupo = linha.strip('[]')
                    continue
                if grupo == 'Perfil' and '=' in linha:
                    k, v = linha.split('=', 1)
                    d[k.strip()] = v.strip()
    except OSError:
        pass
    return d


def gravar_ini(arq, d):
    os.makedirs(os.path.dirname(arq), exist_ok=True)
    tmp = arq + '.tmp'
    with open(tmp, 'w', encoding='utf-8') as f:
        f.write('# Perfil do Terminal (gravado pelos Ajustes do Terminal)\n[Perfil]\n')
        for k in CHAVES + sorted(set(d) - set(CHAVES)):
            if k in d and d[k] != '':
                f.write(f'{k}={d[k]}\n')
    os.replace(tmp, arq)


def perfis():
    """{id: dict} dos perfis (usuário por cima do sistema), em ordem (Ordem, nome)."""
    r = {}
    for base, origem in ((SISTEMA, 'sistema'), (dados_usuario(), 'usuario')):
        pasta = os.path.join(base, 'perfis')
        try:
            nomes = sorted(os.listdir(pasta))
        except OSError:
            continue
        for n in nomes:
            if n.endswith('.perfil'):
                pid = n[:-len('.perfil')]
                d = ler_ini(os.path.join(pasta, n))
                d.setdefault('Nome', pid)
                d['_id'] = pid
                d['_sistema'] = r.get(pid, {}).get('_sistema', False) or origem == 'sistema'
                d['_usuario'] = origem == 'usuario'
                r[pid] = d
    return dict(sorted(r.items(), key=lambda kv: (int(kv[1].get('Ordem', 50) or 50), kv[1]['Nome'].lower())))


def arquivo_usuario(pid):
    return os.path.join(dados_usuario(), 'perfis', f'{pid}.perfil')


def esquemas():
    """{nome do arquivo: descrição} dos esquemas de cores do sistema e do usuário."""
    r = {}
    for base in (SISTEMA, dados_usuario()):
        pasta = os.path.join(base, 'color-schemes')
        try:
            for n in sorted(os.listdir(pasta)):
                if n.endswith('.colorscheme'):
                    nome = n[:-len('.colorscheme')]
                    desc = nome
                    for l in open(os.path.join(pasta, n), encoding='utf-8', errors='replace'):
                        if l.startswith('Description='):
                            desc = l.split('=', 1)[1].strip()
                    r[nome] = desc
        except OSError:
            pass
    return r


def cores_esquema(nome):
    """(fundo, texto) de um esquema."""
    fundo, texto = QColor('white'), QColor('black')
    for base in (dados_usuario(), SISTEMA):
        arq = os.path.join(base, 'color-schemes', f'{nome}.colorscheme')
        if not os.path.isfile(arq):
            continue
        grupo = None
        for l in open(arq, encoding='utf-8', errors='replace'):
            l = l.strip()
            if l.startswith('['):
                grupo = l.strip('[]')
            elif l.startswith('Color=') and grupo in ('Background', 'Foreground'):
                try:
                    c = QColor(*[int(x) for x in l.split('=', 1)[1].split(',')[:3]])
                except ValueError:
                    continue
                if grupo == 'Background':
                    fundo = c
                else:
                    texto = c
        break
    return fundo, texto


def escuro():
    forcado = os.environ.get('POMAR_TEMA')
    if forcado in ('claro', 'escuro'):
        return forcado == 'escuro'
    arq = os.path.join(os.environ.get('XDG_CONFIG_HOME') or os.path.expanduser('~/.config'), 'macbook-aparencia')
    try:
        return open(arq).read().strip() == 'escuro'
    except OSError:
        return QApplication.palette().color(QPalette.Window).lightness() < 128


def esquema_visivel(d):
    """O esquema que o perfil mostra agora (o Básico segue o claro/escuro)."""
    if escuro() and d.get('EsquemaEscuro'):
        return d['EsquemaEscuro']
    return d.get('Esquema', 'basico')


def novo_id(existentes, base='perfil'):
    n = 1
    while f'{base}-{n}' in existentes:
        n += 1
    return f'{base}-{n}'


# ---------------------------------------------------------------- desenho
def icone_geral(cor):
    """Engrenagem (aba Geral)."""
    pm = QPixmap(56, 56)
    pm.fill(Qt.transparent)
    p = QPainter(pm)
    p.setRenderHint(QPainter.Antialiasing)
    p.translate(28, 28)
    p.setPen(Qt.NoPen)
    p.setBrush(cor)
    for i in range(8):
        p.save()
        p.rotate(i * 45)
        p.drawRoundedRect(-3, -15, 6, 7, 1.5, 1.5)
        p.restore()
    p.drawEllipse(-11, -11, 22, 22)
    p.setBrush(Qt.transparent)
    p.setCompositionMode(QPainter.CompositionMode_Clear)
    p.setBrush(Qt.black)
    p.drawEllipse(-4, -4, 8, 8)
    p.end()
    return QIcon(pm)


def icone_perfis(cor):
    """Janela de terminal com ">_" (aba Perfis)."""
    pm = QPixmap(56, 56)
    pm.fill(Qt.transparent)
    p = QPainter(pm)
    p.setRenderHint(QPainter.Antialiasing)
    p.setPen(QPen(cor, 2.4))
    p.setBrush(Qt.NoBrush)
    p.drawRoundedRect(8, 12, 40, 32, 5, 5)
    p.drawLine(12, 20, 44, 20)
    cam = QPainterPath()
    cam.moveTo(15, 27)
    cam.lineTo(21, 31.5)
    cam.lineTo(15, 36)
    p.drawPath(cam)
    p.drawLine(24, 37, 33, 37)
    p.end()
    return QIcon(pm)


def miniatura(d, tam=QSize(64, 42)):
    """Prévia do perfil como a do Mac: o fundo com "Aa" na cor do texto."""
    fundo, texto = cores_esquema(esquema_visivel(d))
    pm = QPixmap(tam)
    pm.fill(Qt.transparent)
    p = QPainter(pm)
    p.setRenderHint(QPainter.Antialiasing)
    p.setPen(QPen(QColor(0, 0, 0, 60), 1))
    p.setBrush(fundo)
    p.drawRoundedRect(QRectF(0.5, 0.5, tam.width() - 1, tam.height() - 1), 5, 5)
    f = QFont(d.get('Fonte', 'DejaVu Sans Mono'))
    f.setPixelSize(13)
    p.setFont(f)
    p.setPen(texto)
    p.drawText(pm.rect().adjusted(6, 4, -4, -4), Qt.AlignLeft | Qt.AlignTop, 'Aa_')
    p.end()
    ic = QIcon(pm)
    ic.addPixmap(pm, QIcon.Selected)      # sem o tom azul da seleção por cima da prévia
    return ic


# ---------------------------------------------------------------- janela
class BotaoAba(QToolButton):
    """Botão da barra de cima (Geral, Perfis): ícone sobre o nome; o ativo fica realçado, como no Mac."""

    def __init__(self, texto, icone_fn):
        super().__init__()
        self.icone_fn = icone_fn
        self.setText(texto)
        self.setCheckable(True)
        self.setAutoExclusive(True)
        self.setToolButtonStyle(Qt.ToolButtonTextUnderIcon)
        self.setIconSize(QSize(30, 30))
        self.setFixedSize(QSize(76, 58))
        self.setFocusPolicy(Qt.NoFocus)
        self.pintar()

    def pintar(self):
        self.setIcon(self.icone_fn(QColor('#d8d8dc') if escuro() else QColor('#5b5b60')))


class Ajustes(QMainWindow):
    mudou = pyqtSignal()

    def __init__(self):
        super().__init__()
        self.setWindowTitle('Geral')
        self.setObjectName('ajustesTerminal')
        self._carregando = False
        self.cfg = config()
        central = QWidget()
        self.setCentralWidget(central)
        lay = QVBoxLayout(central)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(0)
        # barra de cima com as abas
        barra = QFrame(objectName='barra')
        bl = QHBoxLayout(barra)
        bl.setContentsMargins(8, 6, 8, 6)
        bl.addStretch()
        self.b_geral = BotaoAba('Geral', icone_geral)
        self.b_perfis = BotaoAba('Perfis', icone_perfis)
        for b in (self.b_geral, self.b_perfis):
            bl.addWidget(b)
        bl.addStretch()
        lay.addWidget(barra)
        self.paginas = QStackedWidget()
        lay.addWidget(self.paginas, 1)
        self.paginas.addWidget(self._pagina_geral())
        self.paginas.addWidget(self._pagina_perfis())
        self.b_geral.clicked.connect(lambda: self.mostrar(0))
        self.b_perfis.clicked.connect(lambda: self.mostrar(1))
        self.recarregar()
        self.mostrar(1 if os.environ.get('POMAR_TERMINAL_AJUSTES_ABA') == 'perfis' else 0)
        self._estilo()

    # ---------- geral
    def _pagina_geral(self):
        w = QWidget()
        f = QFormLayout(w)
        f.setContentsMargins(40, 26, 40, 26)
        f.setHorizontalSpacing(14)
        f.setVerticalSpacing(12)
        f.setLabelAlignment(Qt.AlignRight | Qt.AlignVCenter)
        self.c_inicial = QComboBox()
        lin = QHBoxLayout()
        lin.addWidget(QLabel('Nova janela com o perfil:'))
        lin.addWidget(self.c_inicial, 1)
        f.addRow('Ao iniciar, abrir:', lin)
        self.c_jan_perfil = QComboBox()
        self.c_jan_perfil.addItems(['Perfil Padrão', 'Mesmo Perfil'])
        self.c_jan_pasta = QComboBox()
        self.c_jan_pasta.addItems(['Diretório de Trabalho Padrão', 'Mesmo Diretório de Trabalho'])
        v = QVBoxLayout()
        v.addWidget(self.c_jan_perfil)
        v.addWidget(self.c_jan_pasta)
        f.addRow('Novas janelas abrem com:', v)
        self.c_aba_perfil = QComboBox()
        self.c_aba_perfil.addItems(['Perfil Padrão', 'Mesmo Perfil'])
        self.c_aba_pasta = QComboBox()
        self.c_aba_pasta.addItems(['Diretório de Trabalho Padrão', 'Mesmo Diretório de Trabalho'])
        v = QVBoxLayout()
        v.addWidget(self.c_aba_perfil)
        v.addWidget(self.c_aba_pasta)
        f.addRow('Novas abas abrem com:', v)
        self.r_login = QRadioButton(f'Shell de login padrão ({os.environ.get("SHELL") or "/bin/bash"})')
        self.r_comando = QRadioButton('Comando (caminho completo):')
        self.e_comando = QLineEdit()
        self.e_comando.setPlaceholderText('/usr/bin/zsh')
        g = QButtonGroup(w)
        g.addButton(self.r_login)
        g.addButton(self.r_comando)
        v = QVBoxLayout()
        v.addWidget(self.r_login)
        v.addWidget(self.r_comando)
        v.addWidget(self.e_comando)
        f.addRow('Shells abrem com:', v)
        for c in (self.c_inicial, self.c_jan_perfil, self.c_jan_pasta, self.c_aba_perfil, self.c_aba_pasta):
            c.currentIndexChanged.connect(self.gravar_geral)
        self.r_login.toggled.connect(self.gravar_geral)
        self.e_comando.editingFinished.connect(self.gravar_geral)
        return w

    def gravar_geral(self):
        if self._carregando:
            return
        s = self.cfg
        s.setValue('Pomar/PerfilInicial', self.c_inicial.currentData() or '')
        s.setValue('Pomar/NovasJanelasPerfil', 'mesmo' if self.c_jan_perfil.currentIndex() else 'padrao')
        s.setValue('Pomar/NovasJanelasPasta', 'mesma' if self.c_jan_pasta.currentIndex() else 'inicio')
        s.setValue('Pomar/NovasAbasPerfil', 'mesmo' if self.c_aba_perfil.currentIndex() else 'padrao')
        s.setValue('Pomar/NovasAbasPasta', 'mesma' if self.c_aba_pasta.currentIndex() else 'inicio')
        s.setValue('Pomar/Shell', 'comando' if self.r_comando.isChecked() else 'login')
        s.setValue('Pomar/Comando', self.e_comando.text().strip())
        s.sync()
        self.e_comando.setEnabled(self.r_comando.isChecked())
        self.mudou.emit()

    # ---------- perfis
    def _pagina_perfis(self):
        w = QWidget()
        h = QHBoxLayout(w)
        h.setContentsMargins(18, 16, 18, 16)
        h.setSpacing(16)
        esq = QVBoxLayout()
        self.lista = QListWidget(objectName='perfis')
        self.lista.setIconSize(QSize(64, 42))
        self.lista.setSpacing(2)
        self.lista.setFixedWidth(250)
        self.lista.currentItemChanged.connect(lambda *_: self.mostrar_perfil())
        esq.addWidget(self.lista, 1)
        bot = QHBoxLayout()
        bot.setSpacing(0)
        self.b_mais = QPushButton('+', objectName='mini')
        self.b_menos = QPushButton('−', objectName='mini')
        self.b_padrao = QPushButton('Padrão', objectName='mini')
        self.b_restaurar = QPushButton('Restaurar', objectName='mini')
        for b in (self.b_mais, self.b_menos):
            b.setFixedWidth(30)
        self.b_mais.setToolTip('Novo perfil (cópia do selecionado)')
        self.b_menos.setToolTip('Apagar o perfil')
        self.b_padrao.setToolTip('Usar este perfil nas janelas e abas novas')
        self.b_restaurar.setToolTip('Voltar este perfil ao original do sistema')
        for b in (self.b_mais, self.b_menos, self.b_padrao, self.b_restaurar):
            bot.addWidget(b)
        bot.addStretch()
        esq.addLayout(bot)
        h.addLayout(esq)
        dir_ = QVBoxLayout()
        self.e_nome = QLineEdit(objectName='nome')
        self.e_nome.editingFinished.connect(lambda: self.alterar('Nome', self.e_nome.text().strip() or 'Sem Nome'))
        dir_.addWidget(self.e_nome)
        self.abas = QTabWidget()
        self.abas.addTab(self._aba_texto(), 'Texto')
        self.abas.addTab(self._aba_janela(), 'Janela')
        self.abas.addTab(self._aba_shell(), 'Shell')
        self.abas.addTab(self._aba_avancado(), 'Avançado')
        dir_.addWidget(self.abas, 1)
        h.addLayout(dir_, 1)
        self.b_mais.clicked.connect(self.novo_perfil)
        self.b_menos.clicked.connect(self.apagar_perfil)
        self.b_padrao.clicked.connect(self.tornar_padrao)
        self.b_restaurar.clicked.connect(self.restaurar_perfil)
        return w

    def _aba_texto(self):
        w = QWidget()
        f = QFormLayout(w)
        f.setLabelAlignment(Qt.AlignRight | Qt.AlignVCenter)
        self.c_esquema = QComboBox()
        self.c_esquema.currentIndexChanged.connect(
            lambda: self.alterar('Esquema', self.c_esquema.currentData()) if self.c_esquema.currentData() else None)
        f.addRow('Cores:', self.c_esquema)
        self.l_fonte = QLabel()
        b = QPushButton('Alterar…')
        b.clicked.connect(self.escolher_fonte)
        lin = QHBoxLayout()
        lin.addWidget(self.l_fonte, 1)
        lin.addWidget(b)
        f.addRow('Fonte:', lin)
        self.k_negrito = QCheckBox('Usar cores brilhantes para texto em negrito')
        self.k_negrito.toggled.connect(lambda v: self.alterar('NegritoBrilhante', 'true' if v else 'false'))
        f.addRow('Texto:', self.k_negrito)
        self.g_cursor = QButtonGroup(w)
        v = QVBoxLayout()
        for i, (_, rot) in enumerate(CURSORES):
            r = QRadioButton(rot)
            self.g_cursor.addButton(r, i)
            v.addWidget(r)
        self.g_cursor.idClicked.connect(lambda i: self.alterar('Cursor', CURSORES[i][0]))
        self.k_piscar = QCheckBox('Cursor intermitente')
        self.k_piscar.toggled.connect(lambda v: self.alterar('Piscar', 'true' if v else 'false'))
        v.addWidget(self.k_piscar)
        f.addRow('Cursor:', v)
        return w

    def _aba_janela(self):
        w = QWidget()
        f = QFormLayout(w)
        f.setLabelAlignment(Qt.AlignRight | Qt.AlignVCenter)
        self.s_col = QSpinBox()
        self.s_col.setRange(20, 500)
        self.s_lin = QSpinBox()
        self.s_lin.setRange(5, 300)
        lin = QHBoxLayout()
        lin.addWidget(QLabel('Colunas:'))
        lin.addWidget(self.s_col)
        lin.addSpacing(12)
        lin.addWidget(QLabel('Linhas:'))
        lin.addWidget(self.s_lin)
        lin.addStretch()
        f.addRow('Tamanho da janela:', lin)
        self.s_col.valueChanged.connect(lambda v: self.alterar('Colunas', str(v)))
        self.s_lin.valueChanged.connect(lambda v: self.alterar('Linhas', str(v)))
        self.s_opac = QSlider(Qt.Horizontal)
        self.s_opac.setRange(20, 100)
        self.s_opac.valueChanged.connect(lambda v: self.alterar('Opacidade', str(v)))
        f.addRow('Opacidade do fundo:', self.s_opac)
        return w

    def _aba_shell(self):
        w = QWidget()
        f = QFormLayout(w)
        f.setLabelAlignment(Qt.AlignRight | Qt.AlignVCenter)
        self.c_sair = QComboBox()
        for k, rot in AO_SAIR:
            self.c_sair.addItem(rot, k)
        self.c_sair.currentIndexChanged.connect(lambda: self.alterar('AoSair', self.c_sair.currentData()))
        f.addRow('Ao sair do shell:', self.c_sair)
        return w

    def _aba_avancado(self):
        w = QWidget()
        f = QFormLayout(w)
        f.setLabelAlignment(Qt.AlignRight | Qt.AlignVCenter)
        self.k_sino = QCheckBox('Sino audível (toca o som de alerta)')
        self.k_sino.toggled.connect(lambda v: self.alterar('Sino', 'true' if v else 'false'))
        f.addRow('Sino:', self.k_sino)
        return w

    # ---------- dados na tela
    def recarregar(self, manter=None):
        self._carregando = True
        self.dados = perfis()
        padrao = self.cfg.value('Pomar/PerfilPadrao', 'basico') or 'basico'
        if padrao not in self.dados and self.dados:
            padrao = next(iter(self.dados))
        self.padrao = padrao
        atual = manter or (self.lista.currentItem().data(Qt.UserRole) if self.lista.currentItem() else padrao)
        self.lista.clear()
        for pid, d in self.dados.items():
            it = QListWidgetItem(miniatura(d), d['Nome'] + ('  (Padrão)' if pid == padrao else ''))
            it.setData(Qt.UserRole, pid)
            f = it.font()
            f.setBold(pid == padrao)
            it.setFont(f)
            self.lista.addItem(it)
            if pid == atual:
                self.lista.setCurrentItem(it)
        if not self.lista.currentItem() and self.lista.count():
            self.lista.setCurrentRow(0)
        # Geral
        self.c_inicial.clear()
        for pid, d in self.dados.items():
            self.c_inicial.addItem(d['Nome'], pid)
        ini = self.cfg.value('Pomar/PerfilInicial', '') or padrao
        self.c_inicial.setCurrentIndex(max(0, self.c_inicial.findData(ini)))
        self.c_jan_perfil.setCurrentIndex(1 if self.cfg.value('Pomar/NovasJanelasPerfil', 'padrao') == 'mesmo' else 0)
        self.c_jan_pasta.setCurrentIndex(1 if self.cfg.value('Pomar/NovasJanelasPasta', 'inicio') == 'mesma' else 0)
        self.c_aba_perfil.setCurrentIndex(1 if self.cfg.value('Pomar/NovasAbasPerfil', 'mesmo') == 'mesmo' else 0)
        self.c_aba_pasta.setCurrentIndex(1 if self.cfg.value('Pomar/NovasAbasPasta', 'mesma') == 'mesma' else 0)
        cmd = self.cfg.value('Pomar/Shell', 'login') == 'comando'
        self.r_comando.setChecked(cmd)
        self.r_login.setChecked(not cmd)
        self.e_comando.setText(self.cfg.value('Pomar/Comando', '') or '')
        self.e_comando.setEnabled(cmd)
        self.c_esquema.clear()
        for nome, desc in esquemas().items():
            if not nome.endswith('-escuro'):
                self.c_esquema.addItem(desc, nome)
        self._carregando = False
        self.mostrar_perfil()

    def perfil_atual(self):
        it = self.lista.currentItem()
        return it.data(Qt.UserRole) if it else None

    def mostrar_perfil(self):
        pid = self.perfil_atual()
        d = self.dados.get(pid)
        if not d:
            return
        antes, self._carregando = self._carregando, True     # pode vir de dentro do recarregar()
        self.e_nome.setText(d.get('Nome', pid))
        self.c_esquema.setCurrentIndex(max(0, self.c_esquema.findData(d.get('Esquema', 'basico'))))
        self.l_fonte.setText(f"{d.get('Fonte', 'DejaVu Sans Mono')} {d.get('Tamanho', '10')}")
        self.k_negrito.setChecked(d.get('NegritoBrilhante', 'true') != 'false')
        cur = [k for k, _ in CURSORES].index(d.get('Cursor', 'bloco')) if d.get('Cursor', 'bloco') in \
            [k for k, _ in CURSORES] else 0
        self.g_cursor.button(cur).setChecked(True)
        self.k_piscar.setChecked(d.get('Piscar', 'false') == 'true')
        self.s_col.setValue(int(d.get('Colunas', 80) or 80))
        self.s_lin.setValue(int(d.get('Linhas', 24) or 24))
        self.s_opac.setValue(int(d.get('Opacidade', 100) or 100))
        self.c_sair.setCurrentIndex(max(0, self.c_sair.findData(d.get('AoSair', 'fechar-se-ok'))))
        self.k_sino.setChecked(d.get('Sino', 'true') != 'false')
        self.b_menos.setEnabled(not d['_sistema'] and len(self.dados) > 1)
        self.b_restaurar.setEnabled(d['_sistema'] and d['_usuario'])
        self.b_padrao.setEnabled(pid != self.padrao)
        self._carregando = antes

    def alterar(self, chave, valor):
        """Muda uma chave do perfil selecionado (cópia do usuário) e avisa o Terminal (pelo arquivo)."""
        if self._carregando:
            return
        pid = self.perfil_atual()
        d = self.dados.get(pid)
        if d is None or d.get(chave) == valor:
            return
        d[chave] = valor
        gravar_ini(arquivo_usuario(pid), {k: v for k, v in d.items() if not k.startswith('_')})
        d['_usuario'] = True
        it = self.lista.currentItem()
        if chave in ('Nome', 'Esquema', 'Fonte'):
            it.setIcon(miniatura(d))
            it.setText(d['Nome'] + ('  (Padrão)' if pid == self.padrao else ''))
        self.b_restaurar.setEnabled(d['_sistema'])
        self.mudou.emit()

    def escolher_fonte(self):
        pid = self.perfil_atual()
        d = self.dados.get(pid)
        if not d:
            return
        atual = QFont(d.get('Fonte', 'DejaVu Sans Mono'), int(d.get('Tamanho', 10) or 10))
        f, ok = QFontDialog.getFont(atual, self, 'Fonte do Terminal', QFontDialog.MonospacedFonts)
        if ok:
            self.alterar('Fonte', f.family())
            self.alterar('Tamanho', str(max(6, f.pointSize())))
            self.mostrar_perfil()

    def novo_perfil(self):
        pid = self.perfil_atual()
        base = dict(self.dados.get(pid, {}))
        novo = novo_id(self.dados)
        base = {k: v for k, v in base.items() if not k.startswith('_')}
        base['Nome'] = f"{base.get('Nome', 'Perfil')} 2"
        base['Ordem'] = '90'
        gravar_ini(arquivo_usuario(novo), base)
        self.recarregar(novo)
        self.e_nome.setFocus()
        self.e_nome.selectAll()
        self.mudou.emit()

    def apagar_perfil(self):
        pid = self.perfil_atual()
        d = self.dados.get(pid)
        if not d or d['_sistema']:
            return
        if QMessageBox.question(self, 'Terminal', f'Apagar o perfil “{d["Nome"]}”?',
                                QMessageBox.Yes | QMessageBox.Cancel) != QMessageBox.Yes:
            return
        try:
            os.remove(arquivo_usuario(pid))
        except OSError:
            pass
        if pid == self.padrao:
            self.cfg.setValue('Pomar/PerfilPadrao', 'basico')
            self.cfg.sync()
        self.recarregar('basico')
        self.mudou.emit()

    def restaurar_perfil(self):
        pid = self.perfil_atual()
        try:
            os.remove(arquivo_usuario(pid))
        except OSError:
            pass
        self.recarregar(pid)
        self.mudou.emit()

    def tornar_padrao(self):
        pid = self.perfil_atual()
        if not pid:
            return
        self.cfg.setValue('Pomar/PerfilPadrao', pid)
        self.cfg.sync()
        self.recarregar(pid)
        self.mudou.emit()

    # ---------- janela
    def mostrar(self, i):
        self.paginas.setCurrentIndex(i)
        (self.b_geral if i == 0 else self.b_perfis).setChecked(True)
        self.setWindowTitle('Geral' if i == 0 else 'Perfis')
        self.resize(QSize(560, 400) if i == 0 else QSize(760, 500))

    def _estilo(self):
        esc = escuro()
        barra = '#2c2c2e' if esc else '#ececec'
        linha = '#3a3a3c' if esc else '#d0d0d0'
        sel = '#4a4a4e' if esc else '#dcdcdc'
        texto = '#ebebf0' if esc else '#1d1d1f'
        lista = '#1c1c1e' if esc else '#ffffff'
        self.setStyleSheet(f"""
            QFrame#barra {{ background: {barra}; border-bottom: 1px solid {linha}; }}
            QFrame#barra QToolButton {{ border: none; border-radius: 6px; color: {texto}; font-size: 11px;
                padding-top: 2px; }}
            QFrame#barra QToolButton:checked {{ background: {sel}; color: {AZUL.name()}; }}
            QListWidget#perfis {{ background: {lista}; border: 1px solid {linha}; outline: none; }}
            QListWidget#perfis::item {{ padding: 4px; color: {texto}; }}
            QListWidget#perfis::item:selected {{ background: {AZUL.name()}; color: white; border-radius: 4px; }}
            QPushButton#mini {{ min-height: 20px; padding: 0 8px; }}
            QLineEdit#nome {{ font-size: 14px; font-weight: 600; padding: 3px; }}
        """)
        for b in (self.b_geral, self.b_perfis):
            b.pintar()


def instancia_unica(janela_fn):
    """Uma janela de Ajustes por usuário: a segunda chamada só traz a primeira para a frente."""
    nome = f'macbook-terminal-ajustes-{os.getuid()}'
    s = QLocalSocket()
    s.connectToServer(nome)
    if s.waitForConnected(300):
        s.write(b'mostrar')
        s.waitForBytesWritten(300)
        return None
    QLocalServer.removeServer(nome)
    servidor = QLocalServer()
    servidor.listen(nome)
    j = janela_fn()

    def chegou():
        c = servidor.nextPendingConnection()
        if c:
            c.close()
        j.showNormal()
        j.raise_()
        j.activateWindow()
    servidor.newConnection.connect(chegou)
    j._servidor = servidor
    return j


def main():
    app = QApplication(sys.argv)
    # classe da janela = a do Terminal: na Dock os Ajustes ficam no ícone do Terminal, não num ícone à parte
    app.setApplicationName('macbook-terminal')
    app.setDesktopFileName('macbook-terminal')
    app.setWindowIcon(QIcon.fromTheme('utilities-terminal'))
    j = instancia_unica(Ajustes)
    if j is None:
        return 0
    j.show()
    return app.exec_()


if __name__ == '__main__':
    sys.exit(main())
