"""
SectorRadarMixin — 雷达视图构建 + 事件处理
包含涨停雷达视图、热度榜、右键菜单、龙头分析等。

v10：左侧涨幅榜 / 右侧热度榜由 ttk.Treeview 改为 tk.Text，
       以便用 attach_code_links 把代码渲染成蓝字下划线 + 点击推送同花顺。
"""
import tkinter as tk
from tkinter import ttk, messagebox

from ...core import history as hist_mod, sector as sector_core
from ...core import config as cfg_mod, text_utils
from ...app.event_bus import bus, Events


class SectorRadarMixin:
    """雷达视图构建与事件处理（Mixin，不写 __init__）"""

    # ─── 雷达视图 ───
    def _build_radar_view(self, parent):
        C = self.C

        # 顶部过滤参数
        top = tk.Frame(parent, bg=C['bg']); top.pack(fill='x', pady=(8, 6))
        tk.Label(top, text="最低涨幅", font=('微软雅黑', 9),
                 bg=C['bg'], fg=C['dim']).pack(side='left', padx=(0, 4))
        self._radar_min_pct = tk.StringVar(value="9.5")
        tk.Entry(top, textvariable=self._radar_min_pct, width=5,
                  font=('微软雅黑', 9)).pack(side='left')
        tk.Label(top, text="%   页数", font=('微软雅黑', 9),
                 bg=C['bg'], fg=C['dim']).pack(side='left', padx=(4, 4))
        self._radar_pages = tk.StringVar(value="5")
        tk.Entry(top, textvariable=self._radar_pages, width=4,
                  font=('微软雅黑', 9)).pack(side='left')
        tk.Label(top, text="(每页100只)", font=('微软雅黑', 8),
                 bg=C['bg'], fg=C['dim']).pack(side='left', padx=(4, 0))

        # 顶部统计 chips
        self._radar_sum_frame = tk.Frame(parent, bg=C['bg'])
        self._radar_sum_frame.pack(fill='x', pady=(0, 8))
        self._radar_sum_vars = {
            'limit_up':  tk.StringVar(value="—"),
            'avg_pct':   tk.StringVar(value="—"),
            'max_pct':   tk.StringVar(value="—"),
            'hot_codes': tk.StringVar(value="—"),
        }
        chip_items = [
            ('🎯 涨停股', 'limit_up'),
            ('📈 平均涨幅', 'avg_pct'),
            ('🚀 最高涨幅', 'max_pct'),
            ('🔥 本地有历史', 'hot_codes'),
        ]
        for label, key in chip_items:
            f = tk.Frame(self._radar_sum_frame, bg=C['card'])
            f.pack(side='left', padx=(0, 8), pady=2, ipadx=8, ipady=4)
            tk.Label(f, text=label, font=('微软雅黑', 8),
                     bg=C['card'], fg=C['dim']).pack(anchor='w')
            tk.Label(f, textvariable=self._radar_sum_vars[key],
                     font=('微软雅黑', 12, 'bold'),
                     bg=C['card'], fg=C['accent']).pack(anchor='w')

        # 左右分栏
        pw = tk.PanedWindow(parent, bg=C['bg'], sashwidth=5,
                             sashrelief='flat', orient='horizontal')
        pw.pack(fill='both', expand=True)
        lf = tk.Frame(pw, bg=C['bg'])
        rf = tk.Frame(pw, bg=C['bg'])
        pw.add(lf, minsize=560)
        pw.add(rf, minsize=280)

        # ── 左：涨幅榜 (Text widget，支持蓝字下划线代码) ──
        tk.Label(lf, text="涨幅榜（含可能涨停的股票）",
                 font=('微软雅黑', 9, 'bold'),
                 bg=C['bg'], fg=C['accent']).pack(anchor='w', pady=(0, 4))

        radar_box = tk.Frame(lf, bg=C['border'])
        radar_box.pack(fill='both', expand=True)
        self._radar_text = tk.Text(
            radar_box, font=('微软雅黑', 10), wrap='none',
            bg=C['card'], fg=C['text'],
            relief='flat', padx=8, pady=6,
            state='normal', cursor='arrow',
            selectbackground=C['acc_dark'], selectforeground='white',
            spacing1=1, spacing3=1)
        rvsb = ttk.Scrollbar(radar_box, orient='vertical',
                              command=self._radar_text.yview)
        self._radar_text.configure(yscrollcommand=rvsb.set)
        self._radar_text.grid(row=0, column=0, sticky='nsew')
        rvsb.grid(row=0, column=1, sticky='ns')
        radar_box.grid_rowconfigure(0, weight=1)
        radar_box.grid_columnconfigure(0, weight=1)

        self._radar_text.tag_config('header', foreground=C['accent'],
                                     font=('微软雅黑', 10, 'bold'))
        self._radar_text.tag_config('lu', foreground=C['red'])
        self._radar_text.tag_config('up', foreground=C.get('orange', '#ff9a3c'))
        self._radar_text.tag_config('sel_line', background=C['panel'])

        # 阻止编辑 + 行选中 + 双击 = 分析
        self._radar_text.bind('<Key>', lambda e: 'break')
        self._radar_text.bind('<Button-1>',
                                lambda e: self._radar_select_line_at(e.y))
        self._radar_text.bind('<Double-1>',
                                lambda e: self._radar_analyze_selected())

        self._radar_ctx = tk.Menu(self._radar_text, tearoff=0,
            bg=C['panel'], fg=C['text'],
            activebackground=C['acc_dark'], activeforeground='white',
            font=('微软雅黑', 9))
        self._radar_ctx.add_command(label="🔎  查看股票详情",
            command=self._radar_show_popup_selected)
        self._radar_ctx.add_separator()
        self._radar_ctx.add_command(label="🔍  分析选中（送AI）",
            command=self._radar_analyze_selected)
        self._radar_ctx.add_command(label="⭐  加入自选股",
            command=self._radar_add_to_fav)
        self._radar_text.bind('<Button-3>', self._radar_show_ctx)
        self._radar_text.bind('<Button-2>', self._radar_show_ctx)

        # 选中态
        self._radar_sel = None  # 0-based 行索引

        # ── 右：热度榜 (Text widget) ──
        tk.Label(rf, text="🔥 今日个股热度 TopN",
                 font=('微软雅黑', 9, 'bold'),
                 bg=C['bg'], fg=C['accent']).pack(anchor='w', pady=(0, 4))
        tk.Label(rf,
                 text="（涨幅榜 ∩ 本地历史）",
                 font=('微软雅黑', 8),
                 bg=C['bg'], fg=C['dim']).pack(anchor='w', pady=(0, 4))

        hot_box = tk.Frame(rf, bg=C['border'])
        hot_box.pack(fill='both', expand=True)
        self._hot_text = tk.Text(
            hot_box, font=('微软雅黑', 10), wrap='none',
            bg=C['card'], fg=C['text'],
            relief='flat', padx=8, pady=6,
            state='normal', cursor='arrow',
            selectbackground=C['acc_dark'], selectforeground='white',
            spacing1=1, spacing3=1, height=15)
        hvsb = ttk.Scrollbar(hot_box, orient='vertical',
                              command=self._hot_text.yview)
        self._hot_text.configure(yscrollcommand=hvsb.set)
        self._hot_text.grid(row=0, column=0, sticky='nsew')
        hvsb.grid(row=0, column=1, sticky='ns')
        hot_box.grid_rowconfigure(0, weight=1)
        hot_box.grid_columnconfigure(0, weight=1)

        self._hot_text.tag_config('header', foreground=C['accent'],
                                    font=('微软雅黑', 10, 'bold'))
        self._hot_text.tag_config('lu', foreground=C['red'])
        self._hot_text.tag_config('sel_line', background=C['panel'])

        self._hot_text.bind('<Key>', lambda e: 'break')
        self._hot_text.bind('<Button-1>',
                              lambda e: self._hot_select_line_at(e.y))
        self._hot_text.bind('<Double-1>',
                              lambda e: self._hot_open_popup())

        # 热度榜数据 + 选中态
        self._hot_data = []
        self._hot_sel = None

    # ─── 数据渲染 ───
    def _render_radar(self, radar_data):
        from ...widgets import attach_code_links

        T = self._radar_text
        T.delete('1.0', 'end')
        self._radar_data = radar_data or []
        self._radar_sel = None

        if not radar_data:
            self._radar_sum_vars['limit_up'].set("—")
            self._radar_sum_vars['avg_pct'].set("—")
            self._radar_sum_vars['max_pct'].set("—")
            self._radar_sum_vars['hot_codes'].set("—")
        else:
            limit_up = sum(1 for s in radar_data
                            if s.get('change_pct', 0) >= 9.7)
            pcts = [s.get('change_pct', 0) for s in radar_data]
            avg = sum(pcts) / max(1, len(pcts))
            mx  = max(pcts) if pcts else 0
            self._radar_sum_vars['limit_up'].set("{} 只".format(limit_up))
            self._radar_sum_vars['avg_pct'].set("+{:.2f}%".format(avg))
            self._radar_sum_vars['max_pct'].set("+{:.2f}%".format(mx))

        # 表头
        header = "{:<12}  {:<8}  {:>9}  {:>9}  {:>9}  {:>9}".format(
            "名称", "代码", "现价", "涨幅%", "最高", "最低")
        T.insert('end', header + '\n', 'header')
        T.insert('end', "─" * 70 + '\n', 'header')

        hidx = hist_mod.get_code_count_index()
        hit = 0
        hot_candidates = []
        for s in radar_data:
            code = str(s.get('code', '')).zfill(6)
            n_hist = hidx.get(code, 0)
            mark = " 📊" if n_hist > 0 else ""
            name = s.get('name', '') + mark
            color_tag = 'lu' if s.get('change_pct', 0) >= 9.7 else 'up'

            line = "{:<12}  {:<8}  {:>9}  {:>9}  {:>9}  {:>9}\n".format(
                name, code,
                "{:.2f}".format(s.get('price', 0)),
                "+{:.2f}%".format(s.get('change_pct', 0)),
                "{:.2f}".format(s.get('high', 0)),
                "{:.2f}".format(s.get('low', 0)))
            T.insert('end', line, color_tag)

            if n_hist > 0:
                hit += 1
                hot_candidates.append({
                    'name': s.get('name', ''), 'code': code,
                    'pct': s.get('change_pct', 0),
                    'hist': n_hist,
                })
        self._radar_sum_vars['hot_codes'].set("{} 只".format(hit))

        # 🔑 给代码加蓝字下划线 + 点击推送同花顺（项目统一实现）
        attach_code_links(T, self.app, scope='main')

        # 渲染右侧热度榜
        hot_candidates.sort(key=lambda x: (-x['hist'], -x['pct']))
        self._render_hot(hot_candidates[:20])

    def _render_hot(self, hot_list):
        from ...widgets import attach_code_links

        T = self._hot_text
        T.delete('1.0', 'end')
        self._hot_data = list(hot_list)
        self._hot_sel = None

        header = "{:>3}  {:<10}  {:<6}  {:>7}  {:>5}".format(
            "#", "名称", "代码", "今涨", "历史")
        T.insert('end', header + '\n', 'header')
        T.insert('end', "─" * 42 + '\n', 'header')

        for rank, st in enumerate(hot_list, 1):
            color_tag = 'lu' if st['pct'] >= 9.7 else ''
            line = "{:>3}  {:<10}  {:<6}  {:>7}  {:>5}\n".format(
                rank, st['name'], st['code'],
                "+{:.1f}%".format(st['pct']),
                "{}次".format(st['hist']))
            if color_tag:
                T.insert('end', line, color_tag)
            else:
                T.insert('end', line)

        attach_code_links(T, self.app, scope='main')

    # ─── 行选中（左：涨幅榜） ───
    def _radar_select_line_at(self, y):
        T = self._radar_text
        idx = T.index("@0,{}".format(y))
        line_no = int(idx.split('.')[0])
        T.tag_remove('sel_line', '1.0', 'end')
        # 跳过表头（第1行表头、第2行分隔线，数据从第3行开始）
        if line_no < 3:
            self._radar_sel = None
            return
        data_idx = line_no - 3
        if 0 <= data_idx < len(self._radar_data):
            self._radar_sel = data_idx
            T.tag_add('sel_line', '{}.0'.format(line_no),
                       '{}.end+1c'.format(line_no))
            # 同步通知浮窗
            s = self._radar_data[data_idx]
            try:
                self.app.notify_stock_focus(
                    str(s.get('code', '')).zfill(6), s.get('name', ''))
            except Exception:
                pass  # 浮窗通知失败不影响雷达操作

    def _radar_get_selected(self):
        """返回当前选中股票 dict，未选中返回 None"""
        if self._radar_sel is None:
            return None
        if 0 <= self._radar_sel < len(self._radar_data):
            return self._radar_data[self._radar_sel]
        return None

    def _radar_show_popup_selected(self):
        s = self._radar_get_selected()
        if not s:
            return
        self.app.show_stock_popup(
            str(s.get('code', '')).zfill(6), s.get('name', ''))

    def _radar_show_ctx(self, e):
        self._radar_select_line_at(e.y)
        try:
            self._radar_ctx.tk_popup(e.x_root, e.y_root)
        finally:
            self._radar_ctx.grab_release()

    def _radar_analyze_selected(self):
        s = self._radar_get_selected()
        if not s:
            messagebox.showinfo("提示", "请先选中要分析的股票"); return
        try:
            single = self.app.tabs.get('SingleTab')
            if not single:
                return
            name = s.get('name', '')
            code = str(s.get('code', '')).zfill(6)
            for i in range(self.app.nb.index('end')):
                txt = self.app.nb.tab(i, 'text') or ""
                if '单股' in txt or 'Single' in txt.lower():
                    self.app.nb.select(i); break
            if hasattr(single, 'name_var'): single.name_var.set(name)
            if hasattr(single, 'code_var'): single.code_var.set(code)
            if hasattr(single, 'trigger_search'): single.trigger_search()
        except Exception:
            pass  # 跳转分析失败不影响当前操作

    def _radar_add_to_fav(self):
        s = self._radar_get_selected()
        added = 0
        if s:
            name = s.get('name', '')
            code = str(s.get('code', '')).zfill(6)
            if cfg_mod.add_favorite(name, code, tag="涨停雷达"):
                added += 1
        if added:
            bus.emit(Events.FAVORITES_UPDATED)
        messagebox.showinfo("完成", "已添加 {} 只到自选股".format(added))

    # ─── 行选中（右：热度榜） ───
    def _hot_select_line_at(self, y):
        T = self._hot_text
        idx = T.index("@0,{}".format(y))
        line_no = int(idx.split('.')[0])
        T.tag_remove('sel_line', '1.0', 'end')
        if line_no < 3:
            self._hot_sel = None
            return
        data_idx = line_no - 3
        if 0 <= data_idx < len(self._hot_data):
            self._hot_sel = data_idx
            T.tag_add('sel_line', '{}.0'.format(line_no),
                       '{}.end+1c'.format(line_no))
            st = self._hot_data[data_idx]
            try:
                self.app.notify_stock_focus(st['code'], st['name'])
            except Exception:
                pass  # 浮窗通知失败不影响热度榜操作

    def _hot_open_popup(self):
        if self._hot_sel is None:
            return
        if 0 <= self._hot_sel < len(self._hot_data):
            st = self._hot_data[self._hot_sel]
            self.app.show_stock_popup(st['code'], st['name'])

    # ─── 兼容旧 API：sector_data.py 里调用过这俩 ───
    def _clear_radar_views(self):
        """供 SectorDataMixin 刷新前清空两个雷达视图。"""
        try:
            self._render_radar([])
        except Exception:
            pass  # 清空视图失败不影响刷新

    # ─── 龙头梯队左键 / 右键 ───
    def _ladder_left_click_follow(self, event):
        """v9.9.6：左键单击 → 通知浮窗刷新（浮窗永远跟随主程序）"""
        text_utils.left_click_follow(event, self._ladder_text, self.app)

    def _ladder_show_ctx(self, event):
        try:
            self._ladder_click_idx = self._ladder_text.index(
                "@{},{}".format(event.x, event.y))
        except tk.TclError:
            self._ladder_click_idx = None
        try:
            self._ladder_ctx.tk_popup(event.x_root, event.y_root)
        finally:
            self._ladder_ctx.grab_release()

    def _ladder_show_stock_popup(self):
        idx = getattr(self, '_ladder_click_idx', None) or self._ladder_text.index('insert')
        try:
            ln = idx.split('.')[0]
            search_text = self._ladder_text.get(
                "{}.0".format(ln), "{}.end".format(ln))
        except tk.TclError:
            search_text = ""
        code, name = text_utils.extract_code_and_name(search_text)
        if not code:
            messagebox.showinfo("提示", "未识别到股票代码"); return
        self.app.show_stock_popup(code, name)

    def _analyze_leaders(self):
        if not self._cur_sector or not self._cur_stocks:
            messagebox.showinfo("提示", "请先选择一个板块"); return
        ladder = sector_core.identify_ladder(self._cur_stocks)
        leaders = ladder.get('leaders', [])[:3]
        if not leaders:
            messagebox.showinfo("提示", "本板块无明显龙头"); return
        single = self.app.tabs.get('SingleTab')
        if not single: return
        for i in range(self.app.nb.index('end')):
            txt = self.app.nb.tab(i, 'text') or ""
            if '单股' in txt or 'Single' in txt.lower():
                self.app.nb.select(i); break
        if hasattr(single, 'name_var'):
            single.name_var.set(leaders[0].get('name', ''))
        if hasattr(single, 'code_var'):
            single.code_var.set(leaders[0].get('code', ''))
        if hasattr(single, 'trigger_search'):
            single.trigger_search()
