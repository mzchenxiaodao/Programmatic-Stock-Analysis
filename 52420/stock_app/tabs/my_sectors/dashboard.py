"""
📊 自选股仪表盘 Mixin
MySectorsTab 新增子 tab — 一眼看清"我的自选今天怎么样"
"""
import threading
import tkinter as tk
from tkinter import ttk

from ...widgets import styled_btn, attach_code_links
from ...app.state import state


class FavDashboardMixin:
    """自选股今日表现仪表盘"""

    def _build_fav_dashboard(self, parent):
        C = self.C

        # 顶部：刷新 + 时间
        top = tk.Frame(parent, bg=C['bg']); top.pack(fill='x', pady=(8, 6))
        tk.Label(top, text="📊 自选股今日表现仪表盘",
                 font=('微软雅黑', 11, 'bold'),
                 bg=C['bg'], fg=C['text']).pack(side='left')
        self._fd_time = tk.StringVar(value="尚未刷新")
        tk.Label(top, textvariable=self._fd_time,
                 font=('微软雅黑', 9), bg=C['bg'],
                 fg=C['dim']).pack(side='left', padx=(8, 0))
        styled_btn(top, "🔄 刷新", C['accent'],
                   self._fd_refresh).pack(side='right')

        # 中部：4 个统计卡片
        cards = tk.Frame(parent, bg=C['bg']); cards.pack(fill='x', pady=(0, 6))
        self._fd_chip = {
            'total':   tk.StringVar(value="—"),
            'up_down': tk.StringVar(value="—"),
            'limit':   tk.StringVar(value="—"),
            'avg':     tk.StringVar(value="—"),
            'alpha':   tk.StringVar(value="—"),
            'index':   tk.StringVar(value="—"),
        }
        chips = [
            ('🗂️ 自选合计',  'total',   C['accent']),
            ('📈 上涨/平/跌', 'up_down', C['green']),
            ('🎯 涨停命中',  'limit',   C['red']),
            ('📊 平均涨幅',  'avg',     C['yellow']),
            ('⚖️ 相对大盘',  'alpha',   C['purple']),
            ('📉 上证指数',  'index',   C['dim']),
        ]
        for label, key, color in chips:
            f = tk.Frame(cards, bg=C['card'])
            f.pack(side='left', padx=(0, 8), pady=2, ipadx=10, ipady=6)
            tk.Label(f, text=label, font=('微软雅黑', 8),
                     bg=C['card'], fg=C['dim']).pack(anchor='w')
            tk.Label(f, textvariable=self._fd_chip[key],
                     font=('微软雅黑', 12, 'bold'),
                     bg=C['card'], fg=color).pack(anchor='w')

        # 下部：左 Top Winners/Losers，右 按 tag 分组
        pw = tk.PanedWindow(parent, bg=C['bg'], sashwidth=5,
                             sashrelief='flat', orient='horizontal')
        pw.pack(fill='both', expand=True, pady=(6, 0))
        lf = tk.Frame(pw, bg=C['bg'])
        rf = tk.Frame(pw, bg=C['bg'])
        pw.add(lf, minsize=420)
        pw.add(rf, minsize=320)

        tk.Label(lf, text="🚀 今日 Top Winners / 💧 Top Losers",
                 font=('微软雅黑', 10, 'bold'),
                 bg=C['bg'], fg=C['accent']).pack(anchor='w', pady=(0, 4))
        box_l = tk.Frame(lf, bg=C['border']); box_l.pack(fill='both', expand=True)
        self._fd_top_text = tk.Text(
            box_l, font=('微软雅黑', 10), wrap='none',
            bg=C['card'], fg=C['text'],
            relief='flat', padx=10, pady=8, state='normal',
            cursor='arrow', spacing1=1, spacing3=1)
        sb_l = ttk.Scrollbar(box_l, orient='vertical',
                              command=self._fd_top_text.yview)
        self._fd_top_text.configure(yscrollcommand=sb_l.set)
        self._fd_top_text.grid(row=0, column=0, sticky='nsew')
        sb_l.grid(row=0, column=1, sticky='ns')
        box_l.grid_rowconfigure(0, weight=1)
        box_l.grid_columnconfigure(0, weight=1)
        self._fd_top_text.bind('<Key>', lambda e: 'break')

        T = self._fd_top_text
        T.tag_config('h1', foreground=C['accent'], font=('微软雅黑', 11, 'bold'))
        T.tag_config('red',   foreground=C['red'])
        T.tag_config('green', foreground=C['green'])
        T.tag_config('dim',   foreground=C['dim'])

        tk.Label(rf, text="🗂️ 按分组统计",
                 font=('微软雅黑', 10, 'bold'),
                 bg=C['bg'], fg=C['accent']).pack(anchor='w', pady=(0, 4))
        box_r = tk.Frame(rf, bg=C['border']); box_r.pack(fill='both', expand=True)
        self._fd_tag_text = tk.Text(
            box_r, font=('微软雅黑', 10), wrap='none',
            bg=C['card'], fg=C['text'],
            relief='flat', padx=10, pady=8, state='normal',
            cursor='arrow', spacing1=1, spacing3=1)
        sb_r = ttk.Scrollbar(box_r, orient='vertical',
                              command=self._fd_tag_text.yview)
        self._fd_tag_text.configure(yscrollcommand=sb_r.set)
        self._fd_tag_text.grid(row=0, column=0, sticky='nsew')
        sb_r.grid(row=0, column=1, sticky='ns')
        box_r.grid_rowconfigure(0, weight=1)
        box_r.grid_columnconfigure(0, weight=1)
        self._fd_tag_text.bind('<Key>', lambda e: 'break')

        T2 = self._fd_tag_text
        T2.tag_config('h1', foreground=C['accent'], font=('微软雅黑', 11, 'bold'))
        T2.tag_config('h2', foreground=C['yellow'], font=('微软雅黑', 10, 'bold'))
        T2.tag_config('red',   foreground=C['red'])
        T2.tag_config('green', foreground=C['green'])
        T2.tag_config('dim',   foreground=C['dim'])

    # ─── 刷新 ───
    def _fd_refresh(self):
        from datetime import datetime
        self._fd_time.set("⏳ 正在拉取行情...")
        self._fd_top_text.delete('1.0', 'end')
        self._fd_tag_text.delete('1.0', 'end')

        def _bg():
            try:
                from ...services import favorites_dashboard_service as svc
                data = svc.fetch_dashboard()
            except Exception as e:
                state.ui_queue.put(lambda err=str(e):
                    self._fd_time.set("❌ 失败: {}".format(err)))
                return
            state.ui_queue.put(lambda: self._fd_render(data))

        threading.Thread(target=_bg, daemon=True).start()

    def _fd_render(self, data):
        from datetime import datetime
        self._fd_time.set("✅ {} · 取到 {}/{} 只".format(
            datetime.now().strftime("%H:%M:%S"),
            data['fetched'], data['total']))

        self._fd_chip['total'].set("{} 只".format(data['total']))
        self._fd_chip['up_down'].set("{}/{}/{}".format(
            data['up'], data['flat'], data['down']))
        self._fd_chip['limit'].set("{} 只".format(data['limit_up']))
        self._fd_chip['avg'].set("{:+.2f}%".format(data['avg_pct']))
        if data['alpha'] is not None:
            self._fd_chip['alpha'].set("{:+.2f}%".format(data['alpha']))
        else:
            self._fd_chip['alpha'].set("—")
        if data['index_pct'] is not None:
            self._fd_chip['index'].set("{:+.2f}%".format(data['index_pct']))
        else:
            self._fd_chip['index'].set("—")

        # Top winners / losers
        T = self._fd_top_text
        T.delete('1.0', 'end')
        T.insert('end', "🚀 Top Winners\n", 'h1')
        T.insert('end', "─" * 38 + "\n", 'dim')
        if not data['top_winners']:
            T.insert('end', "  暂无数据\n", 'dim')
        else:
            for r in data['top_winners']:
                T.insert('end', "  {:<10}  {:<6}  {:+.2f}%  {}\n".format(
                    (r['name'] or '')[:10], r['code'], r['pct'], r['tag']),
                    'red' if r['pct'] >= 9.7 else
                    'green' if r['pct'] > 0 else 'dim')

        T.insert('end', "\n💧 Top Losers\n", 'h1')
        T.insert('end', "─" * 38 + "\n", 'dim')
        if not data['top_losers']:
            T.insert('end', "  暂无数据\n", 'dim')
        else:
            for r in data['top_losers']:
                T.insert('end', "  {:<10}  {:<6}  {:+.2f}%  {}\n".format(
                    (r['name'] or '')[:10], r['code'], r['pct'], r['tag']),
                    'dim' if r['pct'] >= 0 else 'green')

        attach_code_links(T, self.app, scope='main')

        # By tag
        T2 = self._fd_tag_text
        T2.delete('1.0', 'end')
        T2.insert('end', "按分组统计\n", 'h1')
        T2.insert('end', "─" * 40 + "\n", 'dim')
        T2.insert('end', "{:<10}  {:>4}  {:>8}  {:>5}  {:>5}\n".format(
            "分组", "只数", "平均涨幅", "涨停", "上涨"), 'h2')
        for tag, stats in sorted(
                data['by_tag'].items(),
                key=lambda kv: -kv[1]['avg_pct']):
            line = "{:<10}  {:>4d}  {:>+7.2f}%  {:>5d}  {:>5d}\n".format(
                tag[:10], stats['count'], stats['avg_pct'],
                stats['limit_up'], stats['up'])
            color = ('red' if stats['avg_pct'] >= 3 else
                     'green' if stats['avg_pct'] > 0 else 'dim')
            T2.insert('end', line, color)
        if not data['by_tag']:
            T2.insert('end', "  暂无分组数据\n", 'dim')
