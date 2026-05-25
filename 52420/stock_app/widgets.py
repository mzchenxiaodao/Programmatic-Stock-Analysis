"""
通用 UI 组件
"""
import tkinter as tk
from tkinter import scrolledtext
from .core.theme import get as theme

# 向后兼容：从 ui/code_links.py 导出
from .ui.code_links import (
    check_triple_click,
    attach_code_links,
    _safe_remove_tag,
)


def make_card(parent, title, pady_top=8):
    """带标题的卡片容器"""
    C = theme()
    outer = tk.Frame(parent, bg=C['panel'],
                     highlightbackground=C['border'], highlightthickness=1)
    outer.pack(fill='x', pady=(pady_top, 0))
    tk.Label(outer, text=title, font=('微软雅黑', 9, 'bold'),
             bg=C['panel'], fg=C['accent']).pack(anchor='w', padx=12, pady=(8, 3))
    inner = tk.Frame(outer, bg=C['panel'])
    inner.pack(fill='x', padx=10, pady=(0, 10))
    return inner


def styled_btn(parent, text, color, cmd, pady=6, **kwargs):
    """统一风格按钮"""
    C = theme()
    fg = 'white' if color != C['yellow'] else '#111'
    btn = tk.Button(parent, text=text, font=('微软雅黑', 9),
                    bg=color, fg=fg, relief='flat', cursor='hand2',
                    activebackground=C['acc_dark'],
                    command=cmd, pady=pady, **kwargs)
    return btn


def styled_entry(parent, var, width=None):
    """统一风格输入框"""
    C = theme()
    kw = dict(textvariable=var, font=('微软雅黑', 9),
              bg=C['card'], fg=C['text'], insertbackground='white',
              relief='flat')
    if width:
        kw['width'] = width
    return tk.Entry(parent, **kw)


def make_log_widget(parent, font_size=9):
    """统一日志输出控件"""
    C = theme()
    w = scrolledtext.ScrolledText(parent, font=('微软雅黑', font_size),
                                   wrap='word', bg=C['card'], fg=C['text'],
                                   insertbackground='white', relief='flat',
                                   state='disabled')
    w.pack(fill='both', expand=True)
    for tag, color in [('ok', C['green']), ('fail', C['red']),
                       ('yellow', C['yellow']), ('accent', C['accent']),
                       ('dim', C['dim']), ('info', C['text']),
                       ('purple', C['purple']),
                       ('policy', C['yellow']), ('concept', C['green']),
                       ('money', C['red']), ('percent', C['accent'])]:
        w.tag_config(tag, foreground=color)
    # 涨停类别标签：用紫色背景突出
    w.tag_config('category', foreground='white', background=C['purple'],
                  font=('微软雅黑', font_size, 'bold'))
    # 类别关键词：用黄色高亮
    w.tag_config('category_kw', foreground='#05070b', background=C['star'])
    return w


def write_log(widget, msg, tag='info'):
    """向日志控件追加一条"""
    from datetime import datetime
    ts = datetime.now().strftime('%H:%M:%S')
    widget.config(state='normal')
    widget.insert('end', "[{}] {}\n".format(ts, msg), tag)
    widget.see('end')
    widget.config(state='disabled')


def clear_log(widget):
    widget.config(state='normal')
    widget.delete('1.0', 'end')
    widget.config(state='disabled')


def apply_highlight(widget, keep_editable=False):
    """
    对 Text widget 应用关键词高亮
    keep_editable=True  → 高亮后保持可编辑（历史详情等编辑面板用）
    keep_editable=False → 高亮后恢复 disabled 只读（日志面板用）
    """
    from .core import config as cfg_mod
    from .core import text_utils
    s = cfg_mod.load_settings()
    if not s.get('highlight', True):
        return
    prev_state = str(widget.cget('state'))
    widget.config(state='normal')
    content = widget.get('1.0', 'end-1c')
    spans = text_utils.find_highlights(content)
    tag_map = {'policy': 'policy', 'concept': 'concept',
               'money': 'money', 'percent': 'percent', 'date': 'dim',
               'category': 'category', 'category_kw': 'category_kw'}
    for start, end, tag in spans:
        try:
            widget.tag_add(tag_map.get(tag, 'accent'),
                           "1.0+{}c".format(start),
                           "1.0+{}c".format(end))
        except tk.TclError:
            pass
    # keep_editable=True 时不改变 state（保持可编辑）
    if not keep_editable:
        widget.config(state='disabled')


# ════════════════════════════════════════════════════════
# Treeview 列宽持久化（多个 Tab 共用）
# ════════════════════════════════════════════════════════
import json as _json
from pathlib import Path as _Path
from .core.paths import DIRS as _DIRS


def _colwidth_path():
    return _Path(_DIRS["config"]) / "column_widths.json"


def load_col_widths(tab_key):
    try:
        p = _colwidth_path()
        if p.exists():
            d = _json.loads(p.read_text(encoding="utf-8"))
            return d.get(tab_key, {})
    except (OSError, ValueError, TypeError):
        pass
    return {}


def save_col_widths(tab_key, widths):
    try:
        p = _colwidth_path()
        p.parent.mkdir(parents=True, exist_ok=True)
        d = {}
        if p.exists():
            d = _json.loads(p.read_text(encoding="utf-8"))
        d[tab_key] = widths
        p.write_text(_json.dumps(d, ensure_ascii=False, indent=2), encoding="utf-8")
    except (OSError, ValueError, TypeError):
        pass


def add_stock_to_favorites(name, code, tag="", app=None):
    """快速添加自选股,任意 Tab 可调用。"""
    from .core import config as cfg_mod
    from .app.event_bus import bus, Events
    if cfg_mod.add_favorite(name, code, tag=tag):
        bus.emit(Events.FAVORITES_UPDATED)
        return True
    return False
