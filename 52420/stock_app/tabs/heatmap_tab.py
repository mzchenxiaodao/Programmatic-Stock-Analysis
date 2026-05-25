"""
板块仪表盘 Tab — 深色金融数据大屏

v11.5: 业务逻辑拆分到 services/heatmap_service.py
"""
import math
import threading
import tkinter as tk
from tkinter import ttk, messagebox
from ..tabs.base import BaseTab
from ..core.theme import get as theme
from ..core.data_logger import data_logger
from ..core.dashboard_charts import (
    draw_donut, draw_donut_legend, draw_radar, draw_hbar,
    draw_gauge, draw_matrix, draw_pie,
    C_BG, C_CARD, C_BORDER, C_BLUE, C_CYAN, C_PURPLE,
    C_ORANGE, C_YELLOW, C_GREEN, C_RED_SOFT, C_RED,
    C_DIM, C_TEXT, C_WHITE, C_GLOW, CHART_COLORS,
)
from ..app.state import state
from ..services.heatmap_service import HeatmapService

CARD_PADX = 8
CARD_PADY = 6
CARD_INNER_PAD = 8


def _card_bg(cv):
    w = cv.winfo_width()
    h = cv.winfo_height()
    if w > 2 and h > 2:
        cv.create_rectangle(0, 0, w, h, fill=C_CARD, outline=C_BORDER, width=1)
        cv.create_line(2, 1, w - 2, 1, fill="#1e3a5f", width=1)


