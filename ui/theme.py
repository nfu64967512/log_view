"""深色主題:色彩角色、matplotlib rcParams、Qt 樣式表。

色彩角色(全 app 一致,顏色跟著「實體」走而非排序):
  參考軌跡 = 藍、估測軌跡 = 橘、誤差 = 洋紅、誤差(水平)= 紫。

色板取自已驗證的深色類別色階(OKLab CVD ΔE / 對比度皆通過檢查):
  參考↔估測      CVD ΔE 26.8、normal 31.8、對比 ≥ 3:1
  誤差 3D↔水平   CVD ΔE 16.0、normal 19.7、對比 ≥ 3:1
軸向誤差改用單序列 small multiples(標題命名身分),不靠額外類別色。
"""
from __future__ import annotations

# --- 表面與文字(2026-12 改版:石板藍,docs/superpowers/specs/2026-12-02-app-redesign-design.md) ---
SURFACE = "#141C2E"      # 圖表底
PLANE = "#0F172A"        # 頁面底
PANEL = "#1B2336"        # 控制面板底
CARD = "#1B2336"         # 小工具卡片底
INSET = "#141C2E"        # 卡片內嵌區(數字磚、圖表底)
NAV = "#0B1120"          # 左側導覽欄
INK = "#F8FAFC"
INK_2 = "#CBD5E1"
MUTED = "#94A3B8"
GRID = "#1E293B"
BASELINE = "#273248"
BORDER = "#334155"
ACCENT = "#60A5FA"       # 互動元件(選取、焦點框)
PRIMARY = "#2563EB"      # 每頁唯一的主要按鈕

# --- 序列 ---
C_REF = "#60A5FA"        # 參考軌跡 / 目標(實線)
C_EST = "#FB923C"        # 估測軌跡 / 實際(虛線)
C_ERR = "#d55181"        # 誤差(3D / 軸向 / 分佈)
C_ERR2 = "#9085e9"       # 誤差(水平)
C_MISSION = "#00d1ff"    # 預定航線(任務航點;虛線 + 編號,和實際航跡靠線型區分)

# 連續量值色階(誤差大小):單一藍色相 600→100 步階,深色底上「暗=小、亮=大」,
# 最暗端仍有 2.15:1 對比,亮度單調遞增,色相跨度 3.7°。
SEQ_RAMP = ["#184f95", "#256abf", "#2a78d6", "#3987e5",
            "#5598e7", "#86b6ef", "#b7d3f6", "#cde2fb"]

# --- 狀態(保留色,永遠配文字標籤,不當序列色) ---
S_GOOD = "#0ca30c"
S_WARN = "#FBBF24"
S_SERIOUS = "#ec835a"
S_CRIT = "#F87171"

# --- 飛行模式(類別色,地圖航跡 / 圖表背景色帶 / 時間軸共用) ---
# 避開參考藍、估測橘、誤差洋紅,讓「模式」與「序列身分」不會混淆;
# 模式色永遠伴隨模式名稱(圖例、色帶標籤),不單靠顏色辨識。
MODE_COLORS = {
    "STABILIZE": "#a3a3a0", "MANUAL": "#a3a3a0", "QSTABILIZE": "#a3a3a0",
    "ACRO": "#ff8fb1", "QACRO": "#ff8fb1",
    "ALT_HOLD": "#5fc6e8", "QHOVER": "#5fc6e8", "FBWA": "#5fc6e8",
    "LOITER": "#2fb5a3", "QLOITER": "#2fb5a3", "POSHOLD": "#9ccc65", "FBWB": "#9ccc65",
    "AUTO": "#f2c94c", "GUIDED": "#7bd389", "CIRCLE": "#c9a66b", "CRUISE": "#c9a66b",
    "RTL": "#b28dff", "QRTL": "#b28dff", "SMART_RTL": "#8e7cc3",
    "LAND": "#e05d5d", "QLAND": "#e05d5d", "BRAKE": "#d4d46a", "TAKEOFF": "#d4d46a",
}
_MODE_FALLBACK = ["#6fd3c1", "#e6a3ff", "#c2e07a", "#ffd18c", "#8fb8ff",
                  "#ff9e9e", "#b5d6a7", "#d9c3ff"]


