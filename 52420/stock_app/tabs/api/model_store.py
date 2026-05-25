"""API Tab — 模型商店弹窗 Mixin"""
import json
import re
import threading
import tkinter as tk
from tkinter import ttk, messagebox

from ...core import config as cfg_mod
from ...services.llm_service import llm_service


class ModelStoreMixin:
    """模型商店弹窗：按官网渠道分组，搜索/选择/自定义模型"""

    def _open_other_models(self):
        C = self.C
        BG, PANEL, CARD = C['bg'], C['panel'], C['card']
        TEXT, DIM, ACCENT = C['text'], C['dim'], C['accent']
        HOVER  = "#34363d"
        SEL    = "#2c2f37"
        BORDER = "#3a3a40"

        win = tk.Toplevel(self.frame)
        win.title("模型商店")
        win.configure(bg=BG)
        win.minsize(820, 540)
        w, h = 980, 660
        win.update_idletasks()
        sx = max(0, self.frame.winfo_rootx() + (self.frame.winfo_width() // 2) - w // 2)
        sy = max(0, self.frame.winfo_rooty() + (self.frame.winfo_height() // 2) - h // 2)
        win.geometry(f"{w}x{h}+{sx}+{sy}")

        # ── 渠道定义（按官网分类）──────────────────
        PROVIDERS = [
            ("volcano",    "🌋", "火山方舟",  '#ff6b6b', "🌋 ",  "字节跳动 · doubao-seed"),
            ("qianfan",    "🔵", "百度千帆",  '#5b8def', "🆓 ",  "ERNIE / 千帆免费+付费模型"),
            ("deepseek",   "🐋", "DeepSeek",  '#4d6bfe', "🐋 ",  "DeepSeek 官方 API"),
            ("zhipu",      "🧪", "智谱 GLM",  '#74b9ff', "🧪 ",  "智谱AI · GLM-4 系列"),
            ("kimi",       "🌙", "月之暗面",  '#a29bfe', "🌙 ",  "Moonshot AI · Kimi"),
            ("dashscope",  "☁️", "阿里百炼",  '#ffa502', "☁️ ",  "通义千问 / DashScope"),
            ("minimax",    "🎯", "MiniMax",   '#fd79a8', "🎯 ",  "MiniMax 官方 API"),
            ("mimo",       "📱", "小米 MiMo", '#ff9a3c', "📱 ",  "小米大模型 · MiMo 系列"),
            ("siliconflow","⚡", "硅基流动",  '#fdcb6e', "⚡ ",  "SiliconFlow 多模型代理"),
        ]

        provider_models = {}
        for key, emoji, name, color, prefix, desc in PROVIDERS:
            if key == "qianfan":
                models = [m for m in cfg_mod.MODEL_LIST
                          if not any(m.startswith(p) for p in
                                     ("🌋 ", "🐋 ", "🧪 ", "🌙 ", "☁️ ", "🎯 ", "⚡ ", "🔧 "))]
            else:
                models = [m for m in cfg_mod.MODEL_LIST if m.startswith(prefix)]
            provider_models[key] = models

        def _on_pick(disp):
            try:
                canvas.unbind_all("<MouseWheel>")
            except tk.TclError:
                pass
            self._switch_to_model(disp)
            win.destroy()

        # ══════════ 顶部：标题 + 搜索 ══════════
        header = tk.Frame(win, bg=BG)
        header.pack(fill='x', padx=20, pady=(14, 6))
        tk.Label(header, text="模型商店", font=('微软雅黑', 15, 'bold'),
                 bg=BG, fg=TEXT).pack(side='left')
        tk.Label(header, text="   点击卡片即可切换，自动匹配 URL 与 Key 池",
                 font=('微软雅黑', 9), bg=BG, fg=DIM).pack(side='left', pady=(7, 0))

        search_wrap = tk.Frame(win, bg=BG)
        search_wrap.pack(fill='x', padx=20, pady=(0, 10))
        sbox = tk.Frame(search_wrap, bg=CARD, highlightthickness=1,
                        highlightbackground=BORDER, highlightcolor=ACCENT)
        sbox.pack(fill='x')
        tk.Label(sbox, text="🔍", font=('微软雅黑', 10),
                 bg=CARD, fg=DIM).pack(side='left', padx=(10, 4))
        search_var = tk.StringVar()
        se = tk.Entry(sbox, textvariable=search_var, font=('微软雅黑', 10),
                      bg=CARD, fg=TEXT, insertbackground=TEXT,
                      relief='flat', bd=0, highlightthickness=0)
        se.pack(side='left', fill='x', expand=True, ipady=7, padx=(0, 10))

        # ══════════ 主体：侧栏 + 右侧 ══════════
        body = tk.Frame(win, bg=BG)
        body.pack(fill='both', expand=True, padx=20, pady=(0, 16))

        sidebar = tk.Frame(body, bg=PANEL, width=210)
        sidebar.pack(side='left', fill='y')
        sidebar.pack_propagate(False)

        right = tk.Frame(body, bg=BG)
        right.pack(side='left', fill='both', expand=True, padx=(12, 0))

        # 右侧头部
        info_bar = tk.Frame(right, bg=BG)
        info_bar.pack(fill='x')
        info_emoji = tk.Label(info_bar, text="🌋", font=('微软雅黑', 22), bg=BG)
        info_emoji.pack(side='left', padx=(0, 10))
        info_text = tk.Frame(info_bar, bg=BG)
        info_text.pack(side='left', fill='x', expand=True)
        info_name = tk.Label(info_text, text="", font=('微软雅黑', 13, 'bold'),
                             bg=BG, fg=TEXT, anchor='w')
        info_name.pack(anchor='w', pady=(2, 0))
        info_desc = tk.Label(info_text, text="", font=('微软雅黑', 9),
                             bg=BG, fg=DIM, anchor='w')
        info_desc.pack(anchor='w', pady=(2, 0))

        tk.Frame(right, bg=BORDER, height=1).pack(fill='x', pady=(10, 8))

        # 右侧滚动区
        content_holder = tk.Frame(right, bg=BG)
        content_holder.pack(fill='both', expand=True)

        canvas = tk.Canvas(content_holder, bg=BG, highlightthickness=0, bd=0)
        vbar = ttk.Scrollbar(content_holder, orient='vertical', command=canvas.yview)
        canvas.configure(yscrollcommand=vbar.set)
        canvas.pack(side='left', fill='both', expand=True)
        vbar.pack(side='right', fill='y')

        grid = tk.Frame(canvas, bg=BG)
        cwin = canvas.create_window((0, 0), window=grid, anchor='nw')
        canvas.bind("<Configure>", lambda e: canvas.itemconfig(cwin, width=e.width))
        grid.bind("<Configure>",
                  lambda e: canvas.configure(scrollregion=canvas.bbox("all")))
        canvas.bind_all("<MouseWheel>",
                        lambda e: canvas.yview_scroll(int(-e.delta / 120), "units"))

        # ── 状态 ──
        state = {"key": "volcano", "mode": "provider"}
        sidebar_items = {}
        prov_map = {p[0]: p for p in PROVIDERS}

        # ── 标签解析 ──
        def _tags_for(name):
            n = name.lower()
            tags = []
            if any(k in n for k in ("thinking", "think", "reasoning", "z1-rumination")):
                tags.append("🧠 推理")
            if any(k in n for k in (" vl", "-vl", "vision", "ocr", "-v ")):
                tags.append("👁 视觉")
            if "coder" in n or "code" in n:
                tags.append("💻 代码")
            if "免费" in name or "free" in n:
                tags.append("🆓 免费")
            elif any(k in n for k in ("flash", "turbo", "lite", "mini")):
                tags.append("⚡ 快速")
            if "long" in n or "1m" in n or "128k" in n:
                tags.append("📜 长文")
            return tags[:3] if tags else ["💬 对话"]

        # ── 渲染卡片 ──
        def _render(pkey, filter_text=""):
            for w in grid.winfo_children():
                w.destroy()
            p = prov_map[pkey]
            emoji, name, color = p[1], p[2], p[3]
            desc = p[5]
            info_emoji.config(text=emoji)
            info_name.config(text=name, fg=color)

            models = list(provider_models.get(pkey, []))
            if filter_text:
                ft = filter_text.lower()
                models = [m for m in models if ft in m.lower()]
            suffix = f"  ·  {len(models)} 个模型" + ("（过滤后）" if filter_text else "")
            info_desc.config(text=desc + suffix)

            if not models:
                tk.Label(grid, text="没有匹配的模型" if filter_text else "暂无模型",
                         font=('微软雅黑', 11), bg=BG, fg=DIM, pady=60).pack()
                return

            for i, m in enumerate(models):
                r, col = divmod(i, 2)
                prefix = p[4]
                short = m[len(prefix):].strip() if m.startswith(prefix) else m

                card = tk.Frame(grid, bg=CARD,
                                highlightthickness=1, highlightbackground=BORDER)
                card.grid(row=r, column=col, padx=4, pady=4, sticky='nsew')

                stripe = tk.Frame(card, bg=color, width=3)
                stripe.pack(side='left', fill='y')

                body_f = tk.Frame(card, bg=CARD)
                body_f.pack(side='left', fill='both', expand=True, padx=12, pady=10)

                nm = tk.Label(body_f, text=short, font=('微软雅黑', 10, 'bold'),
                              bg=CARD, fg=TEXT, anchor='w', justify='left',
                              wraplength=340)
                nm.pack(fill='x', anchor='w')
                sub = tk.Label(body_f, text="  ".join(_tags_for(short)),
                               font=('微软雅黑', 8), bg=CARD, fg=DIM,
                               anchor='w', justify='left')
                sub.pack(fill='x', anchor='w', pady=(4, 0))

                ws = [card, body_f, nm, sub]

                def _hi(e, ws=ws, nm=nm, sub=sub, card=card, c=color):
                    for w2 in ws: w2.config(bg=HOVER)
                    nm.config(fg='white'); sub.config(fg='#d0d0d0')
                    card.config(highlightbackground=c)
                def _lo(e, ws=ws, nm=nm, sub=sub, card=card):
                    for w2 in ws: w2.config(bg=CARD)
                    nm.config(fg=TEXT); sub.config(fg=DIM)
                    card.config(highlightbackground=BORDER)

                for w2 in ws + [stripe]:
                    w2.bind("<Button-1>", lambda e, d=m: _on_pick(d))
                    w2.bind("<Enter>", _hi)
                    w2.bind("<Leave>", _lo)
                    w2.config(cursor='hand2')

            grid.columnconfigure(0, weight=1)
            grid.columnconfigure(1, weight=1)
            canvas.yview_moveto(0)

        # ── 自定义模式视图 ──
        def _render_custom():
            for w in grid.winfo_children():
                w.destroy()
            info_emoji.config(text="🔧")
            info_name.config(text="自定义模型", fg=ACCENT)
            info_desc.config(text="手动配置 API 地址和模型 ID  ·  适合接入私有部署或新模型")

            form = tk.Frame(grid, bg=CARD, highlightthickness=1,
                            highlightbackground=BORDER)
            form.grid(row=0, column=0, columnspan=2, sticky='nsew', padx=4, pady=4)

            indicator = tk.Frame(form, bg='#00d68f', width=4)
            indicator.pack(side='left', fill='y')

            inner = tk.Frame(form, bg=CARD, padx=20, pady=16)
            inner.pack(side='left', fill='x', expand=True)

            PH_COLOR = "#6a6a78"

            def _make_placeholder_entry(parent, placeholder):
                entry = tk.Entry(parent, font=('Consolas', 10),
                                 bg=CARD, fg=PH_COLOR, insertbackground=TEXT,
                                 relief='flat', bd=0, highlightthickness=1,
                                 highlightbackground=BORDER, highlightcolor=ACCENT)
                entry.insert(0, placeholder)
                entry._has_placeholder = True

                def _focus_in(e):
                    if entry._has_placeholder:
                        entry.delete(0, 'end')
                        entry.config(fg=TEXT)
                        entry._has_placeholder = False
                def _focus_out(e):
                    if not entry.get().strip():
                        entry.insert(0, placeholder)
                        entry.config(fg=PH_COLOR)
                        entry._has_placeholder = True

                entry.bind("<FocusIn>", _focus_in)
                entry.bind("<FocusOut>", _focus_out)
                return entry

            def _add_field(label_text, placeholder):
                row = tk.Frame(inner, bg=CARD)
                row.pack(fill='x', pady=5)
                tk.Label(row, text=label_text, font=('微软雅黑', 10, 'bold'),
                         bg=CARD, fg=TEXT, width=10, anchor='w').pack(side='left')
                entry = _make_placeholder_entry(row, placeholder)
                entry.pack(side='left', fill='x', expand=True, ipady=6)
                return entry

            url_entry = _add_field("API_URL", "https://dashscope.aliyuncs.com/compatible-mode/v1/chat/completions")
            key_entry = _add_field("API_KEY", "sk-xxxxxxxxxxxxxxxxxxxxxxxx")
            mid_entry = _add_field("MODEL_ID", "deepseek-chat")

            # ── 可视化代码预览区 ──
            preview_label = tk.Frame(inner, bg=CARD)
            preview_label.pack(fill='x', pady=(12, 4))
            tk.Label(preview_label, text="配置预览", font=('微软雅黑', 9, 'bold'),
                     bg=CARD, fg=TEXT).pack(side='left')
            tk.Label(preview_label, text="  （可直接编辑）", font=('微软雅黑', 8),
                     bg=CARD, fg=PH_COLOR).pack(side='left')

            preview_frame = tk.Frame(inner, bg=CARD, highlightthickness=1,
                                     highlightbackground=BORDER, highlightcolor=ACCENT)
            preview_frame.pack(fill='x', pady=(0, 4))

            code_box = tk.Text(preview_frame, font=('Consolas', 9),
                               bg='#0d1117', fg='#c9d1d9',
                               insertbackground='#c9d1d9',
                               relief='flat', bd=0, highlightthickness=0,
                               height=8, wrap='word',
                               selectbackground=ACCENT,
                               padx=12, pady=10)
            code_box.pack(fill='x')

            def _update_preview(*_):
                url = "" if url_entry._has_placeholder else url_entry.get()
                key = "" if key_entry._has_placeholder else key_entry.get()
                mid = "" if mid_entry._has_placeholder else mid_entry.get()
                preview = {
                    "api_url": url or "https://...",
                    "api_key": key or "sk-xxx",
                    "model_id": mid or "model-name"
                }
                code_box.config(state='normal')
                code_box.delete("1.0", "end")
                code_box.insert("1.0", json.dumps(preview, indent=2, ensure_ascii=False))
                _syntax_highlight()

            for ent in (url_entry, key_entry, mid_entry):
                ent.bind("<KeyRelease>", _update_preview)

            def _syntax_highlight(*_):
                code_box.tag_remove("string", "1.0", "end")
                code_box.tag_remove("key", "1.0", "end")
                text = code_box.get("1.0", "end")
                for m in re.finditer(r'"([^"]*?)"\s*:', text):
                    start = f"1.0+{m.start()}c"
                    end = f"1.0+{m.end()}c"
                    code_box.tag_add("key", start, end)
                for m in re.finditer(r':\s*"([^"]*?)"', text):
                    start = f"1.0+{m.start()}c"
                    end = f"1.0+{m.end()}c"
                    code_box.tag_add("string", start, end)
                code_box.tag_config("key", color="#ff7b72")
                code_box.tag_config("string", color="#a5d6ff")

            code_box.bind("<KeyRelease>", _syntax_highlight)
            _update_preview()
            _syntax_highlight()

            def _apply():
                raw = code_box.get("1.0", "end").strip()
                try:
                    cfg = json.loads(raw)
                    url = cfg.get("api_url", "").strip()
                    key = cfg.get("api_key", "").strip()
                    mid = cfg.get("model_id", "").strip()
                except (json.JSONDecodeError, AttributeError):
                    url = "" if url_entry._has_placeholder else url_entry.get().strip()
                    key = "" if key_entry._has_placeholder else key_entry.get().strip()
                    mid = "" if mid_entry._has_placeholder else mid_entry.get().strip()
                if url.startswith("https://dashscope.aliyuncs.com/compatible-mode") and url_entry._has_placeholder:
                    url = ""
                if key in ("sk-xxx", "sk-xxxxxxxxxxxxxxxxxxxxxxxx") or key_entry._has_placeholder:
                    key = ""
                if mid == "deepseek-chat" and mid_entry._has_placeholder:
                    mid = ""
                if not url or not mid:
                    messagebox.showwarning("提示", "请填写 api_url 和 model_id", parent=win)
                    return
                self._save_current_keys_to_memory()
                self.url_var.set(url)
                self.model_var.set("🔧 自定义模型...")
                self.model_id_label.config(text="ID: " + mid)
                self._current_key_type = "other"
                self._custom_model_id = mid
                if key:
                    self._other_keys = [key]
                self._load_keys_to_ui()
                try: canvas.unbind_all("<MouseWheel>")
                except Exception: pass
                win.destroy()

            def _test_connection():
                url = "" if url_entry._has_placeholder else url_entry.get().strip()
                key = "" if key_entry._has_placeholder else key_entry.get().strip()
                mid = "" if mid_entry._has_placeholder else mid_entry.get().strip()
                if not url or not key or not mid:
                    messagebox.showwarning("提示", "请填写 API_URL、API_KEY 和 MODEL_ID", parent=win)
                    return

                test_btn.config(text=" 测试中... ", bg=DIM, fg=TEXT)
                win.update()

                def _do_test():
                    reply, ok, err = llm_service.test_connection(url, key, mid)
                    msg = reply if ok else err
                    win.after(0, lambda: _show_result(ok, msg))

                def _show_result(ok, msg):
                    test_btn.config(text="  测试连接  ", bg='#00d68f', fg='white')
                    if ok:
                        messagebox.showinfo("测试结果", f"✅ 连接成功\n\n{msg}", parent=win)
                    else:
                        messagebox.showerror("测试结果", f"❌ 连接失败\n\n{msg}", parent=win)

                threading.Thread(target=_do_test, daemon=True).start()

            btn_row = tk.Frame(inner, bg=CARD)
            btn_row.pack(fill='x', pady=(6, 0))

            test_btn = tk.Label(btn_row, text="  测试连接  ",
                                font=('微软雅黑', 10, 'bold'),
                                bg='#00d68f', fg='white', cursor='hand2',
                                padx=18, pady=8)
            test_btn.pack(side='left')
            test_btn.bind("<Button-1>", lambda e: _test_connection())

            apply_btn = tk.Label(btn_row, text="  应用配置  ",
                                 font=('微软雅黑', 10, 'bold'),
                                 bg=ACCENT, fg='white', cursor='hand2',
                                 padx=18, pady=8)
            apply_btn.pack(side='right')
            apply_btn.bind("<Button-1>", lambda e: _apply())

            grid.columnconfigure(0, weight=1)
            grid.columnconfigure(1, weight=1)
            canvas.yview_moveto(0)

        # ── 选中侧栏项 ──
        def _select(key, mode="provider"):
            state["key"] = key
            state["mode"] = mode
            for k, (fr, nl, cl, st) in sidebar_items.items():
                on = (k == key)
                fr.config(bg=SEL if on else PANEL)
                nl.config(bg=SEL if on else PANEL,
                          fg=TEXT if on else DIM,
                          font=('微软雅黑', 10, 'bold' if on else 'normal'))
                cl.config(bg=SEL if on else PANEL,
                          fg=TEXT if on else DIM)
            if mode == "custom":
                _render_custom()
            else:
                _render(key, search_var.get().strip())

        # ── 构建侧栏 ──
        tk.Label(sidebar, text="  官网渠道", font=('微软雅黑', 9, 'bold'),
                 bg=PANEL, fg=DIM, anchor='w').pack(fill='x', padx=10, pady=(14, 6))

        for pkey, emoji, name, color, prefix, desc in PROVIDERS:
            cnt = len(provider_models[pkey])
            if cnt == 0:
                continue
            row = tk.Frame(sidebar, bg=PANEL, cursor='hand2')
            row.pack(fill='x', padx=6, pady=1)

            st = tk.Frame(row, bg=color, width=3)
            st.pack(side='left', fill='y')

            nl = tk.Label(row, text=f"  {emoji}  {name}",
                          font=('微软雅黑', 10), bg=PANEL, fg=DIM,
                          anchor='w', padx=4, pady=9)
            nl.pack(side='left', fill='x', expand=True)
            cl = tk.Label(row, text=str(cnt), font=('微软雅黑', 9),
                          bg=PANEL, fg=DIM, padx=12)
            cl.pack(side='right')

            sidebar_items[pkey] = (row, nl, cl, st)
            for w in (row, st, nl, cl):
                w.bind("<Button-1>", lambda e, k=pkey: _select(k))

        # 分割线 + 自定义入口
        tk.Frame(sidebar, bg=BORDER, height=1).pack(fill='x', padx=14, pady=(12, 6))
        tk.Label(sidebar, text="  其  他", font=('微软雅黑', 9, 'bold'),
                 bg=PANEL, fg=DIM, anchor='w').pack(fill='x', padx=10, pady=(0, 6))

        cust_row = tk.Frame(sidebar, bg=PANEL, cursor='hand2')
        cust_row.pack(fill='x', padx=6, pady=1)
        cust_st = tk.Frame(cust_row, bg=ACCENT, width=3); cust_st.pack(side='left', fill='y')
        cust_nl = tk.Label(cust_row, text="  🔧  自定义模型",
                           font=('微软雅黑', 10), bg=PANEL, fg=DIM,
                           anchor='w', padx=4, pady=9)
        cust_nl.pack(side='left', fill='x', expand=True)
        cust_cl = tk.Label(cust_row, text="", bg=PANEL); cust_cl.pack(side='right')
        sidebar_items["__custom__"] = (cust_row, cust_nl, cust_cl, cust_st)
        for w in (cust_row, cust_st, cust_nl):
            w.bind("<Button-1>", lambda e: _select("__custom__", mode="custom"))

        # ── 搜索逻辑 ──
        def _on_search(*_):
            if state["mode"] == "custom":
                return
            _render(state["key"], search_var.get().strip())
        search_var.trace_add("write", _on_search)

        # ── 快捷键 ──
        win.bind("<Escape>", lambda e: win.destroy())
        win.bind("<Control-f>", lambda e: se.focus_set())

        # ── 初始渲染 ──
        _select("volcano")
        win.update_idletasks()
        win.grab_set()
        se.focus_set()
