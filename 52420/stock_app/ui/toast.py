"""
ToastNotifier — 极简桌面通知（纯 Tk Toplevel）

无需第三方依赖，跨平台一致：
  • 右下角悬浮窗，3 秒后自动消失
  • 支持点击关闭
  • 多条通知堆叠（最多 3 条同时显示）

不依赖 plyer/win10toast 这种带 dll 的库。
"""
import tkinter as tk

from ..core.theme import get as theme


class ToastNotifier:
    """单例风格的桌面通知器，绑定到主 root"""

    MAX_VISIBLE = 3       # 同时最多 3 条
    LIFETIME_MS = 6000    # 6 秒自动消失
    TOAST_W = 340
    TOAST_H = 88

    def __init__(self, root):
        self.root = root
        self._active = []   # 当前显示中的 Toplevel 列表（顶→底）

    def show(self, title, message, kind='info'):
        """
        在 UI 线程调用！如果在 worker thread 里要先 ui_queue.put.

        kind ∈ 'info' / 'warn' / 'success' / 'error'
        """
        # 超出上限就先关掉最老的
        while len(self._active) >= self.MAX_VISIBLE:
            old = self._active.pop(0)
            try:
                old.destroy()
            except Exception:
                pass

        win = self._build(title, message, kind)
        self._active.append(win)
        self._layout()
        win.after(self.LIFETIME_MS, lambda w=win: self._close(w))

    def _close(self, win):
        if win in self._active:
            self._active.remove(win)
        try:
            win.destroy()
        except Exception:
            pass
        self._layout()

    def _layout(self):
        """重新摆放所有可见的 toast，右下角向上堆"""
        try:
            sw = self.root.winfo_screenwidth()
            sh = self.root.winfo_screenheight()
        except Exception:
            return
        gap = 8
        base_x = sw - self.TOAST_W - 24
        base_y = sh - 60 - self.TOAST_H        # 留出任务栏空间
        for i, w in enumerate(reversed(self._active)):
            y = base_y - i * (self.TOAST_H + gap)
            try:
                w.geometry("{}x{}+{}+{}".format(
                    self.TOAST_W, self.TOAST_H, base_x, y))
            except Exception:
                pass

    def _build(self, title, message, kind):
        C = theme()
        accent = {
            'info':    C['accent'],
            'warn':    C['yellow'],
            'success': C['green'],
            'error':   C['red'],
        }.get(kind, C['accent'])

        w = tk.Toplevel(self.root)
        w.overrideredirect(True)          # 无边框
        try:
            w.attributes('-topmost', True)
        except Exception:
            pass
        w.configure(bg=C['border'])

        inner = tk.Frame(w, bg=C['panel'])
        inner.pack(fill='both', expand=True, padx=1, pady=1)

        # 左边色条
        bar = tk.Frame(inner, bg=accent, width=4)
        bar.pack(side='left', fill='y')

        body = tk.Frame(inner, bg=C['panel'])
        body.pack(side='left', fill='both', expand=True, padx=10, pady=8)
        tk.Label(body, text=title, font=('微软雅黑', 10, 'bold'),
                 bg=C['panel'], fg=accent,
                 anchor='w').pack(fill='x')
        tk.Label(body, text=message, font=('微软雅黑', 9),
                 bg=C['panel'], fg=C['text'],
                 anchor='w', justify='left',
                 wraplength=self.TOAST_W - 60).pack(fill='x', pady=(2, 0))

        # 右上角 ✕
        close_lbl = tk.Label(inner, text=' ✕ ', font=('微软雅黑', 9),
                              bg=C['panel'], fg=C['dim'], cursor='hand2')
        close_lbl.place(relx=1.0, x=-4, y=2, anchor='ne')
        close_lbl.bind('<Button-1>', lambda e, win=w: self._close(win))

        # 整体点击关闭
        for widget in (inner, body):
            widget.bind('<Button-1>', lambda e, win=w: self._close(win))

        return w
