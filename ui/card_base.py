"""16:9 摘要圖卡的通用繪圖原語(純 matplotlib,**不 import Qt**):PID 摘要卡(``ui/pid_card.py``)用它,GUI 的『摘要』頁與 CLI ``pid card --png`` 共用。

這些原語是從 ``ui/crash_card.py`` **複製**來的(不是匯入:``crash_card`` 匯入 ``core.crash.engine``,而失事卡的 405 項測試釘住它的行為,本階段不重構;
去重留給 Stage 13)。複製的內容與來源行號(``ui/crash_card.py``):

* 尺寸 / 版面 / 顏色常數 ``W`` ``H`` ``PX_PER_PT`` ``FONT_FLOOR_PT`` ``BODY_TOP`` ``BODY_BOT``(:35-58)與 ``BG`` … ``DARK_TXT``(:64-74),全部取自 ``ui.theme``;
* 模組層工具 ``fonts`` / ``rc`` / ``num`` / ``tw`` / ``clip``(:130-165)、``drawn_texts`` / ``count_chars``(:621-641)、``pack`` / ``wrap2`` / ``spread``(:1731-1770);
  公開的名字去掉了底線;
* ``CardBase`` = ``_Card.__init__`` 的通用部分(:646-662:等比縮放 ``k``、置中的 ``rect``、需要時掛上 Agg 畫布、整張卡的座標軸 ``cv``)加上
  ``fs`` / ``dpt`` / ``_px`` / ``text`` / ``box`` / ``chip`` / ``panel`` / ``sub_ax`` / ``_ax_px``(:668-734)、``icon``(:737-790,**另加** ``cross``(✗)與 ``square``(■)兩種)、
  ``_style``(:1122-1128)、``header``(:802-811 的幾何;圖示改成由呼叫端畫)、``footer``(:813-828 的幾何;左右字串由呼叫端給);
* ``hatch`` = ``ui/pid/charts.py`` 的 ``hatch_box``(:63-75,證據不足:斜線 + 原因),連同 ``wrap_text`` / ``_fit``(:40-60);字級經 ``fs`` 套字級下限。

版面以 1600×900「設計像素」描述(y 向上);字級以 pt 指定,依卡片寬度 / 16 in 等比縮放(``fs``),縮小時小字不低於 ``FONT_FLOOR_PT``。
"""
from __future__ import annotations

import math
from types import SimpleNamespace

from matplotlib import patches as mp
from matplotlib.lines import Line2D
from matplotlib.text import Text

from . import theme

__all__ = [
    "AMBER", "BG", "BODY_BOT", "BODY_TOP", "CardBase", "DARK_TXT", "FONT_FLOOR_PT", "GREEN", "H", "INK", "INK2", "LINE", "MUTED", "ORANGE",
    "PANEL", "PX_PER_PT", "RED", "TILE", "W", "clip", "count_chars", "drawn_texts", "fonts", "num", "pack", "rc", "spread", "tw", "wrap2",
    "wrap_text",
]

# ---------------------------------------------------------------- 尺寸 / 版面(設計像素,y 向上)
W, H = 1600.0, 900.0              # 設計像素(16:9)
PX_PER_PT = 100.0 / 72.0          # 設計像素 / pt(與實際 dpi 無關)
FONT_FLOOR_PT = 7.5               # 卡片縮小(UI 小視窗)時字級的下限(實際 pt;100 dpi ≈ 10 px);設計字級本身不放大
BODY_TOP, BODY_BOT = 748.0, 64.0

# ---------------------------------------------------------------- 顏色(全部取自 ui.theme)
BG = theme.SURFACE
PANEL = theme.PANEL
LINE = theme.BORDER
INK, INK2, MUTED = theme.INK, theme.INK_2, theme.MUTED
RED, AMBER, ORANGE, GREEN = theme.S_CRIT, theme.S_WARN, theme.S_SERIOUS, theme.S_GOOD
TILE = "#2a2a28"
DARK_TXT = "#111111"


