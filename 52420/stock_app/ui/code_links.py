"""
股票代码链接系统
提供蓝字下划线 + 点击推送同花顺功能
"""
import re as _re
import time as _time
import tkinter as tk
import urllib.parse as _urlparse
import webbrowser as _webbrowser
from ..core.theme import get as theme
from ..core.text_utils import _CODE_RE, _is_valid_stock_code as _is_valid_code

# Tag 名（多个 widget 共用，但每个 widget 自己 tag_config 一次）
_LINK_TAG = "stock_code_link"
_LINK_TAG_HOVER = "stock_code_link_hover"
_LINK_TAG_PRESS = "stock_code_link_press"

# 三击检测状态
_triple_click_state = {}  # {code: [timestamp, ...]}

# 搜索 URL 模板
_SEARCH_URL_TEMPLATE = "https://www.baidu.com/s?wd={query}"


def check_triple_click(code, name):
    """检测是否完成三击（1.2s 内连点 3 次同一代码）。
    如果是则打开浏览器搜索并返回 True，否则返回 False。
    每次单击仍然执行原有逻辑（推送 + 动画），三击仅额外打开浏览器。
    """
    now = _time.time()
    if code not in _triple_click_state:
        _triple_click_state[code] = []

    clicks = _triple_click_state[code]
    # 只保留最近 1.2s 的点击
    clicks = [t for t in clicks if now - t < 1.2]
    clicks.append(now)
    _triple_click_state[code] = clicks

    if len(clicks) >= 3:
        _triple_click_state[code] = []
        _open_stock_search(code, name)
        return True
    return False


def _open_stock_search(code, name):
    """用默认浏览器搜索股票信息。"""
    query = "{}（{}）股票".format((name or "").strip(), code)
    url = _SEARCH_URL_TEMPLATE.format(query=_urlparse.quote(query))
    try:
        _webbrowser.open(url)
        print("[三击搜索] 已打开浏览器: {}".format(query))
    except Exception:
        import traceback
        traceback.print_exc()


def _ensure_link_tags(widget):
    """首次调用时给 widget 配置三个 link 相关 tag"""
    C = theme()
    base_font = ('微软雅黑', 10)
    try:
        cur = widget.cget('font')
        if cur:
            base_font = _parse_widget_font(cur, default=base_font)
    except tk.TclError:
        pass

    big_font = (base_font[0], base_font[1] + 2, 'bold')

    # 蓝字 + 下划线（链接基础态）
    widget.tag_config(_LINK_TAG,
                       foreground=C['accent'],
                       underline=True)
    # 悬浮态：更亮一点
    widget.tag_config(_LINK_TAG_HOVER,
                       foreground=C['accent'],
                       underline=True)
    # 按下态：放大字体 + 主色调
    widget.tag_config(_LINK_TAG_PRESS,
                       foreground=C['accent'],
                       underline=True,
                       font=big_font)

    # 🔑 v9.9.6.1：强制把 link tag 抬到最高优先级
    try:
        widget.tag_raise(_LINK_TAG)
        widget.tag_raise(_LINK_TAG_HOVER)
        widget.tag_raise(_LINK_TAG_PRESS)
    except tk.TclError:
        pass


def _parse_widget_font(font_spec, default=('微软雅黑', 10)):
    """把 widget.cget('font') 返回的奇形怪状字体描述统一成 (family, size)"""
    try:
        if isinstance(font_spec, str):
            parts = font_spec.replace('{', ' ').replace('}', ' ').split()
            if len(parts) >= 2:
                try:
                    return (parts[0], int(parts[1]))
                except ValueError:
                    return default
            return default
        if isinstance(font_spec, (tuple, list)) and len(font_spec) >= 2:
            return (font_spec[0], int(font_spec[1]))
    except (ValueError, TypeError):
        pass
    return default


def attach_code_links(widget, app, main_code=None, scope='main'):
    """
    扫描 Text widget 的当前内容，把所有合法 A 股 6 位代码渲染成"蓝字下划线"
    + 点击推送同花顺。

    widget   : tkinter Text widget
    app      : 主 App 实例
    main_code: 可选，当前主股代码（仅作 hint，不影响渲染）
    scope    : 'main'  → 主程序内的 widget；点击 → 推送同花顺 + 让浮窗 show
               'popup' → 浮窗内的 widget；点击 → 只推送（浮窗内容不变）

    多次调用幂等：会先把旧 link tag 全部移除再重新扫描。
    """
    import traceback as _tb
    try:
        _ensure_link_tags(widget)
    except Exception:
        _tb.print_exc()
        return

    # 先清掉旧的 link 标记
    try:
        for tag in (_LINK_TAG, _LINK_TAG_HOVER, _LINK_TAG_PRESS):
            widget.tag_remove(tag, '1.0', 'end')
    except Exception:
        _tb.print_exc()
        return

    try:
        content = widget.get('1.0', 'end-1c')
    except Exception:
        _tb.print_exc()
        return

    matches = list(_CODE_RE.finditer(content))
    if not matches:
        # 没找到代码也绑事件（让后续 insert 进来的代码能响应）
        _bind_link_handlers(widget, app, scope=scope)
        return

    added = 0
    for m in matches:
        code = m.group(1)
        if not _is_valid_code(code):
            continue
        start = m.start()
        end = m.end()
        try:
            widget.tag_add(_LINK_TAG,
                           "1.0+{}c".format(start),
                           "1.0+{}c".format(end))
            added += 1
        except Exception:
            _tb.print_exc()
            continue

    # 再次确保 link tag 在最顶层
    try:
        widget.tag_raise(_LINK_TAG)
    except tk.TclError:
        pass

    _bind_link_handlers(widget, app, scope=scope)
    # 控制台诊断
    if added:
        print("[attach_code_links] scope={} 给 widget 加了 {} 个代码链接".format(
            scope, added))


