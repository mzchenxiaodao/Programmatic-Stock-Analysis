"""
CommandPalette — 全局命令面板（Ctrl+K）

类 VSCode 命令面板：
  • 输入 6 位代码      → 弹股票浮窗
  • 输入中文/拼音前缀  → 模糊搜自选股 + 历史记录
  • 输入特殊命令       → 切换 tab / 执行动作
      :ai      → 跳到 AI 分析
      :batch   → 跳到批量分析
      :hist    → 跳到历史记录
      :radar   → 跳到涨停雷达
      :fav     → 跳到我的板块
      :report  → 跳到复盘日报
      :lhb     → 跳到龙虎榜
      :chart   → 当前选中股的分时图

设计：
  • 单例，由 App 持有
  • Tk Toplevel + Entry + Listbox，无外部依赖
  • Esc / 失焦 → 关闭
  • Enter → 执行
  • 上下箭头 → 切换候选
"""
import re
import tkinter as tk

from ..core.theme import get as theme
from ..core import config as cfg_mod
from ..core import history as hist_mod


_CODE_RE = re.compile(r'^\d{6}$')


# 内建命令表 — (key, label, action_kw)
_COMMANDS = [
    (':ai',     '🤖 切到单股搜索 (AI 分析)',    'goto_single'),
    (':batch',  '📊 切到批量分析',              'goto_batch'),
    (':fav',    '🗂️ 切到我的板块',              'goto_fav'),
    (':replay', '🎯 切到复盘中心',              'goto_replay'),
    (':sector', '🏭 切到板块分析',              'goto_sector'),
    (':radar',  '📡 切到板块分析 / 涨停雷达',   'goto_sector'),
    (':hist',   '📜 切到历史记录',              'goto_history'),
    (':api',    '🔑 切到 API 管理',             'goto_api'),
    (':prompt', '📝 切到提示词',                'goto_prompt'),
    (':setting','⚙️ 切到设置',                  'goto_settings'),
    (':lhb',    '🐉 切到龙虎榜',                'goto_lhb'),
    (':chart',  '📈 打开当前股票的分时图',      'open_chart'),
    (':report', '📋 切到复盘中心 / 复盘日报',   'goto_replay'),
]