# ================================================================ 小工具
_FONTS: list[str] | None = None


def fonts() -> list[str]:
    """theme.FONT_STACK 中實際裝了的字型 + DejaVu Sans。明確清單(不是泛稱 'sans-serif')matplotlib 才會逐字退回:
    正黑體沒有 ≤ ≥,由 DejaVu 補;FontProperties 建立時就記下,存檔 / 重繪在 rc_context 之外也不會掉字。"""
    global _FONTS
    if _FONTS is None:
        from matplotlib import font_manager
        have = {f.name for f in font_manager.fontManager.ttflist}
        _FONTS = list(dict.fromkeys([n for n in theme.FONT_STACK if n in have] + ["DejaVu Sans"]))
    return _FONTS


def rc() -> dict:
    """卡片繪製用的 rcParams(``theme.apply_mpl`` 的設定 + 不畫格線、卡片底色、明確字型清單、ASCII 負號)。"""
    cap = SimpleNamespace(rcParams={})
    theme.apply_mpl(cap)
    out = dict(cap.rcParams)
    out.update({"axes.grid": False, "figure.facecolor": BG, "savefig.facecolor": BG, "font.family": fonts(),
                "axes.unicode_minus": False})
    return out


def num(v):
    """有限的浮點數;不是數字或不是有限值 → None。"""
    try:
        x = float(v)
    except (TypeError, ValueError):
        return None
    return x if math.isfinite(x) else None


def tw(s: str, size: float) -> float:
    """文字寬度估計(設計像素;量不到 renderer 時用):CJK 1 em、窄標點 0.3、其他 0.58 em。"""
    em = sum(1.0 if ord(c) >= 0x2E80 else (0.3 if c in " ·.,:;|/" else 0.58) for c in s)
    return em * size * PX_PER_PT


def clip(s: str, n: int) -> str:
    return s if len(s) <= n else s[:n - 1] + "…"


def wrap_text(text: str, max_units: float) -> str:
    """依寬度折行(CJK 字元算 1、半形算 0.55 個單位);matplotlib 的 ``wrap=True`` 以整張圖為準,會超出小子圖,所以自己折。"""
    out: list[str] = []
    for para in text.split("\n"):
        line, w = "", 0.0
        for ch in para:
            cw = 1.0 if ord(ch) > 0x2E7F else 0.55
            if w + cw > max_units and line:
                out.append(line)
                line, w = "", 0.0
            line += ch
            w += cw
        out.append(line)
    return "\n".join(out)


def _fit(ax, text: str, size: float) -> str:
    """把 ``text`` 折到放得進 ``ax`` 的寬度(用圖面目前的像素大小估;字寬以 ``size`` pt 換算)。"""
    fig = ax.figure
    w_px = ax.get_position().width * fig.get_figwidth() * fig.dpi
    return wrap_text(text, max(4.0, (w_px - 26.0) / (size * fig.dpi / 72.0)))


# ================================================================ 文字統計(測試 / 預算用)
def drawn_texts(fig) -> list[Text]:
    """實際畫在圖上的文字(不含關掉的座標軸刻度、空字串)。呼叫前請先 fig.canvas.draw()。"""
    hidden = set()
    for ax in fig.axes:
        if not ax.axison:
            for t in (ax.get_xticklabels() + ax.get_yticklabels()
                      + [ax.xaxis.label, ax.yaxis.label, ax.xaxis.get_offset_text(), ax.yaxis.get_offset_text()]):
                hidden.add(id(t))
    out = []
    for t in fig.findobj(Text):
        if id(t) in hidden or not t.get_visible() or not t.get_text().strip():
            continue
        if t.axes is not None and not t.axes.get_visible():
            continue
        out.append(t)
    return out


def count_chars(fig) -> int:
    """畫面文字的非空白字元數(文字預算的單位)。"""
    return sum(sum(1 for c in t.get_text() if not c.isspace()) for t in drawn_texts(fig))


