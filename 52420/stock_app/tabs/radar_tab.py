"""
涨停雷达 Tab
"""
import threading
import tkinter as tk
from tkinter import ttk, messagebox

from .base import BaseTab
from ..widgets import make_card, styled_btn, styled_entry, attach_code_links
from ..core import config as cfg_mod
from ..app.event_bus import bus, Events
from ..app.state import state


class RadarTab(BaseTab):
    title = "涨停雷达"

    def build(self, parent):
        C = self.C
        body = tk.Frame(parent, bg=C['bg'])
        body.pack(fill='both', expand=True, padx=16, pady=12)

        hr = tk.Frame(body, bg=C['bg']); hr.pack(fill='x', pady=(0, 6))
        tk.Label(hr, text="📡 涨停雷达", font=('微软雅黑', 12, 'bold'),
                 bg=C['bg'], fg=C['text']).pack(side='left')
        tk.Label(hr, text="  东方财富  ·  分页拉取全部涨停",
                 font=('微软雅黑', 9), bg=C['bg'], fg=C['dim']).pack(side='left')
        styled_btn(hr, "🔄 刷新", C['accent'], self._refresh).pack(side='right', padx=(6, 0))
        styled_btn(hr, "🚀 全部分析", C['green'], self._analyze_all).pack(side='right')

        # 过滤条件行
        fr = tk.Frame(body, bg=C['bg']); fr.pack(fill='x', pady=(0, 6))
        tk.Label(fr, text="最低涨幅(%)", font=('微软雅黑', 8),
                 bg=C['bg'], fg=C['dim']).pack(side='left', padx=(0, 4))
        self._min_pct = tk.StringVar(value="9.5")
        styled_entry(fr, self._min_pct, 6).pack(side='left', ipady=3, padx=(0, 16))
        tk.Label(fr, text="最多页数(每页100条)", font=('微软雅黑', 8),
                 bg=C['bg'], fg=C['dim']).pack(side='left', padx=(0, 4))
        self._max_pages = tk.StringVar(value="5")
        styled_entry(fr, self._max_pages, 4).pack(side='left', ipady=3)
        tk.Label(fr, text="  最多可抓取 500 只", font=('微软雅黑', 8),
                 bg=C['bg'], fg=C['dim']).pack(side='left', padx=(8, 0))

        self.status = tk.StringVar(value="未刷新")
        tk.Label(body, textvariable=self.status,
                 font=('微软雅黑', 9), bg=C['bg'], fg=C['yellow']).pack(anchor='w', pady=(0, 6))

        # 用 Text 控件替代 Treeview，支持蓝字下划线链接
        self._stocks = []  # 存储股票数据 [(name, code, price, pct, high, low), ...]
        self._sel_line = None  # 当前选中行号(1-based)

        tw = tk.Frame(body, bg=C['border'])
        tw.pack(fill='both', expand=True, pady=(0, 8))
        self.text_w = tk.Text(
            tw, font=('微软雅黑', 10), wrap='none',
            bg=C['card'], fg=C['text'],
            relief='flat', padx=8, pady=6,
            state='normal', cursor='arrow',
            selectbackground=C['acc_dark'], selectforeground='white',
            spacing1=1, spacing3=1)
        sb_y = ttk.Scrollbar(tw, orient='vertical', command=self.text_w.yview)
        sb_x = ttk.Scrollbar(tw, orient='horizontal', command=self.text_w.xview)
        self.text_w.configure(yscrollcommand=sb_y.set, xscrollcommand=sb_x.set)
        self.text_w.grid(row=0, column=0, sticky='nsew')
        sb_y.grid(row=0, column=1, sticky='ns')
        sb_x.grid(row=1, column=0, sticky='ew')
        tw.grid_rowconfigure(0, weight=1)
        tw.grid_columnconfigure(0, weight=1)

        # 选中行高亮 tag
        self.text_w.tag_config('sel_line', background=C['panel'], foreground=C['text'])
        # 表头 tag
        self.text_w.tag_config('header', foreground=C['accent'],
                               font=('微软雅黑', 10, 'bold'))

        self.text_w.bind('<Button-1>', self._on_text_click)
        self.text_w.bind('<Double-1>', lambda e: self._analyze_selected())
        # 阻止用户编辑（保持 normal 状态以便 tag 颜色生效）
        self.text_w.bind('<Key>', lambda e: 'break')

        # 右键菜单
        ctx = tk.Menu(self.text_w, tearoff=0,
                       bg=C['panel'], fg=C['text'],
                       activebackground=C['acc_dark'],
                       activeforeground='white',
                       font=('微软雅黑', 9))
        ctx.add_command(label="🔎  查看股票详情",   command=self._show_popup_selected)
        ctx.add_separator()
        ctx.add_command(label="🔍  分析选中股票",   command=self._analyze_selected)
        ctx.add_command(label="📤  推送同花顺",     command=self._push_selected_to_hexin)
        ctx.add_command(label="⭐  加入自选股",     command=self._add_to_fav)
        ctx.add_separator()
        ctx.add_command(label="📋  复制代码",
                          command=lambda: self._copy_field('code'))
        ctx.add_command(label="📋  复制 名称+代码",
                          command=lambda: self._copy_field('name_code'))
        self._ctx = ctx
        def _show_ctx(event):
            self._select_line_at(event.y)
            try:
                ctx.tk_popup(event.x_root, event.y_root)
            finally:
                ctx.grab_release()
        self.text_w.bind('<Button-3>', _show_ctx)
        self.text_w.bind('<Button-2>', _show_ctx)

        br = tk.Frame(body, bg=C['bg']); br.pack(fill='x')
        styled_btn(br, "🔍 分析选中", C['accent'], self._analyze_selected).pack(side='left', padx=(0, 6))
        styled_btn(br, "⭐ 加入自选", C['yellow'], self._add_to_fav).pack(side='left')
        tk.Label(br, text="  💡 双击=分析  右键=更多  点击代码=推送同花顺",
                 font=('微软雅黑', 8), bg=C['bg'], fg=C['dim']).pack(side='left', padx=12)

    # ── 行选中 ──────────────────────────────────
    def _on_text_click(self, event):
        """点击 Text → 选中行 + 如果点在代码上会由 attach_code_links 处理推送"""
        self._select_line_at(event.y)

    def _select_line_at(self, y):
        """根据 y 坐标选中对应行"""
        idx = self.text_w.index("@0,{}".format(y))
        line_no = int(idx.split('.')[0])
        self._highlight_line(line_no)

    def _highlight_line(self, line_no):
        """高亮指定行（跳过表头行）"""
        C = self.C
        self.text_w.tag_remove('sel_line', '1.0', 'end')
        # 跳过表头（第1行是表头，第2行是分隔线，数据从第3行开始）
        if line_no < 3:
            self._sel_line = None
            return
        data_idx = line_no - 3  # 0-based 数据索引
        if 0 <= data_idx < len(self._stocks):
            self._sel_line = data_idx
            self.text_w.tag_add('sel_line', '{}.0'.format(line_no), '{}.end+1c'.format(line_no))
            # 通知浮窗
            name, code = self._stocks[data_idx][0], self._stocks[data_idx][1]
            self.app.notify_stock_focus(code, name)

    def _get_selected_stocks(self):
        """获取当前选中的股票列表 [(name, code), ...]"""
        if self._sel_line is not None and 0 <= self._sel_line < len(self._stocks):
            s = self._stocks[self._sel_line]
            return [(s[0], s[1])]
        return []

    # ── 复制 ───────────────────────────────────
    def _copy_field(self, field):
        stocks = self._get_selected_stocks()
        if not stocks: return
        name, code = stocks[0]
        if field == 'name_code':
            s = "{} {}".format(name, code)
        else:
            s = code
        self.app.root.clipboard_clear()
        self.app.root.clipboard_append(s)

    # ── 刷新数据 ───────────────────────────────
    def _refresh(self):
        if self._stocks:
            if not messagebox.askyesno("确认刷新", "当前有雷达数据，重新拉取将覆盖，是否继续？"):
                return

        self.status.set("正在拉取数据...")
        self.text_w.delete('1.0', 'end')
        self._stocks = []
        self._sel_line = None

        try:
            min_pct   = float(self._min_pct.get())
            max_pages = int(self._max_pages.get())
        except (ValueError, TypeError):
            min_pct, max_pages = 9.5, 5

        def _do():
            from ..integrations.eastmoney.cached_api import fetch_limit_up_stocks as _cached_fetch
            data = _cached_fetch(min_pct=min_pct, max_pages=max_pages, force_refresh=True)
            if isinstance(data, dict) and 'error' in data:
                state.ui_queue.put(lambda: self.status.set(
                    "❌ 拉取失败: {}".format(data['error'])))
                return
            def _update():
                from ..core import history as hist_mod
                hidx = hist_mod.get_code_count_index()
                self.status.set("共找到 {} 只涨幅≥{:.1f}%的股票".format(len(data), min_pct))

                # 表头
                header = "{:<12}  {:<8}  {:>9}  {:>9}  {:>9}  {:>9}".format(
                    "名称", "代码", "现价", "涨幅%", "最高", "最低")
                self.text_w.insert('end', header + '\n', 'header')
                self.text_w.insert('end', "─" * 70 + '\n', 'header')

                self._stocks = []
                for s in data:
                    mark = " 📊" if hidx.get(str(s['code']).zfill(6), 0) > 0 else ""
                    name = s['name'] + mark
                    code = str(s['code'])
                    price = "{:.2f}".format(s['price'])
                    pct = "+{:.2f}%".format(s['change_pct'])
                    high = "{:.2f}".format(s['high'])
                    low = "{:.2f}".format(s['low'])
                    self._stocks.append((s['name'], code, s['price'], s['change_pct'], s['high'], s['low']))
                    # 代码部分单独 insert，便于 attach_code_links 精准定位 6 位代码
                    self.text_w.insert('end',
                        "{:<12}  ".format(name))
                    self.text_w.insert('end',
                        "{:<8}".format(code))
                    self.text_w.insert('end',
                        "  {:>9}  {:>9}  {:>9}  {:>9}\n".format(price, pct, high, low))

                # 渲染蓝字链接 —— 用项目统一的 attach_code_links
                # （蓝字下划线 + 悬浮高亮 + 按下放大 + 单击推送同花顺 + 弹浮窗 + 三击搜索）
                attach_code_links(self.text_w, self.app, scope='main')

            state.ui_queue.put(_update)

        threading.Thread(target=_do, daemon=True).start()

    # ── 分析 / 收藏 / 推送 ─────────────────────
    def _analyze_selected(self):
        stocks = self._get_selected_stocks()
        if not stocks:
            messagebox.showinfo("提示", "请先选中要分析的股票")
            return
        bus.emit(Events.REQUEST_BATCH_RUN, stocks, "涨停雷达")

    def _analyze_all(self):
        if not self._stocks:
            messagebox.showinfo("提示", "请先刷新数据")
            return
        if not messagebox.askyesno("确认", "将分析雷达全部 {} 只股票？".format(len(self._stocks))):
            return
        stocks = [(s[0], s[1]) for s in self._stocks]
        bus.emit(Events.REQUEST_BATCH_RUN, stocks, "涨停雷达")

    def _add_to_fav(self):
        stocks = self._get_selected_stocks()
        added = 0
        for name, code in stocks:
            if cfg_mod.add_favorite(name, code, tag="涨停雷达"):
                added += 1
        if added:
            bus.emit(Events.FAVORITES_UPDATED)
        messagebox.showinfo("完成", "已添加 {} 只到自选股".format(added))

    def _show_popup_selected(self):
        stocks = self._get_selected_stocks()
        if stocks:
            name, code = stocks[0]
            self.app.show_stock_popup(code, name)

    def _push_selected_to_hexin(self):
        stocks = self._get_selected_stocks()
        if not stocks:
            return
        for name, code in stocks:
            self.app.push_to_hexin(code, name)
        self.status.set("📤 已推送 {} 只到同花顺".format(len(stocks)))