def mode_color(name: str | None) -> str:
    """飛行模式 → 固定顏色(未列名的模式依名稱雜湊取備用色,跨執行一致)。"""
    if not name:
        return MUTED
    key = name.upper()
    if key in MODE_COLORS:
        return MODE_COLORS[key]
    import zlib
    return _MODE_FALLBACK[zlib.crc32(key.encode()) % len(_MODE_FALLBACK)]


FONT_STACK = ["Microsoft JhengHei UI", "Microsoft JhengHei",
              "Segoe UI", "DejaVu Sans", "sans-serif"]


def apply_mpl(plt) -> None:
    plt.rcParams.update({
        "figure.facecolor": SURFACE,
        "axes.facecolor": SURFACE,
        "savefig.facecolor": SURFACE,
        "axes.edgecolor": BASELINE,
        "axes.labelcolor": INK_2,
        "axes.titlecolor": INK,
        "axes.titlesize": 10.5,
        "axes.titleweight": "bold",
        "axes.labelsize": 9,
        "axes.grid": True,
        "axes.axisbelow": True,
        "grid.color": GRID,
        "grid.linewidth": 0.8,
        "xtick.color": MUTED,
        "ytick.color": MUTED,
        "xtick.labelsize": 8.5,
        "ytick.labelsize": 8.5,
        "text.color": INK_2,
        "legend.frameon": False,
        "legend.fontsize": 9,
        "legend.labelcolor": INK_2,
        "lines.linewidth": 2.0,
        "font.family": "sans-serif",
        "font.sans-serif": FONT_STACK,
        "axes.unicode_minus": False,
        "figure.autolayout": False,
    })