# ================================================================ 一維排版
def pack(items: list[tuple[float, float]], gap: float, lo: float, hi: float) -> list[float]:
    """一列寬度不同的標籤 [(想要的中心, 半寬)](已依中心排序)→ 中心位置:不重疊(間距 ≥ gap)、夾在 [lo, hi]。"""
    pos: list[list[float]] = []
    for c, h in items:
        p = max(c, lo + h)
        if pos:
            p = max(p, pos[-1][0] + pos[-1][1] + gap + h)
        pos.append([p, h])
    if pos and pos[-1][0] + pos[-1][1] > hi:            # 右邊超出:由右往左推回
        pos[-1][0] = hi - pos[-1][1]
        for i in range(len(pos) - 2, -1, -1):
            pos[i][0] = min(pos[i][0], pos[i + 1][0] - pos[i + 1][1] - gap - pos[i][1])
    return [p for p, _ in pos]


def wrap2(s: str) -> tuple[str, str] | None:
    """一行副標折成兩行:優先在最後一個「 · 」,其次最後一個空白;折不了 → None。"""
    for sep in (" · ", " "):
        i = s.rfind(sep)
        if 0 < i < len(s) - len(sep):
            return s[:i].strip(), s[i + len(sep):].strip()
    return None


def spread(want: list[float], gap: float, lo: float, hi: float) -> list[float]:
    """一維標籤排開:保持順序、間距 ≥ gap,整組盡量對齊原位置,夾在 [lo, hi]。"""
    if not want:
        return []
    pos: list[float] = []
    for x in want:
        pos.append(x if not pos else max(x, pos[-1] + gap))
    shift = (sum(want) - sum(pos)) / len(pos)
    pos = [p + shift for p in pos]
    for i in range(len(pos)):
        pos[i] = max(pos[i], lo if i == 0 else pos[i - 1] + gap)
    if pos[-1] > hi:
        pos[-1] = hi
        for i in range(len(pos) - 2, -1, -1):
            pos[i] = min(pos[i], pos[i + 1] - gap)
    return pos