class CommandPalette:
    """单例命令面板。由 App 在启动时构造，键盘绑定到 Ctrl+K。"""

    def __init__(self, app):
        self.app = app
        self.root = app.root
        self._win = None
        self._entry = None
        self._listbox = None
        self._candidates = []  # [(display, action_fn), ...]
        self._cur_focused_code = None  # 由 notify_stock_focus hook 进来

    def remember_focused(self, code, name=None):
        """让 App 在 notify_stock_focus 时调用，用于 :chart 等命令"""
        if code:
            self._cur_focused_code = (str(code).zfill(6),
                                       name or '')

    # ─── 显示 ──────────────────────────────
    def open(self):
        if self._win is not None and self._win.winfo_exists():
            try:
                self._win.deiconify()
                self._entry.focus_set()
                self._entry.select_range(0, 'end')
            except Exception:
                pass
            return
        self._build()
        self._entry.focus_set()
        self._refresh_candidates("")

    def close(self):
        if self._win is not None and self._win.winfo_exists():
            try:
                self._win.destroy()
            except Exception:
                pass
        self._win = None

    # ─── 构建 UI ──────────────────────────
    def _build(self):
        C = theme()
        w = tk.Toplevel(self.root)
        w.title("命令面板")
        w.configure(bg=C['border'])
        w.overrideredirect(True)
        try:
            w.attributes('-topmost', True)
        except Exception:
            pass

        # 居中 + 上 1/4 处
        try:
            sw = self.root.winfo_screenwidth()
            sh = self.root.winfo_screenheight()
        except Exception:
            sw, sh = 1366, 768
        W, H = 600, 380
        x = (sw - W) // 2
        y = sh // 4
        w.geometry("{}x{}+{}+{}".format(W, H, x, y))

        inner = tk.Frame(w, bg=C['panel'])
        inner.pack(fill='both', expand=True, padx=1, pady=1)

        # 输入框
        top = tk.Frame(inner, bg=C['panel'])
        top.pack(fill='x', padx=12, pady=10)
        tk.Label(top, text="⌘", font=('微软雅黑', 14),
                 bg=C['panel'], fg=C['accent']).pack(side='left', padx=(0, 8))
        self._entry = tk.Entry(top, font=('微软雅黑', 13),
                                bg=C['card'], fg=C['text'],
                                insertbackground='white',
                                relief='flat')
        self._entry.pack(side='left', fill='x', expand=True, ipady=4)
        self._entry.bind('<KeyRelease>', self._on_key)
        self._entry.bind('<Return>', lambda e: self._execute_selected())
        self._entry.bind('<Escape>', lambda e: self.close())
        self._entry.bind('<Down>', lambda e: self._move_sel(+1))
        self._entry.bind('<Up>',   lambda e: self._move_sel(-1))

        # 候选列表
        list_frame = tk.Frame(inner, bg=C['panel'])
        list_frame.pack(fill='both', expand=True, padx=12, pady=(0, 8))
        self._listbox = tk.Listbox(list_frame,
                                     font=('微软雅黑', 10),
                                     bg=C['card'], fg=C['text'],
                                     selectbackground=C['accent'],
                                     selectforeground='white',
                                     relief='flat',
                                     activestyle='none',
                                     highlightthickness=0)
        self._listbox.pack(fill='both', expand=True)
        self._listbox.bind('<Double-Button-1>',
                            lambda e: self._execute_selected())

        # 提示行
        tip = tk.Label(inner,
            text="↑↓ 选择 · Enter 执行 · Esc 关闭 · 输入「:」查看命令列表",
            font=('微软雅黑', 8), bg=C['panel'], fg=C['dim'])
        tip.pack(side='bottom', fill='x', padx=12, pady=(0, 8))

        # 失焦自动关闭
        w.bind('<FocusOut>',
                lambda e: self._win.after(150, self._maybe_close_on_blur))

        self._win = w

    def _maybe_close_on_blur(self):
        try:
            if self._win and self._win.winfo_exists() and \
               self.root.focus_get() is None or \
               (self.root.focus_get() is not None and
                str(self.root.focus_get()).startswith(str(self._win)) is False):
                self.close()
        except Exception:
            pass

    # ─── 候选生成 ──────────────────────────
    def _on_key(self, event):
        if event.keysym in ('Up', 'Down', 'Return', 'Escape'):
            return
        q = self._entry.get().strip()
        self._refresh_candidates(q)

    def _refresh_candidates(self, q):
        cands = self._build_candidates(q)
        self._candidates = cands
        self._listbox.delete(0, 'end')
        for display, _ in cands[:30]:
            self._listbox.insert('end', display)
        if cands:
            self._listbox.selection_clear(0, 'end')
            self._listbox.selection_set(0)
            self._listbox.activate(0)

    def _build_candidates(self, q):
        q = (q or '').strip()
        out = []

        # 1) 6 位代码 → 直接开股票浮窗
        if _CODE_RE.match(q):
            code = q
            out.append(("🔎  打开股票浮窗：{}".format(code),
                         lambda c=code: self.app.show_stock_popup(c, '')))
            out.append(("📈  打开分时图：{}".format(code),
                         lambda c=code: self._open_chart(c, '')))
            return out

        # 2) 内建命令（输入 ":"）
        if q.startswith(':'):
            for key, label, action in _COMMANDS:
                if key.startswith(q):
                    out.append((label, self._make_action(action)))
            return out

        # 3) 默认列表（空 query 时）
        if not q:
            # 显示前几个常用命令
            for key, label, action in _COMMANDS[:6]:
                out.append((label, self._make_action(action)))
            # 加自选股提示
            try:
                favs = cfg_mod.load_favorites() or []
            except Exception:
                favs = []
            if favs:
                out.append(("⭐ 我有 {} 只自选股，输入名称模糊匹配".format(
                    len(favs)), lambda: None))
            return out

        # 4) 模糊匹配自选股
        try:
            favs = cfg_mod.load_favorites() or []
        except Exception:
            favs = []
        for f in favs:
            name = f.get('name') or ''
            code = f.get('code') or ''
            if q in name or q in code:
                _code = str(code).zfill(6)
                out.append(("⭐  {} ({})  → 浮窗".format(name, _code),
                             lambda c=_code, n=name:
                                 self.app.show_stock_popup(c, n)))
                if len(out) >= 15:
                    break

        # 5) 模糊匹配历史记录里的股票名
        try:
            hidx = hist_mod.get_code_count_index() or {}
        except Exception:
            hidx = {}
        # 历史记录索引按代码计数，没有名字。退而求其次，
        # 只在自选没匹配到时再扫一次最近 N 条历史。
        if len(out) < 5:
            try:
                dates = hist_mod.list_history_dates()[:3]  # 最近 3 天
            except Exception:
                dates = []
            seen = set()
            for d in dates:
                try:
                    recs = hist_mod.load_history(d) or []
                except Exception:
                    recs = []
                for r in recs:
                    name = r.get('name') or ''
                    code = str(r.get('code') or '').zfill(6)
                    if not code or code in seen:
                        continue
                    if q in name or q in code:
                        seen.add(code)
                        out.append(("📜  {} ({})  → 浮窗".format(
                            name, code),
                            lambda c=code, n=name:
                                self.app.show_stock_popup(c, n)))
                        if len(out) >= 15:
                            break

        if not out:
            out.append(("🤔  没有匹配。试试 :ai / :radar / 6位代码 / 自选名称",
                         lambda: None))
        return out

    # ─── 执行 ──────────────────────────────
    def _move_sel(self, delta):
        if not self._candidates:
            return
        sel = self._listbox.curselection()
        i = sel[0] if sel else 0
        i = max(0, min(len(self._candidates) - 1, i + delta))
        self._listbox.selection_clear(0, 'end')
        self._listbox.selection_set(i)
        self._listbox.activate(i)
        self._listbox.see(i)

    def _execute_selected(self):
        sel = self._listbox.curselection()
        if not sel:
            return
        idx = sel[0]
        if 0 <= idx < len(self._candidates):
            _, fn = self._candidates[idx]
            self.close()
            try:
                fn()
            except Exception:
                import traceback; traceback.print_exc()

    # ─── 内建动作工厂 ───────────────────────
    def _make_action(self, action):
        if action == 'goto_single':    return lambda: self._goto_tab('SingleTab')
        if action == 'goto_batch':     return lambda: self._goto_tab('BatchTab')
        if action == 'goto_fav':       return lambda: self._goto_tab('MySectorsTab')
        if action == 'goto_replay':    return lambda: self._goto_tab('ReplayTab')
        if action == 'goto_sector':    return lambda: self._goto_tab('SectorTab')
        if action == 'goto_history':   return lambda: self._goto_tab('HistoryTab')
        if action == 'goto_api':       return lambda: self._goto_tab('ApiTab')
        if action == 'goto_prompt':    return lambda: self._goto_tab('PromptTab')
        if action == 'goto_settings':  return lambda: self._goto_tab('SettingsTab')
        if action == 'goto_lhb':       return lambda: self._goto_tab('LhbTab')
        if action == 'open_chart':
            return lambda: self._open_chart(
                *(self._cur_focused_code or ('', '')))
        return lambda: None

    def _goto_tab(self, tab_cls_name):
        try:
            tab = self.app.tabs.get(tab_cls_name)
            if not tab:
                return
            for i in range(self.app.nb.index('end')):
                # 比较 frame 引用
                frame_id = str(self.app.nb.tabs()[i])
                if hasattr(tab, 'frame') and tab.frame and \
                   str(tab.frame) == frame_id:
                    self.app.nb.select(i)
                    return
        except Exception:
            import traceback; traceback.print_exc()

    def _open_chart(self, code, name):
        if not code:
            return
        try:
            if hasattr(self.app, 'show_chart_window'):
                self.app.show_chart_window(code, name)
        except Exception:
            import traceback; traceback.print_exc()
