"""
ResponsiveNotebook — ttk.Notebook 自适应宽度的轻量辅助

ttk.Notebook 原生不支持折行/缩略，窗口变窄时 tab 文本会被裁切。
本模块提供 `make_responsive(notebook)`，监听 <Configure> 事件，
按容器宽度三档自动切换 tab 文本：

  full   ≥ 105 px/tab → "🌐 市场总览"     完整中文
  short  ≥  65 px/tab → "🌐 市场"          图标 + 前两个中文字
  icon   <  65 px/tab → "🌐"              仅图标

每个 tab 的 (icon, short, full) 由原 tab title 自动解析：
  "  🌐  市场总览  "    →  ('🌐', '市场', '🌐 市场总览')
  "  📊  批量分析  "    →  ('📊', '批量', '📊 批量分析')
  "  🔑  API管理   "    →  ('🔑', '管理', '🔑 API管理')

也支持手动 override：调用方传入 specs=[(icon, short, full), ...]。

附加能力：
  • 鼠标悬停 tab 时显示完整名 tooltip（在窄模式下尤其有用）
  • 多次绑定安全：同一 widget 重复调用 make_responsive 只生效一次

设计：
  • 不创建新 widget，不接管原 Notebook
  • 不依赖具体 style，所有调用方继续用自己的 style
"""
import re
import tkinter as tk


# 匹配 emoji（基本面 + 各种符号），允许后接 0x200d ZWJ 和 \ufe0f 变体选择符
_EMOJI_RE = re.compile(
    "[\U0001F300-\U0001FAFF\u2600-\u27BF\u2300-\u23FF]"
    "[\uFE0F\u200D]*"
    "[\U0001F300-\U0001FAFF\u2600-\u27BF\u2300-\u23FF\uFE0F\u200D]*"
)
_CN_RE = re.compile(r'[\u4e00-\u9fff]+')
_ASCII_RE = re.compile(r'[A-Za-z0-9]+')


def _parse_label(text):
    """
    把 '  🌐  市场总览  ' 拆解为 (icon, short, full)。

    规则：
    - icon  : 第一个 emoji（含变体选择符）
    - full  : icon + ' ' + (ASCII段) + (CN段)   去除冗余空格
    - short : 优先 CN 前 2 字；若纯 ASCII（如 'API'）则前 3 字符大写
    """
    t = (text or '').strip()
    emoji_m = _EMOJI_RE.search(t)
    icon = emoji_m.group() if emoji_m else ''
    # 去掉 icon 后的剩余文本
    rest = (t.replace(icon, '', 1) if icon else t).strip()

    cn_m  = _CN_RE.search(rest)
    asc_m = _ASCII_RE.search(rest)

    cn  = cn_m.group()  if cn_m  else ''
    asc = asc_m.group() if asc_m else ''

    # short 选择：纯 ASCII 优先取大写 3 字，否则 CN 前 2 字
    if cn:
        short = cn[:2]
    elif asc:
        short = asc[:3].upper()
    else:
        short = rest[:2]

    # full：保留所有有意义字符（ASCII + CN），用空格连
    full_parts = [p for p in (icon, asc, cn) if p]
    full = ' '.join(full_parts) if full_parts else rest
    # 紧凑化：'API 管理' → 'API管理'（不在 ASCII 和 CN 之间留空格）
    if asc and cn:
        full = full.replace(asc + ' ' + cn, asc + cn)
    return icon, short, full


def _format(mode, icon, short, full):
    """根据档位返回最终的 tab 文本（带必要的留白防止挤压）"""
    if mode == 'full':
        return "  " + full + "  "
    if mode == 'short':
        return " " + (icon + " " + short if icon else short) + " "
    # icon
    return "  " + (icon or short or '·') + "  "