# ================================================================ 卡片
class CardBase:
    """一張 16:9 卡片的畫布與繪圖原語。``fig`` 任意大小:非 16:9 時置中留邊、字級依 ``k = min(寬 / 16 in, 高 / 9 in)`` 等比縮放。
    沒有 renderer 的畫布(裸 ``Figure``)會掛上 ``FigureCanvasAgg``;``cv`` 是整張卡的座標軸(設計像素,關掉刻度)。"""

    def __init__(self, fig):
        self.fig = fig
        fw, fh = fig.get_figwidth(), fig.get_figheight()
        self.k = min(fw / 16.0, fh / 9.0)
        cw, ch = 16.0 * self.k / fw, 9.0 * self.k / fh
        self.rect = ((1.0 - cw) / 2.0, (1.0 - ch) / 2.0, cw, ch)
        fig.set_facecolor(BG)
        if not hasattr(fig.canvas, "get_renderer"):
            from matplotlib.backends.backend_agg import FigureCanvasAgg
            FigureCanvasAgg(fig)
        cv = fig.add_axes(self.rect, zorder=0)
        cv.set_xlim(0, W)
        cv.set_ylim(0, H)
        cv.axis("off")
        cv.set_facecolor(BG)
        cv.set_navigate(False)
        self.cv = cv

    # ---------------------------------------------------------------- 基本繪圖
    def fs(self, pt: float, floor: bool = True) -> float:
        """設計字級(pt)→ 實際字級。卡片縮小時小字不低於 FONT_FLOOR_PT(但不超過設計字級本身),
        UI 小視窗(k≈0.55)的頁尾 / 刻度才讀得到;1600×900(k = 1)不受影響。floor=False:跟著圖形等比縮放的字(圖示裡的字)。"""
        v = pt * self.k
        return max(v, min(pt, FONT_FLOOR_PT)) if floor else v

    def dpt(self, pt: float) -> float:
        """實際畫出來的字級換回設計 pt(估字寬 / 排版間距用;有字級下限時會比 pt 大)。"""
        return self.fs(pt) / self.k

    def _px(self, t) -> float:
        """文字寬度(設計像素):用 renderer 量,量不到用估計。"""
        try:
            r = self.fig.canvas.get_renderer()
            bb = t.get_window_extent(renderer=r)
            return bb.width * W / (self.rect[2] * self.fig.bbox.width)
        except Exception:  # noqa: BLE001
            return tw(t.get_text(), t.get_fontsize() / self.k)

    def text(self, x, y, s, size=12.0, color=INK, weight="normal", ha="left", va="center", ax=None, gid=None,
             floor=True, **kw):
        ax = ax or self.cv
        kw.setdefault("zorder", 6)
        t = ax.text(x, y, s, fontsize=self.fs(size, floor), color=color, fontweight=weight, ha=ha, va=va, **kw)
        if gid:
            t.set_gid(gid)
        return t

    def box(self, x, y, w, h, fc=PANEL, ec=LINE, lw=1.0, r=10.0, z=1.0, alpha=1.0, ls="-", hatch=None, gid=None):
        p = mp.FancyBboxPatch((x, y), w, h, boxstyle=mp.BoxStyle("Round", pad=0, rounding_size=r), fc=fc, ec=ec,
                              lw=lw * self.k, zorder=z, alpha=alpha, ls=ls, hatch=hatch)
        if gid:
            p.set_gid(gid)
        self.cv.add_patch(p)
        return p

    def chip(self, x, y, s, fg=INK2, bg="#2e2e2b", ec=None, size=11.5, weight="normal", icon=None, h=30.0,
             ha="left", gid=None) -> float:
        """圓角標籤;回傳另一端的 x(ha=left → 右端,ha=right → 左端)。``icon`` 是 ``icon()`` 的種類(畫在字的左邊,顏色同字)。"""
        pad, ic = 12.0, (20.0 if icon else 0.0)
        t = self.text(x + pad + ic, y, s, size=size, color=fg, weight=weight, zorder=5, gid=gid)
        w = self._px(t) + 2 * pad + ic
        x0 = x if ha == "left" else x - w
        if ha != "left":
            t.set_x(x0 + pad + ic)
        self.box(x0, y - h / 2, w, h, fc=bg, ec=ec or bg, r=h / 2, z=4)
        if icon:
            self.icon(x0 + pad + 7, y, icon, r=8, color=fg, gid=f"{gid}:icon:{icon}" if gid else None)
        return x0 + w if ha == "left" else x0

    def panel(self, x, y, w, h, title=None, right=None, gid=None, title_gid=None):
        """圓角面板;``title`` 在左上(13 pt 粗體)、``right`` 在右上(10.5 pt 淡色)。``title_gid``:標題文字的 gid(測試用)。"""
        self.box(x, y, w, h, fc=PANEL, ec=LINE, r=12, z=1, gid=gid)
        t = None
        if title:
            t = self.text(x + 20, y + h - 26, title, size=13, color=INK2, weight="bold", gid=title_gid)
        if right:
            self.text(x + w - 20, y + h - 26, right, size=10.5, color=MUTED, ha="right")
        return t

    def sub_ax(self, x, y, w, h):
        """卡片上一塊設計像素矩形的子座標軸(在 ``cv`` 之上,透明底)。"""
        rx, ry, rw, rh = self.rect
        ax = self.fig.add_axes((rx + x / W * rw, ry + y / H * rh, w / W * rw, h / H * rh), zorder=2)
        ax.set_facecolor("none")
        return ax

    def _ax_px(self, ax) -> tuple[float, float]:
        pos = ax.get_position()
        return pos.width / self.rect[2] * W, pos.height / self.rect[3] * H

    # ---------------------------------------------------------------- 圖示(全部用圖形畫,不靠字型)
    def icon(self, cx, cy, kind, r=14.0, color=MUTED, z=7.0, gid=None):
        cv = self.cv
        lw = 2.2 * self.k * max(0.6, r / 14.0)
        first = None

        def add(p):
            nonlocal first
            p.set_zorder(z)
            cv.add_patch(p)
            if first is None:
                first = p
            return p

        def line(xs, ys, c, w=lw):
            cv.add_line(Line2D(xs, ys, color=c, lw=w, solid_capstyle="round", solid_joinstyle="round", zorder=z + 0.1))

        if kind == "bang":                                        # 實心圓 + 驚嘆號
            add(mp.Circle((cx, cy), r, fc=color, ec=color))
            line([cx, cx], [cy - r * 0.08, cy + r * 0.48], "white", lw * 1.3)
            add(mp.Circle((cx, cy - r * 0.42), r * 0.12, fc="white", ec="none")).set_zorder(z + 0.1)
        elif kind == "check_solid":                               # 實心圓 + 白勾
            add(mp.Circle((cx, cy), r, fc=color, ec=color))
            line([cx - r * 0.45, cx - r * 0.1, cx + r * 0.5], [cy, cy - r * 0.36, cy + r * 0.38], "white", lw * 1.5)
        elif kind == "check":                                     # 勾(顏色由呼叫端決定;PID 卡用中性色,不是『健康』)
            add(mp.Circle((cx, cy), r, fc=color, ec="none", alpha=0.20))
            add(mp.Circle((cx, cy), r, fc="none", ec=color, lw=lw * 0.8))
            line([cx - r * 0.45, cx - r * 0.1, cx + r * 0.5], [cy, cy - r * 0.38, cy + r * 0.4], color, lw * 1.2)
        elif kind == "half":                                      # 半實心
            add(mp.Circle((cx, cy), r, fc="none", ec=color, lw=lw))
            add(mp.Wedge((cx, cy), r, 90, 270, fc=color, ec="none"))
        elif kind == "q":                                         # 候選 / 無法確定
            add(mp.Circle((cx, cy), r, fc="none", ec=color, lw=lw))
            self.text(cx, cy - r * 0.04, "?", size=r * 0.95 / PX_PER_PT, color=color, weight="bold", ha="center",
                      zorder=z + 0.2, floor=False, gid="icon_glyph")
        elif kind == "minor":                                     # 中性的 ●(圓 + 中心點)
            add(mp.Circle((cx, cy), r, fc="none", ec=color, lw=lw * 0.8))
            add(mp.Circle((cx, cy), r * 0.28, fc=color, ec="none"))
        elif kind == "warn":                                      # 需注意:三角形 + 驚嘆號
            add(mp.Polygon([(cx - r, cy - r * 0.8), (cx + r, cy - r * 0.8), (cx, cy + r * 0.95)], closed=True,
                           fc=color, ec=color, joinstyle="round", lw=lw * 0.5))
            line([cx, cx], [cy - r * 0.1, cy + r * 0.42], DARK_TXT, lw * 1.0)
            add(mp.Circle((cx, cy - r * 0.45), r * 0.11, fc=DARK_TXT, ec="none")).set_zorder(z + 0.1)
        elif kind == "info":                                      # 提醒:圓 + i
            add(mp.Circle((cx, cy), r, fc=color, ec=color))
            line([cx, cx], [cy - r * 0.5, cy + r * 0.12], DARK_TXT, lw * 1.0)
            add(mp.Circle((cx, cy + r * 0.45), r * 0.12, fc=DARK_TXT, ec="none")).set_zorder(z + 0.1)
        elif kind == "dash_solid":                                # 實心圓 + 橫線
            add(mp.Circle((cx, cy), r, fc=color, ec=color))
            line([cx - r * 0.45, cx + r * 0.45], [cy, cy], DARK_TXT, lw * 1.5)
        elif kind == "cross":                                     # ✗ 分析失敗:圓 + 叉(新增;失事卡沒有)
            add(mp.Circle((cx, cy), r, fc="none", ec=color, lw=lw * 0.8))
            d = r * 0.42
            line([cx - d, cx + d], [cy - d, cy + d], color, lw * 1.2)
            line([cx - d, cx + d], [cy + d, cy - d], color, lw * 1.2)
        elif kind == "square":                                    # ■ 明顯問題:實心方塊(新增;形狀與 ▲ 不同,不靠顏色區分)
            s = r * 0.8
            add(mp.FancyBboxPatch((cx - s, cy - s), 2 * s, 2 * s, boxstyle=mp.BoxStyle("Round", pad=0, rounding_size=r * 0.15),
                                  fc=color, ec=color, lw=lw * 0.5))
        else:                                                     # dash:不適用 / 無證據(虛線圓 + 橫線,不是 ✓)
            add(mp.Circle((cx, cy), r, fc="none", ec=color, lw=lw * 0.8, ls=(0, (2, 2))))
            line([cx - r * 0.45, cx + r * 0.45], [cy, cy], color)
        if gid and first is not None:
            first.set_gid(gid)

    def _style(self, ax):
        for s in ("top", "right"):
            ax.spines[s].set_visible(False)
        for s in ("left", "bottom"):
            ax.spines[s].set_color(theme.BASELINE)
        ax.tick_params(colors=MUTED, labelsize=self.fs(10.5), length=0, pad=6 * self.k, labelfontfamily=fonts())
        ax.set_facecolor("none")

    # ---------------------------------------------------------------- 證據不足的子圖
    def hatch(self, ax, text: str, size: float = 9.0):
        """整個子圖畫斜線,中間寫原因(折行到放得進子圖;字級經 ``fs``)。刻度與座標軸全部關掉(沒有座標,就不會被讀成數字)。回傳文字物件。"""
        fsz = self.fs(size)
        text = _fit(ax, text, fsz)
        ax.set_xticks([])
        ax.set_yticks([])
        ax.grid(False)
        ax.set_facecolor(theme.SURFACE)
        for sp in ax.spines.values():
            sp.set_visible(True)
            sp.set_color(theme.BASELINE)
        ax.add_patch(mp.Rectangle((0, 0), 1, 1, transform=ax.transAxes, facecolor="none", edgecolor=theme.BASELINE, hatch="////", linewidth=0,
                                  zorder=1))
        return ax.text(0.5, 0.5, text, transform=ax.transAxes, ha="center", va="center", color=theme.INK_2, fontsize=fsz, zorder=5,
                       bbox=dict(boxstyle="round,pad=0.45", fc=theme.SURFACE, ec=theme.BORDER, alpha=0.96))

    # ---------------------------------------------------------------- 頁首 / 頁尾
    def header(self, color: str, icon_draw, head: str, chips: list[dict], size: float = 30.0) -> float:
        """頁首:左緣色條(``color``)、圖示(``icon_draw(cx, cy, r)``,None = 不畫)、大標(gid ``headline``)、一列 chip(``chip()`` 的參數 dict,
        ``s`` 為空的略過)。回傳最後一個 chip 右端再加間距的 x(呼叫端接著畫範圍文字)。"""
        self.box(24, 778, 8, 98, fc=color, ec=color, r=4, z=2)
        if icon_draw is not None:
            icon_draw(80.0, 827.0, 31.0)
        self.text(132, 848, head, size=size, color=INK, weight="bold", gid="headline")
        x = 132.0
        for c in chips:
            if c and c.get("s"):
                x = self.chip(x, 795, **c) + 10
        return x

    def footer(self, left: str = "", right: str = "") -> None:
        """頁尾:左 = 圓 i 圖示 + 說明(gid ``footer``),右 = 來源(gid ``source``);都是 10.5 pt 淡色。"""
        if left:
            self.icon(40, 28, "info", r=8, color=MUTED)
            self.text(56, 28, left, size=10.5, color=MUTED, gid="footer")
        if right:
            self.text(W - 30, 28, right, size=10.5, color=MUTED, ha="right", gid="source")
