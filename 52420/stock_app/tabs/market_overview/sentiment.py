"""
market_overview/sentiment.py — 情绪温度计 Mixin
"""
import tkinter as tk
from ...core.theme import get as theme


class MarketSentimentMixin:
    """Canvas 情绪温度计"""

    _SENTIMENT_COLORS = [
        (0, 20, "green", "恐慌"),
        (20, 40, "accent", "谨慎"),
        (40, 60, "yellow", "中性"),
        (60, 80, "orange", "乐观"),
        (80, 100, "red", "狂热"),
    ]

    def _build_sentiment_meter(self, parent):
        C = theme()
        frame = tk.Frame(parent, bg=C['panel'],
                         highlightbackground=C['border'], highlightthickness=1)
        frame.pack(fill='x', pady=(0, 6), ipady=6)
        self._sent_frame = frame

        tk.Label(frame, text="情绪温度计", font=('微软雅黑', 9, 'bold'),
                 bg=C['panel'], fg=C['accent']).pack(anchor='w', padx=10)

        # Canvas 温度计
        self._sent_canvas = tk.Canvas(frame, height=40, bg=C['panel'],
                                       highlightthickness=0)
        self._sent_canvas.pack(fill='x', padx=10, pady=(4, 0))

        # 分数标签
        self._sent_label = tk.Label(frame, text="--", font=('微软雅黑', 14, 'bold'),
                                     bg=C['panel'], fg=C['dim'])
        self._sent_label.pack(anchor='w', padx=10)

        self._sent_canvas.bind("<Configure>", self._draw_sentiment_bg)

    def _draw_sentiment_bg(self, event=None):
        """绘制温度计背景渐变条。"""
        C = theme()
        cv = self._sent_canvas
        cv.delete("bg")
        w = cv.winfo_width()
        h = cv.winfo_height()
        if w < 10:
            return
        bar_y = h // 2 - 6
        bar_h = 12

        # 绘制5段渐变
        segments = [
            (C['green'], 0.0, 0.2),
            (C['accent'], 0.2, 0.4),
            (C['yellow'], 0.4, 0.6),
            (C['orange'], 0.6, 0.8),
            (C['red'], 0.8, 1.0),
        ]
        for color, start, end in segments:
            x1 = int(w * start) + 2
            x2 = int(w * end) - 2
            cv.create_rectangle(x1, bar_y, x2, bar_y + bar_h,
                                fill=color, outline="", tags="bg")

    def _render_sentiment(self, sentiment):
        if not sentiment:
            return
        C = theme()
        score = sentiment.get("score", 50)
        level = sentiment.get("level", "未知")
        color_key = sentiment.get("color_key", "dim")
        color = C.get(color_key, C['dim'])

        # 更新标签
        self._sent_label.config(text=f"{score} 分 — {level}", fg=color)

        # 绘制指示器
        cv = self._sent_canvas
        cv.delete("indicator")
        w = cv.winfo_width()
        h = cv.winfo_height()
        if w < 10:
            return
        bar_y = h // 2 - 6
        bar_h = 12
        # 指针位置
        px = int(w * score / 100) + 2
        px = max(4, min(w - 4, px))
        # 三角形指针
        cv.create_polygon(
            px - 6, bar_y + bar_h + 2,
            px + 6, bar_y + bar_h + 2,
            px, bar_y + bar_h - 2,
            fill=color, outline="", tags="indicator"
        )
        cv.create_text(px, bar_y - 4, text=f"{score}", font=('微软雅黑', 8, 'bold'),
                        fill=color, tags="indicator")
