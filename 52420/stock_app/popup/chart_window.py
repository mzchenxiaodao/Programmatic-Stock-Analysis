"""
ChartWindow — 独立分时图/K线浮窗

不嵌入主浮窗，避免改坏浮窗布局。通过 App.show_chart_window(code, name)
打开一个独立的 Toplevel，显示东方财富的分时图 PNG 直链。

支持切换：分时 / 日K / 周K / 月K
关闭后单例自动销毁；同一时刻只允许开一个。
"""
import io
import threading
import time
import tkinter as tk

from ..core.theme import get as theme


# 东方财富 K 线图片接口（公开、不需要鉴权、稳定）
# 1.day = 分时, 2 = 5日, 3 = 日K, 4 = 周K, 5 = 月K
_TYPE_MAP = {
    '分时':   '1',
    '5日':    '2',
    '日K':    '3',
    '周K':    '4',
    '月K':    '5',
}


def _full_code(code):
    """6位 → 带市场前缀（东方财富用 0/1 数字前缀）"""
    code = str(code).zfill(6)
    if code.startswith(('60', '68', '11', '90')):
        return '1.' + code   # 沪市
    return '0.' + code       # 深市/北交所


def _chart_url(code, type_key='1'):
    secid = _full_code(code)
    return ("https://webquoteklinepic.eastmoney.com/GetPic.aspx"
            "?nid={sid}&type={t}&unitWidth=-6&ef=&formula=&AT=2"
            "&imageType=KXL&token=44c9d251add88e27b65ed86506f6e5da"
            "&_={ts}").format(sid=secid, t=type_key,
                                ts=int(time.time() * 1000))


