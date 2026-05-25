"""
行情显示相关方法（Mixin）
包含行情区段染色和实时行情查询
"""
import re as _re
import threading

from ...integrations.tencent.quote import fetch_change_pct
from ...integrations.tencent.names import extract_linked_codes
from ...app.state import state


class QuoteDisplayMixin:
    """行情显示相关方法"""

    # ════════════════════════════════════════════
    # 🆕 v9.4：联动行情区段染色（统一处理单条/批量重识别两条路径）
    # ════════════════════════════════════════════
    def _apply_quote_coloring(self, widget, main_code=""):
        """
        扫描 widget 全文，找到「📊 同逻辑联动标的  实时行情」区段，
        对该区段内每一行整行染色：
          - 涨 → up（红）
          - 跌 → down（绿）
          - 平 → flat（暗）
          - 主股票 → 整行额外加 main_stock 背景（覆盖 fg 但能看清）
        """
        RT_MARKER = "📊 同逻辑联动标的"
        text = widget.get('1.0', 'end-1c')
        idx = text.find(RT_MARKER)
        if idx == -1:
            return
        # 找到 marker 所在行的行号
        start_offset = idx
        # 计算行号 + 列号：tkinter 用 "{line}.{col}" 索引
        # 行号 = 该 offset 之前换行数 + 1
        line_no = text.count("\n", 0, start_offset) + 1

        # 先清掉已有的 up/down/flat/main_stock tag（避免重复叠加）
        for t in ('up', 'down', 'flat', 'main_stock'):
            widget.tag_remove(t, '1.0', 'end')

        main6 = str(main_code or "").zfill(6) if main_code else ""

        # 从 marker 行开始扫到文末，逐行识别：
        #   匹配 ▲/▼/─ + 涨跌幅 → up/down/flat
        #   含 "小结" 且含 "上涨/下跌" → dim
        # 其他行（空行/分隔线/标题）跳过。
        # 注：行情区段固定在 marker 之后，且通常是 content 的末尾，扫到 EOF 安全。
        cur_line = line_no + 1  # 跳过 marker 行本身
        total_lines = int(widget.index('end-1c').split('.')[0])
        while cur_line <= total_lines:
            line_start = "{}.0".format(cur_line)
            line_end = "{}.end".format(cur_line)
            row_text = widget.get(line_start, line_end)
            stripped = row_text.strip()
            if not stripped:
                cur_line += 1
                continue
            # 小结行 → dim
            if "小结" in stripped and ("上涨" in stripped or "下跌" in stripped):
                widget.tag_add('dim', line_start, line_end)
                cur_line += 1
                continue
            # 行情行：含 ▲/▼/─ 后跟百分比
            m_pct = _re.search(r'([▲▼─])\s*([+\-]?\d+(?:\.\d+)?)\s*%', row_text)
            if not m_pct:
                cur_line += 1
                continue
            try:
                pct = float(m_pct.group(2))
            except ValueError:
                pct = 0.0
            if pct > 0:
                color_tag = 'up'
            elif pct < 0:
                color_tag = 'down'
            else:
                color_tag = 'flat'
            widget.tag_add(color_tag, line_start, line_end)
            # 主股票判断
            if main6:
                m_code = _re.search(r'[（(](\d{6})[)）]', row_text)
                if m_code and m_code.group(1) == main6:
                    widget.tag_add('main_stock', line_start, line_end)
            cur_line += 1

    # ════════════════════════════════════════════
    # 重新识别联动标的行情
    # ════════════════════════════════════════════
    def _requery_realtime(self):
        content = self.detail.get('1.0', 'end-1c')
        if not content.strip():
            from tkinter import messagebox
            messagebox.showinfo("提示", "请先选择一条记录")
            return

        SEP = "─" * 40
        RT_MARKER = "📊 同逻辑联动标的  实时行情（腾讯财经）"

        # 移除旧的实时行情块
        if RT_MARKER in content:
            idx = content.find("\n\n" + SEP)
            if idx == -1:
                idx = content.rfind(SEP)
                if idx != -1:
                    idx = content.rfind("\n", 0, idx)
            if idx != -1:
                self.detail.delete("1.0+{}c".format(idx), 'end')
                content = content[:idx]

        # 提取联动标的代码
        codes = extract_linked_codes(content)
        # 🆕 v9.9.6：把当前主股票也加进去（放在最前面），让"本股票"也参与
        # 行情展示和 ⭐ 标记
        main_code = (self._cur_record_code or "").zfill(6) if self._cur_record_code else ""
        if main_code and main_code.isdigit() and len(main_code) == 6:
            if main_code in codes:
                codes.remove(main_code)
            codes = [main_code] + codes
        if not codes:
            self._show_inline_toast(
                "⚠️ 未在④段落找到6位股票代码（AI可能只给了名称没给代码）", "fail")
            return

        # 追加"查询中"提示
        self.detail.insert('end', "\n\n🔄 正在查询 {} 只联动标的行情，请稍候...".format(len(codes)))
        self.detail.see('end')

        def _do():
            data = fetch_change_pct(codes)

            def _update():
                # 删掉"查询中"提示
                txt = self.detail.get('1.0', 'end-1c')
                p = txt.rfind("\n\n🔄")
                if p != -1:
                    self.detail.delete("1.0+{}c".format(p), 'end')

                if not data:
                    self._show_inline_toast(
                        "❌ 行情查询失败（非交易时段或网络问题）", "fail")
                    return

                lines_head = ["\n\n" + SEP, RT_MARKER, SEP, ""]
                # 先插入静态文本头（保留 plain 样式）
                self.detail.insert('end', "\n".join(lines_head) + "\n")
                main_code = (self._cur_record_code or "").zfill(6) if self._cur_record_code else ""
                up_n = down_n = 0
                for code, info in data.items():
                    chg = info.get("change_pct", 0)
                    try:
                        chg = float(chg)
                    except (TypeError, ValueError):
                        chg = 0.0
                    is_main = (str(code).zfill(6) == main_code) and main_code
                    if chg > 0:
                        arrow, sign = "▲", "+"
                        up_n += 1
                    elif chg < 0:
                        arrow, sign = "▼", ""
                        down_n += 1
                    else:
                        arrow, sign = "─", ""
                    prefix = "  ⭐ " if is_main else "    "
                    # 整行一次性插入，颜色由 _apply_quote_coloring 统一处理
                    self.detail.insert('end',
                        "{}{}（{}）  {}  {}{}{}%    {}\n".format(
                            prefix, info.get("name", ""), code,
                            info.get("price", ""), arrow, sign, chg,
                            info.get("time", "")))
                # 底部汇总条
                if up_n or down_n:
                    self.detail.insert('end', SEP + "\n")
                    self.detail.insert('end',
                        "  小结：上涨 {}  ·  下跌 {}  ·  共 {}\n".format(
                            up_n, down_n, len(data)))
                self.detail.insert('end', SEP + "\n")

                # 🆕 v9.4：统一染色（涨红跌绿 + 主股突出）
                self._apply_quote_coloring(self.detail, main_code=main_code)
                # 🆕 v9.9.6：新追加的行情区里也加蓝字下划线链接
                try:
                    from ...widgets import attach_code_links
                    attach_code_links(self.detail, self.app,
                                       main_code=main_code, scope='main')
                except Exception:
                    import traceback
                    traceback.print_exc()
                self.detail.see('end')

                # 🔑 自动保存：把更新后的内容写回历史记录文件
                if self._cur_date_key and self._cur_record_id:
                    self._do_save_content_to_history()
                    self.detail.edit_modified(False)
                    self._dirty = False
                    self._save_btn.config(state='disabled')

                self._show_inline_toast(
                    "✅ 已识别 {} 只联动代码，{} 只成功获取行情，已自动保存".format(
                        len(codes), len(data)))

            self.app.root.after(0, _update)

        threading.Thread(target=_do, daemon=True).start()
