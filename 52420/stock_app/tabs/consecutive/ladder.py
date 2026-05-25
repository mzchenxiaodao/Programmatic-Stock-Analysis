"""
consecutive/ladder.py — 连板阶梯视图 Mixin
"""
import tkinter as tk
from ...core.theme import get as theme
from ...widgets import attach_code_links


class ConsecutiveLadderMixin:
    """连板阶梯可视化 (Text widget)"""

    def _build_ladder_view(self, parent):
        C = theme()
        frame = tk.Frame(parent, bg=C['panel'],
                         highlightbackground=C['border'], highlightthickness=1)
        frame.pack(fill='both', expand=True)
        self._ladder_frame = frame

        hdr = tk.Frame(frame, bg=C['panel'])
        hdr.pack(fill='x')
        tk.Label(hdr, text="连板阶梯", font=('微软雅黑', 10, 'bold'),
                 bg=C['panel'], fg=C['accent']).pack(side='left', padx=10, pady=6)
        self._ladder_stats = tk.Label(hdr, text="", font=('微软雅黑', 8),
                                       bg=C['panel'], fg=C['dim'])
        self._ladder_stats.pack(side='left', padx=(4, 0), pady=6)

        self._ladder_text = tk.Text(frame, font=('微软雅黑', 10), wrap='word',
                                     bg=C['card'], fg=C['text'],
                                     relief='flat', padx=10, pady=8,
                                     state='disabled', cursor='arrow')
        self._ladder_text.pack(fill='both', expand=True, padx=4, pady=(0, 4))

        # 标签颜色
        tags = [
            ('rank1', C['star']),       # 金色: 最高连板
            ('rank2', '#c0c0c0'),       # 银色
            ('rank3', '#cd7f32'),       # 铜色
            ('streak', C['orange']),    # 连板数
            ('name', C['text']),        # 股票名
            ('pct', C['red']),          # 涨幅
            ('section', C['accent']),   # 分区标题
            ('dim', C['dim']),          # 辅助信息
        ]
        for tag, color in tags:
            self._ladder_text.tag_config(tag, foreground=color)
        self._ladder_text.tag_config('bold', font=('微软雅黑', 10, 'bold'))
        self._ladder_text.tag_config('big', font=('微软雅黑', 14, 'bold'))

        # 右键菜单
        self._ladder_text.bind('<Button-3>', self._on_ladder_right_click)

    def _render_ladder(self, data):
        C = theme()
        T = self._ladder_text
        T.config(state='normal')
        T.delete('1.0', 'end')

        ladder = data.get("ladder", {})
        streaks = data.get("streaks", [])
        total = data.get("total", len(streaks))

        # 统计
        counts = data.get("streak_counts", {})
        stats_parts = []
        for k in sorted(counts.keys(), reverse=True):
            if k >= 2:
                stats_parts.append(f"{k}板×{counts[k]}")
        self._ladder_stats.config(text="  |  ".join(stats_parts) if stats_parts else "无连板")

        if not ladder:
            T.insert('end', "暂无连板数据\n\n", 'dim')
            T.insert('end', "涨停数据加载中或非交易时间", 'dim')
            T.config(state='disabled')
            return

        def w(text, tag=None):
            if tag:
                T.insert('end', text, tag)
            else:
                T.insert('end', text)

        # 按连板数从高到低显示
        for streak in sorted(ladder.keys(), reverse=True):
            stocks = ladder[streak]

            # 分区标题
            rank_tag = 'rank1' if streak >= 4 else ('rank2' if streak == 3 else ('rank3' if streak == 2 else 'name'))
            w(f"\n{'='*50}\n", 'section')
            w(f"  {streak}连板", 'big' if streak >= 3 else 'bold')
            w(f"  ({len(stocks)}只)\n", 'dim')
            w(f"{'='*50}\n\n", 'section')

            for s in stocks:
                code = s.get("code", "")
                name = s.get("name", "")
                pct = s.get("change_pct", 0) or 0
                w(f"  {code}  {name}", rank_tag if streak >= 3 else 'name')
                w(f"  {pct:+.2f}%\n", 'pct')

        T.config(state='disabled')
        # 链接股票代码
        attach_code_links(T, self.app, scope='main')

    def _on_ladder_right_click(self, event):
        """右键菜单: 复制代码、分析、推送。"""
        try:
            index = self._ladder_text.index(f"@{event.x},{event.y}")
            line = self._ladder_text.get(f"{index} linestart", f"{index} lineend").strip()
            # 提取6位代码
            import re
            match = re.search(r'\b(\d{6})\b', line)
            if not match:
                return
            code = match.group(1)
        except (AttributeError, IndexError):
            return

        C = theme()
        menu = tk.Menu(self.app.root, tearoff=0,
                       bg=C['card'], fg=C['text'],
                       activebackground=C['acc_dark'], activeforeground='white')
        menu.add_command(label="分析此股",
                         command=lambda: self._analyze_from_ladder(code))
        menu.add_command(label="推送同花顺",
                         command=lambda: self.app.push_to_hexin(code))
        menu.tk_popup(event.x_root, event.y_root)

    def _analyze_from_ladder(self, code):
        from ...app.event_bus import bus, Events
        bus.emit(Events.REQUEST_BATCH_RUN, [{"code": code, "name": ""}], "连板追踪")