class ChartWindow:
    """单例风格的图表窗口。app 持有一个实例。"""

    def __init__(self, app):
        self.app = app
        self.root = app.root
        self._win = None
        self._cur_code = None
        self._cur_name = None
        self._cur_type = '分时'
        self._img_ref  = None   # 防 GC
        self._label    = None
        self._title_var = None
        self._status_var = None
        self._type_btns = {}
        self._loading = False

    # ─── 入口 ─────────────────────────────────
    def show(self, code, name=None):
        if not code:
            return
        self._cur_code = str(code).zfill(6)
        self._cur_name = name or ''
        if self._win is None or not self._win.winfo_exists():
            self._build()
        self._update_title()
        try:
            self._win.deiconify()
            self._win.lift()
            self._win.attributes('-topmost', True)
            self._win.after(100,
                lambda: self._win.attributes('-topmost', False))
        except Exception:
            pass
        self._load_image()

    def close(self):
        if self._win is not None and self._win.winfo_exists():
            try:
                self._win.destroy()
            except Exception:
                pass
        self._win = None
        self._img_ref = None

    # ─── 构建 UI ──────────────────────────────
    def _build(self):
        C = theme()
        w = tk.Toplevel(self.root)
        w.title("📈 分时图")
        w.configure(bg=C['bg'])
        w.geometry("640x420")
        w.minsize(420, 260)
        try:
            w.attributes('-topmost', True)
            w.after(200, lambda: w.attributes('-topmost', False))
        except Exception:
            pass
        w.protocol("WM_DELETE_WINDOW", self.close)
        self._win = w

        # 标题栏
        title_bar = tk.Frame(w, bg=C['panel'])
        title_bar.pack(fill='x')
        self._title_var = tk.StringVar(value="")
        tk.Label(title_bar, textvariable=self._title_var,
                 font=('微软雅黑', 10, 'bold'),
                 bg=C['panel'], fg=C['accent']).pack(side='left', padx=10, pady=6)

        close_lbl = tk.Label(title_bar, text=' ✕ ',
                              font=('微软雅黑', 11, 'bold'),
                              bg=C['panel'], fg=C['dim'],
                              cursor='hand2')
        close_lbl.pack(side='right', padx=4, pady=4)
        close_lbl.bind('<Button-1>', lambda e: self.close())

        # 类型切换
        type_bar = tk.Frame(w, bg=C['bg'])
        type_bar.pack(fill='x', pady=(4, 4))
        for label in _TYPE_MAP.keys():
            btn = tk.Label(type_bar, text=" {} ".format(label),
                            font=('微软雅黑', 9),
                            bg=C['card'], fg=C['text'],
                            cursor='hand2', padx=8, pady=3)
            btn.pack(side='left', padx=(8 if label == '分时' else 4, 0))
            btn.bind('<Button-1>',
                      lambda e, key=label: self._switch_type(key))
            self._type_btns[label] = btn
        self._highlight_type()

        self._status_var = tk.StringVar(value="⏳ 加载中...")
        tk.Label(type_bar, textvariable=self._status_var,
                 font=('微软雅黑', 9),
                 bg=C['bg'], fg=C['dim']).pack(side='right', padx=10)

        # 图片区域
        img_box = tk.Frame(w, bg=C['card'])
        img_box.pack(fill='both', expand=True, padx=8, pady=(0, 8))
        self._label = tk.Label(img_box, bg=C['card'], anchor='center')
        self._label.pack(fill='both', expand=True)

    def _update_title(self):
        if self._title_var is not None:
            self._title_var.set("📈 {} ({})  ·  {}".format(
                self._cur_name or '—', self._cur_code, self._cur_type))

    def _highlight_type(self):
        C = theme()
        for label, btn in self._type_btns.items():
            if label == self._cur_type:
                btn.configure(bg=C['accent'], fg='white')
            else:
                btn.configure(bg=C['card'], fg=C['text'])

    def _switch_type(self, key):
        if key == self._cur_type:
            return
        self._cur_type = key
        self._highlight_type()
        self._update_title()
        self._load_image()

    # ─── 加载图片 ──────────────────────────────
    def _load_image(self):
        if self._loading or not self._cur_code:
            return
        self._loading = True
        self._status_var.set("⏳ 加载中...")
        url = _chart_url(self._cur_code, _TYPE_MAP[self._cur_type])

        def _bg():
            try:
                import requests
                r = requests.get(url, timeout=8)
                if r.status_code != 200:
                    raise RuntimeError("HTTP {}".format(r.status_code))
                data = r.content
            except Exception as e:
                msg = str(e)
                self._after(lambda: self._show_error(msg))
                return
            self._after(lambda d=data: self._show_image(d))

        threading.Thread(target=_bg, daemon=True).start()

    def _after(self, fn):
        if self._win is None or not self._win.winfo_exists():
            return
        try:
            self._win.after(0, fn)
        except Exception:
            pass

    def _show_image(self, png_bytes):
        self._loading = False
        if self._win is None or not self._win.winfo_exists():
            return
        try:
            # 优先用 Pillow（更稳）；没装也能用 Tk PhotoImage 显示 PNG（≥3.10）
            try:
                from PIL import Image, ImageTk
                im = Image.open(io.BytesIO(png_bytes))
                # 按窗口尺寸适当缩放
                W = max(300, self._label.winfo_width() or 600)
                H = max(200, self._label.winfo_height() or 380)
                im.thumbnail((W, H))
                self._img_ref = ImageTk.PhotoImage(im)
            except ImportError:
                # 退化方案：写临时文件用 Tk 原生解码
                import tempfile
                fd, tmp = tempfile.mkstemp(suffix='.png')
                with open(tmp, 'wb') as f:
                    f.write(png_bytes)
                self._img_ref = tk.PhotoImage(file=tmp)
            self._label.configure(image=self._img_ref)
            self._status_var.set("✅ 已加载")
        except Exception as e:
            self._show_error("解析图片失败: {}".format(e))

    def _show_error(self, msg):
        self._loading = False
        if self._label is not None:
            self._label.configure(image='', text="❌ {}".format(msg))
        if self._status_var is not None:
            self._status_var.set("❌ 加载失败")
