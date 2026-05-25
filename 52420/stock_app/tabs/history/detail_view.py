"""
历史 Tab 的详情视图相关方法（Mixin）—— 从 history_tab.py 拆出
v9.9.7：单一职责拆分，对外接口完全不变
v10.0：行情显示方法提取到 quote_display.py
"""
import threading
import tkinter as tk
from tkinter import ttk, messagebox

from ...widgets import make_card, styled_btn, styled_entry, apply_highlight
from ...core import history as hist_mod, api_client, text_utils, reports
from ...app.event_bus import bus, Events
from ...app.state import state
# v9.9.8 Phase 2: 业务逻辑迁到 services/
from ...services import ContentEditService
from .quote_display import QuoteDisplayMixin

# 手动高亮 tag（与主文件保持同步）
MANUAL_HL_TAGS = [
    ("🟡 黄色",  "hl_yellow", "#ffb627", "#05070b"),
    ("🟢 绿色",  "hl_green",  "#00d68f", "#05070b"),
    ("🔵 蓝色",  "hl_blue",   "#5b8def", "#05070b"),
    ("🟣 紫色",  "hl_purple", "#a78bfa", "#05070b"),
    ("🔴 红色",  "hl_red",    "#ff3b3f", "#05070b"),
    ("🟠 橙色",  "hl_orange", "#ff9a3c", "#05070b"),
]