QSS = f"""
QWidget {{
    background: {PLANE};
    color: {INK_2};
    font-family: "Microsoft JhengHei UI", "Segoe UI", sans-serif;
    font-size: 10pt;
}}
QMainWindow, QDialog {{ background: {PLANE}; }}
QFrame#Card {{
    background: {PANEL};
    border: 1px solid {BORDER};
    border-radius: 8px;
}}
QFrame#Card QLabel, QFrame#Card QCheckBox {{ background: transparent; }}
QLabel#SectionTitle {{
    color: {INK};
    font-weight: 600;
    font-size: 10.5pt;
    padding: 2px 0 4px 0;
}}
QLabel#Hint {{ color: {MUTED}; font-size: 9pt; }}
QLabel#StatBig {{ color: {INK}; font-size: 21pt; font-weight: 600; }}
QLabel#StatUnit {{ color: {MUTED}; font-size: 9pt; }}
QLabel#StatLabel {{ color: {INK_2}; font-size: 9pt; }}

QPushButton {{
    background: #1B2336;
    border: 1px solid {BORDER};
    border-radius: 6px;
    padding: 6px 12px;
    color: {INK};
}}
QPushButton:hover:!disabled {{ background: #273248; border-color: #475569; }}
QPushButton:pressed:!disabled {{ background: #141C2E; }}
QPushButton:checked {{ background: #1E3A5F; border-color: {ACCENT}; color: {INK}; }}
QPushButton:disabled {{ color: #64748B; background: #141C2E; border-color: #1E293B; }}
QPushButton#Primary {{
    background: {PRIMARY}; border-color: {PRIMARY}; color: #ffffff; font-weight: 600;
}}
QPushButton#Primary:hover:!disabled {{ background: #1D4ED8; border-color: #1D4ED8; }}
QPushButton#Primary:disabled {{ background: #1E293B; border-color: #1E293B; color: #64748B; }}

QComboBox, QLineEdit, QDoubleSpinBox, QSpinBox {{
    background: #141C2E;
    border: 1px solid {BORDER};
    border-radius: 6px;
    padding: 5px 8px;
    color: {INK};
    selection-background-color: {PRIMARY};
}}
QComboBox:hover, QDoubleSpinBox:hover {{ border-color: #475569; }}
QComboBox::drop-down {{ border: none; width: 20px; }}
QComboBox QAbstractItemView {{
    background: #141C2E; border: 1px solid {BORDER};
    selection-background-color: {PRIMARY}; color: {INK}; outline: none;
}}
QDoubleSpinBox::up-button, QDoubleSpinBox::down-button,
QSpinBox::up-button, QSpinBox::down-button {{ width: 16px; background: #273248; border: none; }}

QTabWidget::pane {{ border: 1px solid {BORDER}; border-radius: 8px; background: {SURFACE}; top: -1px; }}
QTabBar::tab {{
    background: transparent; color: {MUTED};
    padding: 7px 15px; margin-right: 2px;
    border: 1px solid transparent; border-bottom: none;
    border-top-left-radius: 7px; border-top-right-radius: 7px;
}}
QTabBar::tab:selected {{ background: {SURFACE}; color: {INK};
                         border-color: {BORDER}; font-weight: 600; }}
QTabBar::tab:hover:!selected {{ color: {INK_2}; }}

QTableWidget {{
    background: {SURFACE}; alternate-background-color: #172033;
    gridline-color: {GRID}; border: none; color: {INK_2};
    selection-background-color: #1E3A5F; selection-color: {INK};
}}
QHeaderView::section {{
    background: #141C2E; color: {INK}; border: none;
    border-bottom: 1px solid {BORDER}; padding: 6px; font-weight: 600;
}}
QTableWidget::item {{ padding: 4px 6px; }}

QTextEdit {{
    background: {SURFACE}; border: 1px solid {BORDER}; border-radius: 6px;
    color: {INK_2}; font-family: Consolas, "Courier New", monospace; font-size: 9.5pt;
}}
QSlider::groove:horizontal {{ height: 4px; background: {BASELINE}; border-radius: 2px; }}
QSlider::handle:horizontal {{
    background: {C_REF}; width: 14px; height: 14px;
    margin: -5px 0; border-radius: 7px;
}}
QSlider::sub-page:horizontal {{ background: #1D4ED8; border-radius: 2px; }}
QProgressBar {{
    background: #141C2E; border: 1px solid {BORDER}; border-radius: 6px;
    text-align: center; color: {INK}; height: 18px;
}}
QProgressBar::chunk {{ background: {C_REF}; border-radius: 5px; }}
QStatusBar {{ background: {PANEL}; color: {MUTED}; border-top: 1px solid {BORDER}; }}
QToolTip {{
    background: #141C2E; color: {INK};
    border: 1px solid {BORDER}; padding: 5px; border-radius: 4px;
}}
QScrollBar:vertical {{ background: transparent; width: 10px; margin: 0; }}
QScrollBar::handle:vertical {{ background: #334155; border-radius: 5px; min-height: 24px; }}
QScrollBar::handle:vertical:hover {{ background: #475569; }}
QScrollBar::add-line, QScrollBar::sub-line {{ height: 0; width: 0; }}
QScrollBar:horizontal {{ background: transparent; height: 10px; }}
QScrollBar::handle:horizontal {{ background: #334155; border-radius: 5px; min-width: 24px; }}
QCheckBox::indicator {{
    width: 15px; height: 15px; border-radius: 4px;
    border: 1px solid {BORDER}; background: #141C2E;
}}
QCheckBox::indicator:checked {{ background: {C_REF}; border-color: {C_REF}; }}
QSplitter::handle {{ background: {BORDER}; }}
QMenuBar {{ background: {PANEL}; color: {INK_2}; }}
QMenuBar::item:selected {{ background: #273248; }}
QMenu {{ background: #141C2E; border: 1px solid {BORDER}; color: {INK_2}; }}
QMenu::item:selected {{ background: {PRIMARY}; color: #ffffff; }}
"""