def make_responsive(notebook,
                     specs=None,
                     full_threshold=95,
                     short_threshold=60):
    """
    给 ttk.Notebook 装上响应式 tab 文本。

    Args:
        notebook: ttk.Notebook 实例
        specs: 可选 [(icon, short, full), ...]，与 tab 顺序一一对应；
               不传则用 _parse_label 自动解析当前 tab 文本
        full_threshold:  ≥ 该宽度/tab 用完整模式  (默认 95: 15 tabs * 95 ≈ 1425px)
        short_threshold: ≥ 该宽度/tab 用缩略模式  (默认 60: 15 tabs * 60 = 900px)

    返回：函数对象，调用一次立即按当前宽度刷新一次。
    """
    # 防止重复绑定
    if getattr(notebook, '_responsive_attached', False):
        return notebook._responsive_refresh
    notebook._responsive_attached = True

    # 解析当前所有 tab 的 label
    n = notebook.index('end')
    if specs is None:
        parsed = []
        for i in range(n):
            text = notebook.tab(i, 'text') or ''
            parsed.append(_parse_label(text))
        specs = parsed
    notebook._responsive_specs = list(specs)

    # 当前模式（避免每次 Configure 都 reflow）
    notebook._responsive_mode = None

    def _apply(mode):
        if mode == notebook._responsive_mode:
            return
        notebook._responsive_mode = mode
        cur_n = notebook.index('end')
        cur_specs = notebook._responsive_specs
        for i in range(min(cur_n, len(cur_specs))):
            icon, short, full = cur_specs[i]
            try:
                notebook.tab(i, text=_format(mode, icon, short, full))
            except tk.TclError:
                pass

    def _refresh(width=None):
        if width is None:
            try:
                width = notebook.winfo_width()
            except tk.TclError:
                return
        cur_n = notebook.index('end')
        if cur_n <= 0 or width <= 1:
            return
        per_tab = width / cur_n
        if per_tab >= full_threshold:
            _apply('full')
        elif per_tab >= short_threshold:
            _apply('short')
        else:
            _apply('icon')

    def _on_configure(event):
        # 只响应 notebook 自身的 Configure，不被子 widget 触发
        if event.widget is not notebook:
            return
        _refresh(event.width)

    notebook.bind('<Configure>', _on_configure, add='+')
    notebook._responsive_refresh = _refresh

    # 初次延迟应用（让 Tk 先完成首次 layout）
    try:
        notebook.after(50, _refresh)
    except tk.TclError:
        pass

    # tooltip — 鼠标悬停时显示完整名
    _attach_tooltip(notebook)

    return _refresh


# ─────────────────────────────────────────────
# Tooltip：悬停 tab 时显示完整 label
# ─────────────────────────────────────────────
def _attach_tooltip(notebook):
    state = {'tip': None, 'idx': -1, 'after_id': None}

    def _close():
        if state['tip'] is not None:
            try:
                state['tip'].destroy()
            except tk.TclError:
                pass
            state['tip'] = None
        state['idx'] = -1

    def _show(idx, x, y):
        specs = getattr(notebook, '_responsive_specs', None)
        if not specs or idx < 0 or idx >= len(specs):
            return
        full = specs[idx][2]
        if not full:
            return
        _close()
        try:
            tip = tk.Toplevel(notebook)
            tip.overrideredirect(True)
            tip.attributes('-topmost', True)
            tk.Label(tip, text=full,
                     font=('微软雅黑', 9), bg='#222831', fg='#e6edf6',
                     padx=8, pady=3, bd=1, relief='solid').pack()
            tip.geometry("+{}+{}".format(x + 12, y + 18))
            state['tip'] = tip
            state['idx'] = idx
        except tk.TclError:
            pass

    def _on_motion(event):
        try:
            idx = notebook.index("@{},{}".format(event.x, event.y))
        except tk.TclError:
            idx = -1
        if idx == state['idx']:
            return
        # 只有窄模式下才弹 tooltip（宽模式无需）
        if notebook._responsive_mode == 'full':
            _close()
            return
        if state['after_id'] is not None:
            try: notebook.after_cancel(state['after_id'])
            except tk.TclError: pass
        if idx < 0:
            _close()
            return
        state['after_id'] = notebook.after(
            350, lambda: _show(idx, event.x_root, event.y_root))

    def _on_leave(event):
        if state['after_id'] is not None:
            try: notebook.after_cancel(state['after_id'])
            except tk.TclError: pass
        _close()

    notebook.bind('<Motion>', _on_motion, add='+')
    notebook.bind('<Leave>', _on_leave, add='+')