def _bind_link_handlers(widget, app, scope='main'):
    """
    给 widget 绑定 link 相关鼠标事件。多次绑同 tag 是安全的——
    tkinter 的 tag_bind 用同名 sequence 会替换，不会叠加。
    """
    def _name_near(idx):
        """在点击位置前面找最近的中文/英文短串当 name；找不到返回 ''"""
        try:
            ln = idx.split('.')[0]
            line_text = widget.get("{}.0".format(ln), idx)
        except Exception:
            return ""
        mname = _re.search(
            r'([一-龥A-Z][一-龥A-Z0-9·\*]{1,7})\s*[（(]?\s*$',
            line_text.rstrip())
        return mname.group(1) if mname else ""

    def _code_at(event):
        """取当前鼠标 / 事件位置覆盖的 link tag 范围对应的代码"""
        try:
            idx = widget.index("@{},{}".format(event.x, event.y))
            ranges = widget.tag_prevrange(_LINK_TAG, idx + " + 1c")
            if not ranges or len(ranges) < 2:
                return None, None, None
            start, end = ranges[0], ranges[1]
            if widget.compare(idx, "<", start) or widget.compare(idx, ">=", end):
                return None, None, None
            code = widget.get(start, end)
            if not _is_valid_code(code):
                return None, None, None
            name = _name_near(start)
            return code, name, (start, end)
        except Exception:
            return None, None, None

    def _on_enter(e):
        try:
            widget.config(cursor='hand2')
        except tk.TclError:
            pass

    def _on_leave(e):
        try:
            widget.config(cursor='')
        except tk.TclError:
            pass
        try:
            widget.tag_remove(_LINK_TAG_HOVER, '1.0', 'end')
            widget.tag_remove(_LINK_TAG_PRESS, '1.0', 'end')
        except tk.TclError:
            pass

    def _on_motion(e):
        code, _, rng = _code_at(e)
        if code and rng:
            try:
                widget.tag_remove(_LINK_TAG_HOVER, '1.0', 'end')
                widget.tag_add(_LINK_TAG_HOVER, rng[0], rng[1])
                widget.config(cursor='hand2')
            except tk.TclError:
                pass
        else:
            try:
                widget.tag_remove(_LINK_TAG_HOVER, '1.0', 'end')
                widget.config(cursor='')
            except tk.TclError:
                pass

    def _on_press(e):
        code, name, rng = _code_at(e)
        if not (code and rng):
            return
        # 放大动画：先打 press tag、80ms 后清掉
        try:
            widget.tag_remove(_LINK_TAG_PRESS, '1.0', 'end')
            widget.tag_add(_LINK_TAG_PRESS, rng[0], rng[1])
        except tk.TclError:
            pass
        # 🔑 v9.9.6.2：scope='popup' 时先 lock 浮窗本地
        if scope == 'popup':
            try:
                if hasattr(app, 'popup_lock_code'):
                    app.popup_lock_code(code)
            except Exception:
                import traceback
                traceback.print_exc()
        # 🔑 v9.9.6.1：根据 scope 决定行为
        try:
            if hasattr(app, 'push_to_hexin_silent'):
                app.push_to_hexin_silent(code, name)
            elif hasattr(app, 'push_to_hexin'):
                app.push_to_hexin(code, name)
        except Exception:
            import traceback
            traceback.print_exc()

        if scope == 'main':
            try:
                if hasattr(app, 'show_stock_popup'):
                    app.show_stock_popup(code, name)
            except Exception:
                import traceback
                traceback.print_exc()
        # 80ms 后取消放大
        try:
            widget.after(80, lambda: _safe_remove_tag(widget, _LINK_TAG_PRESS))
        except tk.TclError:
            pass
        # 三击检测
        check_triple_click(code, name)
        return "break"

    # 绑 tag 局部事件
    try:
        widget.tag_bind(_LINK_TAG, '<Enter>', _on_enter)
        widget.tag_bind(_LINK_TAG, '<Leave>', _on_leave)
        widget.tag_bind(_LINK_TAG, '<Motion>', _on_motion)
        widget.tag_bind(_LINK_TAG, '<Button-1>', _on_press)
    except Exception:
        import traceback
        traceback.print_exc()


def _safe_remove_tag(widget, tag):
    try:
        widget.tag_remove(tag, '1.0', 'end')
    except tk.TclError:
        pass