class HeatmapTab(BaseTab):
    title = "板块热力图"

    def __init__(self, app):
        super().__init__(app)
        self._svc = HeatmapService()
        self._sectors = []
        self._sector_type = "concept"
        self._loading = False
        self._stats = {}
        self._selected_sector = None
        self._charts = {}
        self._result = None  # 后台线程共享结果

    def build(self, parent):
        body = tk.Frame(parent, bg=C_BG)
        body.pack(fill='both', expand=True)

        # ── 工具栏 ──
        toolbar = tk.Frame(body, bg="#0a1020", height=40)
        toolbar.pack(fill='x')
        toolbar.pack_propagate(False)

        tk.Label(toolbar, text="  板块仪表盘", font=('微软雅黑', 11, 'bold'),
                 bg="#0a1020", fg=C_BLUE).pack(side='left', padx=(8, 0))

        self._hm_type = tk.StringVar(value="concept")
        for val, text in [("concept", "概念"), ("industry", "行业")]:
            is_sel = (val == "concept")
            tk.Radiobutton(
                toolbar, text=text, variable=self._hm_type, value=val,
                font=('微软雅黑', 9, 'bold' if is_sel else 'normal'),
                bg="#0f1a30" if is_sel else "#0a1020",
                fg=C_BLUE if is_sel else C_DIM,
                selectcolor="#0f1a30", activebackground="#0a1020",
                activeforeground=C_BLUE, command=self._switch_type,
                indicatoron=False, padx=10, pady=4, relief='flat',
            ).pack(side='left', padx=(0, 2))

        tk.Button(
            toolbar, text="刷新", font=('微软雅黑', 9),
            bg="#0f2040", fg=C_BLUE, activebackground="#153060",
            activeforeground=C_CYAN, relief='flat', padx=12, pady=3,
            cursor='hand2', command=lambda: self._do_refresh(force=True),
        ).pack(side='left', padx=(12, 0))

        # API 测试按钮
        tk.Button(
            toolbar, text="测试API", font=('微软雅黑', 9),
            bg="#1a0f20", fg=C_PURPLE, activebackground="#2a1040",
            activeforeground=C_PURPLE, relief='flat', padx=8, pady=3,
            cursor='hand2', command=self._test_api,
        ).pack(side='left', padx=(6, 0))

        # 手动加载按钮 (兜底)
        tk.Button(
            toolbar, text="手动加载", font=('微软雅黑', 9),
            bg="#0f2010", fg=C_GREEN, activebackground="#104020",
            activeforeground=C_GREEN, relief='flat', padx=8, pady=3,
            cursor='hand2', command=self._manual_load,
        ).pack(side='left', padx=(6, 0))

        self._hm_status = tk.Label(toolbar, text="等待加载...", font=('微软雅黑', 8),
                                    bg="#0a1020", fg=C_DIM)
        self._hm_status.pack(side='right', padx=12)
        self._source_label = tk.Label(toolbar, text="", font=('微软雅黑', 8),
                                       bg="#0a1020", fg=C_YELLOW)
        self._source_label.pack(side='right', padx=(0, 4))

        # ── 可滚动区域（窗口小时滚动，全屏时占满） ──
        scroll_canvas = tk.Canvas(body, bg=C_BG, highlightthickness=0)
        scrollbar = ttk.Scrollbar(body, orient='vertical', command=scroll_canvas.yview)
        scroll_frame = tk.Frame(scroll_canvas, bg=C_BG)

        scroll_frame.bind("<Configure>",
                           lambda e: scroll_canvas.configure(scrollregion=scroll_canvas.bbox("all")))
        scroll_canvas.create_window((0, 0), window=scroll_frame, anchor='nw', tags='inner')
        scroll_canvas.configure(yscrollcommand=scrollbar.set)
        scrollbar.pack(side='right', fill='y')
        scroll_canvas.pack(side='left', fill='both', expand=True)

        # 让 scroll_frame 宽度跟随 scroll_canvas 变化
        def _on_canvas_configure(event):
            scroll_canvas.itemconfig('inner', width=event.width)
        scroll_canvas.bind("<Configure>", _on_canvas_configure)

        def _on_mousewheel(event):
            scroll_canvas.yview_scroll(int(-1 * (event.delta / 120)), "units")
        scroll_canvas.bind_all("<MouseWheel>", _on_mousewheel, add='+')

        self._scroll_frame = scroll_frame

        # ── 图表卡片 ──
        self._build_dashboard(scroll_frame)

        # 不自动加载 — 只有点击"手动加载"或"刷新"才加载
        self._hm_status.config(text="请手动加载数据")

    # ═══════════════════════════════════════
    # API 测试功能
    # ═══════════════════════════════════════

    def _test_api(self):
        """测试 API 连接,弹窗显示结果。"""
        self._hm_status.config(text="正在测试 API...")
        data_logger.info("dashboard", "用户触发 API 测试")

        def _worker():
            result = HeatmapService.test_api("concept", top_n=5)
            state.ui_queue.put(lambda r=result: self._show_test_result(r))

        threading.Thread(target=_worker, daemon=True).start()

    def _show_test_result(self, result):
        """弹窗显示 API 测试结果。"""
        if result["ok"]:
            msg = (
                f"API 连接正常\n\n"
                f"返回板块数: {result['count']}\n"
                f"响应时间: {result['time_ms']}ms\n"
                f"示例数据: {result['sample']}\n\n"
                f"数据来源: 东方财富 push2.eastmoney.com"
            )
            messagebox.showinfo("API 测试结果", msg, parent=self.app.root)
            self._hm_status.config(text=f"API 正常 ({result['time_ms']}ms)")
            data_logger.info("dashboard", f"API 测试成功: {result['count']}条, {result['time_ms']}ms")
        else:
            msg = (
                f"API 连接失败\n\n"
                f"错误信息: {result['error']}\n"
                f"耗时: {result['time_ms']}ms\n\n"
                f"请检查:\n"
                f"1. 网络连接是否正常\n"
                f"2. 是否在交易时间\n"
                f"3. 东方财富网站能否打开"
            )
            messagebox.showerror("API 测试结果", msg, parent=self.app.root)
            self._hm_status.config(text=f"API 失败: {result['error'][:30]}")
            data_logger.error("dashboard", f"API 测试失败: {result['error']}")

    # ═══════════════════════════════════════
    # 图表卡片布局
    # ═══════════════════════════════════════

    def _build_dashboard(self, parent):
        # 第一行：3 个等宽图表，各占 1/3 高度
        row1 = tk.Frame(parent, bg=C_BG)
        row1.pack(fill='both', expand=True, padx=CARD_PADX, pady=(CARD_PADY, CARD_PADY))
        self._charts['donut'] = self._make_chart_card(row1, "涨跌分布")
        self._charts['gauge'] = self._make_chart_card(row1, "市场强度")
        self._charts['radar'] = self._make_chart_card(row1, "板块强度雷达")

        # 第二行：3 个等宽图表，各占 1/3 高度
        row2 = tk.Frame(parent, bg=C_BG)
        row2.pack(fill='both', expand=True, padx=CARD_PADX, pady=(CARD_PADY, CARD_PADY))
        self._charts['hbar'] = self._make_chart_card(row2, "涨幅 Top 10")
        self._charts['pie'] = self._make_chart_card(row2, "热门板块占比")
        self._charts['matrix'] = self._make_chart_card(row2, "板块强弱矩阵")

        # 第三行：板块详情占满整个底部（占比更大）
        row3 = tk.Frame(parent, bg=C_BG)
        row3.pack(fill='both', expand=True, padx=CARD_PADX, pady=(CARD_PADY, CARD_PADY))
        self._build_drilldown_card(row3)

    def _make_chart_card(self, parent, title):
        outer = tk.Frame(parent, bg=C_CARD, highlightbackground=C_BORDER,
                          highlightthickness=1)
        outer.pack(side='left', fill='both', expand=True, padx=(0, CARD_PADX))
        hdr = tk.Frame(outer, bg=C_CARD)
        hdr.pack(fill='x', padx=CARD_INNER_PAD, pady=(CARD_INNER_PAD, 0))
        tk.Label(hdr, text=title, font=('微软雅黑', 9, 'bold'),
                 bg=C_CARD, fg=C_CYAN).pack(side='left')
        cv = tk.Canvas(outer, bg=C_CARD, highlightthickness=0)
        cv.pack(fill='both', expand=True, padx=CARD_INNER_PAD,
                pady=(4, CARD_INNER_PAD))
        return cv

    def _build_drilldown_card(self, parent):
        outer = tk.Frame(parent, bg=C_CARD, highlightbackground=C_BORDER,
                          highlightthickness=1)
        outer.pack(fill='both', expand=True)
        hdr = tk.Frame(outer, bg=C_CARD)
        hdr.pack(fill='x', padx=CARD_INNER_PAD, pady=(CARD_INNER_PAD, 0))
        tk.Label(hdr, text="板块详情 (点击矩阵/排行选择板块)",
                 font=('微软雅黑', 9, 'bold'), bg=C_CARD, fg=C_CYAN).pack(side='left')
        self._drill_title = tk.Label(hdr, text="", font=('微软雅黑', 9),
                                      bg=C_CARD, fg=C_YELLOW)
        self._drill_title.pack(side='left', padx=(8, 0))

        style = ttk.Style()
        style.configure("Dash.Treeview", background=C_CARD, foreground=C_TEXT,
                         fieldbackground=C_CARD, borderwidth=0, font=('微软雅黑', 9))
        style.configure("Dash.Treeview.Heading", background="#0a1020", foreground=C_BLUE,
                         font=('微软雅黑', 9, 'bold'), borderwidth=0)
        style.map("Dash.Treeview", background=[('selected', '#0f2040')],
                   foreground=[('selected', C_CYAN)])

        cols = ("rank", "code", "name", "pct", "amount", "status")
        self._drill_tree = ttk.Treeview(outer, columns=cols, show='headings',
                                         height=20, style="Dash.Treeview")
        for col, txt, w, anchor in [
            ("rank", "#", 50, 'center'), ("code", "代码", 100, 'center'),
            ("name", "名称", 180, 'w'), ("pct", "涨幅%", 100, 'center'),
            ("amount", "成交额", 120, 'center'), ("status", "状态", 100, 'center'),
        ]:
            self._drill_tree.heading(col, text=txt, anchor=anchor)
            self._drill_tree.column(col, width=w, anchor=anchor)

        scroll = ttk.Scrollbar(outer, orient='vertical', command=self._drill_tree.yview)
        self._drill_tree.configure(yscrollcommand=scroll.set)
        self._drill_tree.pack(side='left', fill='both', expand=True,
                               padx=(CARD_INNER_PAD, 0), pady=CARD_INNER_PAD)
        scroll.pack(side='right', fill='y', padx=(0, CARD_INNER_PAD), pady=CARD_INNER_PAD)
        self._drill_tree.tag_configure('up', foreground=C_RED_SOFT)
        self._drill_tree.tag_configure('down', foreground=C_GREEN)
        self._drill_tree.tag_configure('limit_up', foreground=C_YELLOW)
        self._drill_tree.tag_configure('strong', foreground=C_ORANGE)

    # ═══════════════════════════════════════
    # 数据加载 (核心流程)
    # ═══════════════════════════════════════

    def _start_initial_load(self):
        """首次加载 — 直接用本地数据库数据，不自动调 API。"""
        self._hm_status.config(text="加载本地数据...")
        data_logger.info("dashboard", "首次加载，使用本地数据")

        def _worker():
            try:
                db_data = self._svc.load_from_db(self._sector_type, 200)
                if db_data:
                    self._result = (db_data, "db")
                    data_logger.info("dashboard", f"本地数据加载成功: {len(db_data)} 条")
                else:
                    self._hm_status.config(text="本地无数据，从网络加载...")
                    data, source = self._svc.load_data(self._sector_type, 200, force_refresh=True)
                    self._result = (data, source) if data else ({"error": "加载失败"}, "error")
            except Exception as e:
                self._result = ({"error": str(e)}, "error")

        threading.Thread(target=_worker, daemon=True).start()
        self._poll_result()

    def _manual_load(self):
        """手动加载 (兜底): 直接调 API 并渲染。"""
        self._hm_status.config(text="手动加载中...")
        data_logger.info("dashboard", "手动加载触发")
        try:
            data, source = self._svc.load_data(self._sector_type, 200, force_refresh=True)
            if isinstance(data, list) and data:
                self._sectors = data
                self._loading = False
                self._hm_status.config(text=f"手动加载成功: {len(data)} 板块")
                self._compute_stats()
                self._render_all_charts()
                data_logger.info("dashboard", f"手动加载成功: {len(data)} 条")
            elif isinstance(data, dict) and "error" in data:
                self._loading = False
                self._hm_status.config(text=f"手动加载失败: {data['error']}")
            else:
                self._loading = False
                self._hm_status.config(text="手动加载: 无数据")
        except Exception as e:
            self._loading = False
            self._hm_status.config(text=f"手动加载异常: {e}")
            data_logger.error("dashboard", f"手动加载异常: {e}")

    def _switch_type(self):
        self._sector_type = self._hm_type.get()
        self._do_refresh(force=True)

    def _do_refresh(self, force=False):
        """核心刷新: 后台线程加载,主线程轮询结果。"""
        if self._loading:
            return
        self._loading = True
        self._result = None

        if force:
            self._hm_status.config(text="正在同步最新数据...")
            self._svc.clear_cache()
        else:
            self._hm_status.config(text="正在加载...")

        data_logger.info("dashboard", f"开始加载 (force={force})")

        def _worker():
            try:
                data, source = self._svc.load_data(self._sector_type, 200, force_refresh=force)
                self._result = (data, source) if data else ({"error": "加载失败"}, "error")
                data_logger.info("dashboard",
                    f"数据返回: source={source}, count={len(data) if isinstance(data,list) else 'N/A'}")
            except Exception as e:
                self._result = ({"error": str(e)}, "error")
                data_logger.error("dashboard", f"加载异常: {e}")

        threading.Thread(target=_worker, daemon=True).start()
        self._poll_result()

    def _poll_result(self):
        """主线程轮询: 检查后台线程是否完成。"""
        if self._result is not None:
            data, source = self._result
            self._result = None
            self._on_data(data, source)
        elif self._loading:
            # 还在加载,500ms 后再查
            self.app.root.after(500, self._poll_result)

    def _on_data(self, sectors, source="api"):
        """数据到达回调 (主线程)。"""
        self._loading = False
        data_logger.info("dashboard",
            f"_on_data 收到: source={source}, "
            f"type={type(sectors).__name__}, "
            f"is_error={isinstance(sectors, dict) and 'error' in sectors}")

        if isinstance(sectors, dict) and "error" in sectors:
            self._hm_status.config(text=f"加载失败: {sectors['error']}")
            self._source_label.config(text="当前使用离线缓存数据", fg=C_YELLOW)
            data_logger.warning("dashboard", f"加载失败: {sectors['error']}")
            return

        self._sectors = sectors or []
        if not self._sectors:
            self._hm_status.config(text="无数据 (非交易时间?)")
            data_logger.warning("dashboard", "数据为空")
            return

        src_text = {"api": "最新", "cache": "缓存命中", "db": "离线缓存"}.get(source, "")
        count = len(self._sectors)
        self._hm_status.config(text=f"{count} 板块 | {src_text}")
        self._source_label.config(
            text="离线缓存" if source == "db" else ("缓存" if source == "cache" else ""),
            fg=C_YELLOW if source == "db" else C_DIM)

        last = self._svc.get_last_update_time()
        if last:
            self._hm_status.config(text=f"{count} 板块 | {src_text} | {last[11:19] if len(last) > 19 else last}")

        data_logger.info("dashboard", f"数据就绪: {count} 板块, source={source}")

        # 计算统计 + 直接渲染
        try:
            self._compute_stats()
            self._render_all_charts()
            data_logger.info("dashboard", "渲染完成")
        except Exception as e:
            self._hm_status.config(text=f"渲染出错: {e}")
            data_logger.error("dashboard", f"渲染异常: {e}")
            import traceback; traceback.print_exc()

    # ═══════════════════════════════════════
    # 统计计算
    # ═══════════════════════════════════════

    def _compute_stats(self):
        """委托给 HeatmapService 计算统计数据。"""
        self._stats = HeatmapService.compute_stats(self._sectors)

    # ═══════════════════════════════════════
    # 渲染所有图表
    # ═══════════════════════════════════════

    def _render_all_charts(self):
        if not self._stats:
            return
        try:
            self._render_donut()
            self._render_gauge()
            self._render_radar()
            self._render_hbar()
            self._render_pie()
            self._render_matrix()
            data_logger.info("dashboard", "6 个图表渲染完成")
        except Exception as e:
            self._hm_status.config(text=f"渲染出错: {e}")
            data_logger.error("dashboard", f"渲染异常: {e}")

    def _render_donut(self):
        cv = self._charts['donut']
        cv.delete("all")
        _card_bg(cv)
        w, h = cv.winfo_width(), cv.winfo_height()
        if w < 50 or h < 50:
            return
        ranges = self._stats.get("ranges", {})
        data = [
            ("大跌", ranges.get("下跌", 0), "#e63946"),
            ("小跌", ranges.get("小跌", 0), "#51cf66"),
            ("平盘", ranges.get("平盘", 0), C_DIM),
            ("小涨", ranges.get("小涨", 0), "#339af0"),
            ("中涨", ranges.get("中涨", 0), "#ff9a3c"),
            ("大涨", ranges.get("大涨", 0), C_YELLOW),
        ]
        data = [(l, v, c) for l, v, c in data if v > 0]
        cx, cy = w // 3, h // 2
        r = min(w // 3, h // 2) - 20
        draw_donut(cv, cx, cy, r, data, title=f"{self._stats['total']}板块")
        draw_donut_legend(cv, cx + r + 20, cy - 40, data, max_cols=1)

    def _render_gauge(self):
        cv = self._charts['gauge']
        cv.delete("all")
        _card_bg(cv)
        w, h = cv.winfo_width(), cv.winfo_height()
        if w < 50 or h < 50:
            return
        score = self._stats.get("score", 50)
        color = C_GREEN if score < 30 else C_YELLOW if score < 50 else C_ORANGE if score < 70 else C_RED_SOFT
        cx, cy = w // 2, h // 2 + 10
        r = min(w // 2, h // 2) - 25
        draw_gauge(cv, cx, cy, r, score, max_val=100, title="综合强度", color=color)
        cv.create_text(20, h - 30, text=f"上涨: {self._stats['up']}",
                        font=('微软雅黑', 8), fill=C_RED_SOFT, anchor='w')
        cv.create_text(w // 2, h - 30, text=f"下跌: {self._stats['down']}",
                        font=('微软雅黑', 8), fill=C_GREEN, anchor='center')
        cv.create_text(w - 20, h - 30, text=f"平盘: {self._stats['flat']}",
                        font=('微软雅黑', 8), fill=C_DIM, anchor='e')

    def _render_radar(self):
        cv = self._charts['radar']
        cv.delete("all")
        _card_bg(cv)
        w, h = cv.winfo_width(), cv.winfo_height()
        if w < 50 or h < 50:
            return
        labels = self._stats.get("radar_labels", [])
        values = self._stats.get("radar_values", [])
        if not labels:
            return
        cx, cy = w // 2, h // 2 + 5
        r = min(w, h) // 2 - 30
        draw_radar(cv, cx, cy, r, labels, values, color=C_BLUE)

    def _render_hbar(self):
        cv = self._charts['hbar']
        cv.delete("all")
        _card_bg(cv)
        w, h = cv.winfo_width(), cv.winfo_height()
        if w < 50 or h < 50:
            return
        top10 = self._stats.get("top10", [])
        data = [(s.get("name", "")[:6], s.get("change_pct", 0) or 0) for s in top10]
        draw_hbar(cv, 12, 12, w - 24, h - 24, data, bar_color=C_ORANGE)

    def _render_pie(self):
        cv = self._charts['pie']
        cv.delete("all")
        _card_bg(cv)
        w, h = cv.winfo_width(), cv.winfo_height()
        if w < 50 or h < 50:
            return
        top5 = self._stats.get("top10", [])[:7]
        if not top5:
            return
        data = [(s.get("name", "")[:4], abs(s.get("amount", 0) or 0),
                 CHART_COLORS[i % len(CHART_COLORS)])
                for i, s in enumerate(top5)]
        cx, cy = w // 2, h // 2 + 5
        r = min(w, h) // 2 - 25
        draw_pie(cv, cx, cy, r, data)

    def _render_matrix(self):
        cv = self._charts['matrix']
        cv.delete("all")
        _card_bg(cv)
        w, h = cv.winfo_width(), cv.winfo_height()
        if w < 50 or h < 50:
            return
        sorted_sectors = self._stats.get("sorted", [])
        data = []
        for s in sorted_sectors[:40]:
            pct = s.get("change_pct", 0) or 0
            color = self._pct_to_color(pct)
            data.append((s.get("name", ""), pct, color))
        draw_matrix(cv, 4, 4, w - 8, h - 8, data, cols=max(4, w // 60))
        cv.bind("<Button-1>", lambda e: self._on_matrix_click(e, data))

    def _pct_to_color(self, pct):
        if pct >= 5:
            return "#c0392b"
        elif pct >= 3:
            return "#b85c2f"
        elif pct >= 1.5:
            return "#7d5a3c"
        elif pct >= 0.5:
            return "#3d5a5a"
        elif pct >= 0:
            return "#1a3a4a"
        elif pct >= -1:
            return "#1a4a3a"
        elif pct >= -3:
            return "#1a5a3a"
        else:
            return "#1a6a3a"

    def _on_matrix_click(self, event, data):
        w = event.widget.winfo_width()
        cols = max(4, w // 60)
        cell_w = max(20, (w - 16) // cols - 2)
        cell_h = max(16, 22)
        col = max(0, (event.x - 4) // (cell_w + 2))
        row = max(0, (event.y - 4) // (cell_h + 2))
        idx = row * cols + col
        if 0 <= idx < len(data):
            name = data[idx][0]
            for s in self._sectors:
                if s.get("name", "") == name:
                    self._load_drilldown(s)
                    break

    # ═══════════════════════════════════════
    # 成分股下钻
    # ═══════════════════════════════════════

    def _load_drilldown(self, sector):
        name = sector.get("name", "")
        code = sector.get("code", "")
        pct = sector.get("change_pct", 0)
        self._selected_sector = sector
        self._drill_title.config(text=f">> {name} ({pct:+.2f}%)")
        data_logger.info("dashboard", f"下钻: {name} ({code})")

        def _worker():
            stocks = self._svc.load_sector_detail(code, 30)
            state.ui_queue.put(lambda s=stocks: self._render_drilldown(s))

        threading.Thread(target=_worker, daemon=True).start()

    def _render_drilldown(self, stocks):
        tree = self._drill_tree
        for i in tree.get_children():
            tree.delete(i)
        if isinstance(stocks, dict) and "error" in stocks:
            return
        status_map = {
            "yizi ban": "一字板", "zhangting": "涨停", "zhaban": "炸板",
            "chonggao huiluo": "冲高回落", "qiangshi": "强势",
            "shangzhang": "上涨", "xiedie": "跌停", "xiadie": "下跌",
        }
        for idx, s in enumerate((stocks or [])[:30], 1):
            pct = s.get("change_pct", 0) or 0
            status = s.get("status", "")
            if pct >= 9.5:
                tag = 'limit_up'
            elif pct >= 5:
                tag = 'strong'
            elif pct > 0:
                tag = 'up'
            else:
                tag = 'down'
            amount = s.get("amount", 0) or 0
            amount_str = f"{amount / 1e8:.1f}亿" if amount >= 1e8 else f"{amount / 1e4:.0f}万" if amount >= 1e4 else "-"
            tree.insert('', 'end', values=(
                idx, s.get("code", ""), s.get("name", ""),
                f"{pct:+.2f}%", amount_str, status_map.get(status, status),
            ), tags=(tag,))