# --- 播放面板(ui/timeline.py);全部限定在 #Playback 內,不影響 matplotlib 工具列 ---
QSS += f"""
QWidget#Playback {{
    background: {PANEL};
    border: 1px solid {BORDER};
    border-radius: 8px;
}}
QWidget#Playback QLabel, QWidget#Playback QCheckBox {{ background: transparent; }}
QWidget#Playback QToolButton {{
    background: #1B2336; border: 1px solid {BORDER}; border-radius: 6px; padding: 0;
}}
QWidget#Playback QToolButton:hover:!disabled {{ background: #273248; border-color: #475569; }}
QWidget#Playback QToolButton:pressed:!disabled {{ background: #141C2E; }}
QWidget#Playback QToolButton:disabled {{ background: #141C2E; border-color: #1E293B; }}
QWidget#Playback QToolButton#PlayButton {{ background: {C_REF}; border-color: {C_REF}; }}
QWidget#Playback QToolButton#PlayButton:hover:!disabled {{ background: #1D4ED8; border-color: #1D4ED8; }}
QWidget#Playback QToolButton#PlayButton:disabled {{ background: #1E293B; border-color: #1E293B; }}
QWidget#Playback QPushButton {{ padding: 4px 10px; }}
QWidget#Playback QComboBox {{ padding: 3px 8px; }}
QWidget#Playback QComboBox:disabled {{ color: #64748B; background: #141C2E; border-color: #1E293B; }}
QWidget#Playback QCheckBox:disabled {{ color: #64748B; }}
QWidget#Playback QCheckBox::indicator:checked:disabled {{ background: #1E293B; border-color: #1E293B; }}
QWidget#Playback QLabel:disabled {{ color: #64748B; }}
QWidget#Playback QFrame#PlaySep {{ background: {BORDER}; border: none; }}
QLabel#PlayTime {{
    color: {INK}; font-family: Consolas, "Cascadia Mono", monospace; font-size: 10pt;
}}
QLabel#PlayReadout {{ color: {INK_2}; }}
"""

# --- 改版外殼(ui/shell.py)與小工具板(ui/board.py) ---
QSS += f"""
QWidget#NavColumn {{ background: {NAV}; }}
QWidget#NavColumn QLabel {{ background: transparent; }}
QLabel#NavGroup {{ color: {MUTED}; font-size: 9pt; font-weight: 600; padding: 12px 10px 4px 10px; }}
QPushButton#NavItem {{
    background: transparent; border: none; border-radius: 8px;
    color: {INK_2}; text-align: left; padding: 0 10px; min-height: 40px;
}}
QPushButton#NavItem:hover {{ background: {CARD}; color: {INK}; }}
QPushButton#NavItem:checked {{ background: #1E3A5F; color: {INK}; font-weight: 600; }}
QFrame#LogCard {{ background: {INSET}; border: 1px solid #1E293B; border-radius: 10px; }}
QFrame#LogCard QLabel {{ background: transparent; }}
QLabel#LogName {{ color: {INK}; font-family: Consolas, "Cascadia Mono", monospace; font-size: 10pt; }}
QLabel#LogDetail, QLabel#LogWindow {{ color: {MUTED}; font-size: 9pt; }}
QFrame#BoardCard {{ background: {CARD}; border: 1px solid transparent; border-radius: 12px; }}
QFrame#BoardCard[edit="true"] {{ border: 1px dashed {ACCENT}; background: #18233A; }}
QFrame#BoardCard QLabel, QFrame#BoardCard QCheckBox {{ background: transparent; }}
QLabel#CardTitle {{ color: {MUTED}; font-size: 9.5pt; font-weight: 600; }}
QLabel#CardHeadline {{ color: {INK}; font-size: 15pt; font-weight: 700; }}
QLabel#StatusChip {{ border-radius: 11px; padding: 2px 10px; font-size: 9pt; color: {INK_2}; background: {INSET}; }}
QLabel#StatusChip[level="warn"] {{ color: {S_WARN}; background: #2A220C; }}
QLabel#StatusChip[level="crit"] {{ color: {S_CRIT}; background: #2A1414; }}
QLabel#StatusChip[level="ok"], QLabel#StatusChip[level="out"] {{ color: {INK_2}; background: {INSET}; }}
QToolButton#CardTool {{
    background: {INSET}; border: 1px solid {BORDER}; border-radius: 6px; color: {INK_2};
    min-width: 32px; min-height: 32px;
}}
QToolButton#CardTool:hover {{ background: {BASELINE}; color: {INK}; }}
QWidget#BoardTray {{ background: #0F1D3A; border: 1px dashed {ACCENT}; border-radius: 12px; }}
QWidget#BoardTray QCheckBox, QWidget#BoardTray QLabel {{ background: transparent; }}
QLabel#BoardEmpty {{ color: {MUTED}; font-size: 11pt; padding: 40px; }}
"""
