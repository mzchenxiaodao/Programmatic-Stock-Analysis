"""
money_flow/flow_chart.py — Canvas 柱状图 Mixin
"""
import tkinter as tk
from ...core.theme import get as theme
from ...app.state import state


class MoneyFlowChartMixin:
    """资金流向趋势柱状图 (Canvas)"""

    def _build_flow_chart(self, parent):
        C = theme()
        frame = tk.Frame(parent, bg=C['bg'])
        frame.pack(fill='both', expand=True)

        # 输入
        toolbar = tk.Frame(frame, bg=C['bg'])
        toolbar.pack(fill='x', pady=(0, 4))
        tk.Label(toolbar, text="股票/板块代码:", font=('微软雅黑', 9),
                 bg=C['bg'], fg=C['text']).pack(side='left')
        self._flow_chart_code = tk.StringVar()
        tk.Entry(toolbar, textvariable=self._flow_chart_code,
                 font=('微软雅黑', 9), width=12,
                 bg=C['card'], fg=C['text'], insertbackground='white'
                 ).pack(side='left', padx=(4, 8))
        self._flow_chart_days = tk.StringVar(value="10")
        tk.Label(toolbar, text="天数:", font=('微软雅黑', 9),
                 bg=C['bg'], fg=C['text']).pack(side='left')
        tk.Entry(toolbar, textvariable=self._flow_chart_days,
                 font=('微软雅黑', 9), width=4,
                 bg=C['card'], fg=C['text'], insertbackground='white'
                 ).pack(side='left', padx=(4, 8))
        from ...widgets import styled_btn
        styled_btn(toolbar, "查询", C['accent'],
                   self._do_load_flow_chart).pack(side='left')

        # Canvas
        self._flow_canvas = tk.Canvas(frame, bg=C['card'],
                                       highlightbackground=C['border'],
                                       highlightthickness=1)
        self._flow_canvas.pack(fill='both', expand=True, pady=(4, 0))
        self._flow_canvas.bind("<Configure>", self._redraw_flow_chart)
        self._flow_chart_data = []

    def _render_flow_chart(self, chart_data):
        self._flow_chart_data = chart_data
        self._redraw_flow_chart()

    def _redraw_flow_chart(self, event=None):
        C = theme()
        cv = self._flow_canvas
        cv.delete("all")
        w = cv.winfo_width()
        h = cv.winfo_height()
        if w < 50 or h < 50:
            return

        data = self._flow_chart_data
        if not data:
            cv.create_text(w // 2, h // 2, text="输入代码查询资金流向趋势",
                           font=('微软雅黑', 10), fill=C['dim'])
            return

        # 计算范围
        values = [d[1] for d in data]
        max_val = max(abs(v) for v in values) if values else 1
        if max_val == 0:
            max_val = 1

        margin_l, margin_r, margin_t, margin_b = 60, 20, 30, 40
        chart_w = w - margin_l - margin_r
        chart_h = h - margin_t - margin_b
        zero_y = margin_t + chart_h // 2

        # 零线
        cv.create_line(margin_l, zero_y, w - margin_r, zero_y,
                       fill=C['border'], dash=(4, 2))

        n = len(data)
        bar_w = max(8, min(40, (chart_w - 10) // max(n, 1) - 4))
        gap = (chart_w - bar_w * n) // max(n + 1, 1)

        for i, (label, value, color_name) in enumerate(data):
            x = margin_l + gap + i * (bar_w + gap) + bar_w // 2
            bar_h = abs(value) / max_val * (chart_h // 2 - 5)
            bar_h = max(1, bar_h)

            fill = C['red'] if value >= 0 else C['green']
            if value >= 0:
                cv.create_rectangle(x - bar_w // 2, zero_y - bar_h,
                                    x + bar_w // 2, zero_y,
                                    fill=fill, outline="")
            else:
                cv.create_rectangle(x - bar_w // 2, zero_y,
                                    x + bar_w // 2, zero_y + bar_h,
                                    fill=fill, outline="")

            # 日期标签 (每隔几个显示)
            if n <= 10 or i % max(1, n // 10) == 0:
                short_label = label[-5:] if len(label) > 5 else label
                cv.create_text(x, h - margin_b + 15, text=short_label,
                               font=('微软雅黑', 7), fill=C['dim'], angle=0)

        # Y 轴标签
        cv.create_text(margin_l - 5, margin_t, text=self._fmt_flow(max_val),
                       font=('微软雅黑', 7), fill=C['dim'], anchor='e')
        cv.create_text(margin_l - 5, zero_y, text="0",
                       font=('微软雅黑', 7), fill=C['dim'], anchor='e')
        cv.create_text(margin_l - 5, h - margin_b, text=self._fmt_flow(-max_val),
                       font=('微软雅黑', 7), fill=C['dim'], anchor='e')

    def _fmt_flow(self, val):
        if not val:
            return "0"
        yi = val / 1e8
        if abs(yi) >= 0.1:
            return f"{yi:.1f}亿"
        return f"{val / 1e4:.0f}万"

    def _do_load_flow_chart(self):
        code = self._flow_chart_code.get().strip()
        if not code:
            return
        try:
            days = int(self._flow_chart_days.get())
        except ValueError:
            days = 10
        def _worker():
            from ..services.money_flow_service import MoneyFlowService
            svc = MoneyFlowService()
            history = svc.get_flow_history(code, days)
            chart_data = svc.build_bar_chart_data(history)
            state.ui_queue.put(lambda d=chart_data: self._render_flow_chart(d))
        import threading
        threading.Thread(target=_worker, daemon=True).start()