class DetailViewMixin(QuoteDisplayMixin):
    """详情区相关方法"""

    def _detail_left_click_follow(self, event):
        """v9.9.6：左键单击 → 通知浮窗刷新（浮窗永远跟随）"""
        text_utils.left_click_follow(event, self.detail, self.app)

    # ════════════════════════════════════════════
    # 手动高亮
    # ════════════════════════════════════════════
    def _hl_apply(self, tag):
        try:
            s = self.detail.index('sel.first')
            e = self.detail.index('sel.last')
        except tk.TclError:
            messagebox.showinfo("提示", "请先用鼠标选中要高亮的文字")
            return
        self.detail.tag_add(tag, s, e)

    def _hl_clear_sel(self):
        try:
            s = self.detail.index('sel.first')
            e = self.detail.index('sel.last')
        except tk.TclError:
            messagebox.showinfo("提示", "请先选中文字")
            return
        for _, tag, _, _ in MANUAL_HL_TAGS:
            self.detail.tag_remove(tag, s, e)
        for t in ('policy','concept','money','percent'):
            self.detail.tag_remove(t, s, e)

    def _hl_clear_all(self):
        for _, tag, _, _ in MANUAL_HL_TAGS:
            self.detail.tag_remove(tag, '1.0', 'end')
        for t in ('policy','concept','money','percent','category','category_kw'):
            self.detail.tag_remove(t, '1.0', 'end')

    # ════════════════════════════════════════════
    # 字号
    # ════════════════════════════════════════════
    def _font_up(self):
        v = self._fsize.get()
        if v < 24:
            self._fsize.set(v+1)
            self.detail.config(font=('微软雅黑', v+1))

    def _font_down(self):
        v = self._fsize.get()
        if v > 6:
            self._fsize.set(v-1)
            self.detail.config(font=('微软雅黑', v-1))

    # ════════════════════════════════════════════
    # 日期/列表
    # ════════════════════════════════════════════
    def _refresh_dates(self):
        dates = hist_mod.list_history_dates()
        display = [d[:4]+'-'+d[4:6]+'-'+d[6:] for d in dates]
        self.date_combo['values'] = display
        if dates and not self.date_var.get():
            self.date_combo.current(0)
        if self.date_var.get():
            self._load_day()

    def _get_date_key(self):
        return self.date_var.get().replace('-', '')

    def _load_day(self):
        d = self._get_date_key()
        if not d: return
        for i in self.tree.get_children():
            self.tree.delete(i)
        self._row_data.clear()   # 清空旧的行数据缓存
        only_star = self.only_star.get()
        for r in hist_mod.load_history(d):
            if only_star and not r.get('starred'): continue
            self._insert_row(r, d)

    def _insert_row(self, r, date_key):
        star = '⭐' if r.get('starred') else ''
        ok   = '✅' if r.get('success') else '❌'
        note = r.get('note','')[:20]
        tags = ('starred',) if r.get('starred') else ()
        iid  = self.tree.insert('', 'end',
                                 values=(star, r.get('time',''),
                                         r.get('name',''), r.get('code',''),
                                         ok, note), tags=tags)
        # 用 Python 字典缓存完整数据，不再依赖 tree.set 隐藏列
        self._row_data[iid] = {**r, 'date': date_key}

    def _get_sel(self):
        result = []
        for item in self.tree.selection():
            d = self._row_data.get(item)
            if d:
                result.append((d['date'], d, item))
        return result

    # ════════════════════════════════════════════
    # 详情显示 + 编辑 + 保存
    # ════════════════════════════════════════════
    def _show_detail(self):
        # 🔑 切换前：用快照对比检查内容是否有变化（不依赖 <<Modified>> 事件）
        # 这样即使中文 IME 输入下 <<Modified>> 漏触发，也能可靠保存
        if self._cur_record_id:
            current = self.detail.get('1.0', 'end-1c')
            if current and current != self._original_content:
                self._do_save_content_to_history()
        self._dirty = False
        # 取消已调度的自动保存
        if self._auto_save_id:
            try:
                self.app.root.after_cancel(self._auto_save_id)
            except tk.TclError:
                pass
            self._auto_save_id = None

        recs = self._get_sel()
        if not recs: return
        _, r, _ = recs[0]
        self._cur_date_key  = r['date']
        self._cur_record_id = r.get('id')
        # 🆕 v9.3 记录"主股票"代码：用于在联动行情中标识
        self._cur_record_code = str(r.get('code', '')).zfill(6)
        # 🆕 v9.6 通知浮窗（联动模式开启时刷新）
        self.app.notify_stock_focus(r.get('code',''), r.get('name',''))

        # 屏蔽加载期间的 modified 事件
        self._loading = True
        try:
            self.detail.edit_reset()
            self.detail.delete('1.0', 'end')

            star = "⭐  " if r.get('starred') else ""
            head = "{}{}  {}({})  {}\n".format(
                star, r.get('time',''),
                r.get('name',''), r.get('code',''),
                '✅成功' if r.get('success') else '❌失败')
            self.detail.insert('end', head, 'accent')
            if r.get('note'):
                self.detail.insert('end', "📝 备注: " + r['note'] + "\n", 'star_tag')

            # 🆕 标签显示
            tags_list = r.get('tags', []) or []
            if tags_list:
                from ...core.replay import PRESET_TAGS
                tag_map = {v: lbl for lbl, v in PRESET_TAGS}
                tag_display = "  ".join(tag_map.get(t, t) for t in tags_list)
                self.detail.insert('end', "🏷️ 标签: " + tag_display + "\n", 'star_tag')

            # 细分标签（逐词背景高亮）
            cat = (r.get('category') or '').strip()
            if cat:
                self.detail.insert('end', "📂 细分标签: ", 'dim')
                parts = [p.strip() for p in cat.replace('＋', '+').split('+') if p.strip()]
                from ...core.theme import SUBTAG_BG_KEYS
                for i, part in enumerate(parts):
                    if i > 0:
                        self.detail.insert('end', " + ", 'dim')
                    self.detail.insert('end', part, 'subtag_%d' % (i % len(SUBTAG_BG_KEYS)))
                self.detail.insert('end', "\n")

            # 🆕 次日表现
            nd = r.get('next_day')
            if nd and nd.get('change_pct') is not None:
                pct = nd['change_pct']
                arrow = "▲" if pct > 0 else ("▼" if pct < 0 else "─")
                sign  = "+" if pct > 0 else ""
                line = "📈 次日表现 ({}): {}  {}{}%\n".format(
                    nd.get('date',''), arrow, sign, pct)
                self.detail.insert('end', line,
                                   'concept' if pct > 0 else 'money')

            self.detail.insert('end', "\n" + r.get('content', ''))
            apply_highlight(self.detail, keep_editable=True)
            # 🆕 v9.4：识别"📊 同逻辑联动标的"区段并染色
            self._apply_quote_coloring(self.detail,
                main_code=self._cur_record_code or "")
            # 🆕 v9.9.6：把所有 6 位代码渲染为蓝字下划线 → 点击推送同花顺
            try:
                from ...widgets import attach_code_links
                attach_code_links(self.detail, self.app,
                                   main_code=self._cur_record_code or "", scope='main')
            except Exception:
                import traceback; traceback.print_exc()

            self.detail.edit_modified(False)
            self._dirty = False
            self._save_btn.config(state='disabled', text="💾 保存")
            self.detail.see('1.0')
            # 🔑 关键：记录加载后的内容快照，作为后续对比基准
            self._original_content = self.detail.get('1.0', 'end-1c')
        finally:
            self._loading = False

    def _on_modified(self, e):
        # _show_detail 加载内容时会触发，不算用户修改
        if self._loading:
            try:
                self.detail.edit_modified(False)
            except tk.TclError:
                pass
            return
        if not self.detail.edit_modified():
            return
        # 🔑 立刻把 modified flag 重置回 False，这样下一次按键还会触发本事件
        # 否则 Tkinter 只在 False→True 时触发一次，连续打字将不再触发！
        try:
            self.detail.edit_modified(False)
        except tk.TclError:
            pass

        if not self._dirty:
            self._dirty = True
            self._save_btn.config(state='normal', text="💾 保存中...")
        # 防抖自动保存：每次编辑后重置定时器
        self._schedule_auto_save()

    def _on_key_release(self, e):
        """KeyRelease 兜底：用快照对比直接判断有无变化"""
        if self._loading:
            return
        # 忽略修饰键和导航键
        if e.keysym in ('Control_L','Control_R','Shift_L','Shift_R','Alt_L','Alt_R',
                         'Left','Right','Up','Down','Home','End','Prior','Next'):
            return
        current = self.detail.get('1.0', 'end-1c')
        if current != self._original_content:
            if not self._dirty:
                self._dirty = True
                self._save_btn.config(state='normal', text="💾 保存中...")
            self._schedule_auto_save()

    def _schedule_auto_save(self):
        """每次编辑后调度自动保存（防抖：1.5秒内无新编辑才真正保存）"""
        if self._auto_save_id:
            try:
                self.app.root.after_cancel(self._auto_save_id)
            except tk.TclError:
                pass
        self._auto_save_id = self.app.root.after(
            self._auto_save_delay, self._auto_save_now)

    def _auto_save_now(self):
        """实际执行自动保存"""
        self._auto_save_id = None
        if not self._cur_record_id:
            return
        # 用快照对比判断是否真的需要保存
        current = self.detail.get('1.0', 'end-1c')
        if current == self._original_content:
            return  # 没变化，不保存
        if self._do_save_content_to_history():
            self._dirty = False
            self._original_content = current  # 更新快照
            self.detail.edit_modified(False)
            self._save_btn.config(text="✅ 已自动保存", state='disabled')
            self.app.root.after(2000,
                lambda: self._save_btn.config(text="💾 保存"))

    def _do_save_content_to_history(self):
        """
        把当前详情面板内容（去掉元信息头）写回历史记录。

        v9.9.8 Phase 2: 业务逻辑迁到 ContentEditService.save_from_text;
        本方法只负责读 widget + 同步内存缓存。
        """
        if not self._cur_date_key or not self._cur_record_id:
            return False
        full = self.detail.get('1.0', 'end-1c')
        saved_content, ok = ContentEditService().save_from_text(
            self._cur_date_key, self._cur_record_id, full)
        if not ok:
            return False
        # 🔑 关键修复 (保留): 同步更新内存中的 _row_data 缓存
        # 否则切换回来时会用旧的缓存数据覆盖文件中的新内容(导致编辑"丢失")
        self._sync_row_data_cache(self._cur_record_id, content=saved_content)
        return True

    def _sync_row_data_cache(self, record_id, **fields):
        """更新内存中 _row_data 缓存的指定记录字段"""
        for iid, data in self._row_data.items():
            if data.get('id') == record_id:
                data.update(fields)
                break

    def _save_edit(self):
        if not self._do_save_content_to_history():
            return
        self._dirty = False
        self.detail.edit_modified(False)
        self._save_btn.config(text="✅ 已保存", state='disabled')
        self.app.root.after(2000,
            lambda: self._save_btn.config(text="💾 保存"))

    # ════════════════════════════════════════════
    # 右键菜单功能
    # ════════════════════════════════════════════
