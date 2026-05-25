"""API Tab — 测试对话 Mixin"""
import threading
import tkinter as tk
from tkinter import messagebox

from ...core import config as cfg_mod
from ...services.llm_service import llm_service


class TestChatMixin:
    """测试对话弹窗（获取当前 Key/模型 + 打开聊天窗口）"""

    def _get_active_api_key(self):
        """获取当前激活 Key 池的第一个 Key"""
        self._save_current_keys_to_memory()
        if self._current_key_type == "volcano":
            keys = self._volcano_keys
        elif self._current_key_type == "other":
            keys = self._other_keys
        else:
            keys = self._qianfan_keys
        return keys[0] if keys else ""

    def _get_active_model_id(self):
        """获取当前选中模型的 ID"""
        disp = self.model_var.get().strip()
        if disp.startswith("🔧") and self._custom_model_id:
            return self._custom_model_id
        return cfg_mod.display_name_to_model_id(disp)

    def _open_test_chat(self):
        """打开测试对话弹窗"""
        C = self.C
        url = self.url_var.get().strip()
        model = self._get_active_model_id()
        api_key = self._get_active_api_key()

        if not api_key:
            messagebox.showwarning("提示", "请先添加 API Key", parent=self.frame)
            return

        win = tk.Toplevel(self.frame)
        win.title(f"测试对话 — {model}")
        win.configure(bg=C['bg'])

        # ── 输入区（先 pack side='bottom'，钉死在窗口底部）──
        INPUT_BG = "#1e2130"
        BORDER_BG = "#3a3f50"
        bottom = tk.Frame(win, bg=INPUT_BG,
                          highlightthickness=1, highlightbackground=BORDER_BG)
        bottom.pack(fill='x', side='bottom')
        inner = tk.Frame(bottom, bg=INPUT_BG)
        inner.pack(fill='x', padx=12, pady=10)

        entry = tk.Entry(inner, font=('微软雅黑', 11),
                         bg=INPUT_BG, fg='#e6edf6',
                         insertbackground='#e6edf6',
                         relief='flat', bd=0, highlightthickness=2,
                         highlightbackground=BORDER_BG,
                         highlightcolor=C['accent'])
        entry.pack(side='left', fill='x', expand=True, ipady=8, padx=(0, 8))

        send_btn = tk.Label(bottom, text="  发 送 ",
                            font=('微软雅黑', 10, 'bold'),
                            bg=C['accent'], fg='white', cursor='hand2',
                            padx=20, pady=8)
        send_btn.pack(side='right')

        # ── 标题栏（side='top'）──
        hdr = tk.Frame(win, bg=C['panel'])
        hdr.pack(fill='x', side='top')
        tk.Label(hdr, text=f"  💬  {model}", font=('微软雅黑', 10, 'bold'),
                 bg=C['panel'], fg=C['accent'], anchor='w').pack(side='left', padx=8, pady=8)
        tk.Label(hdr, text=url, font=('Consolas', 7),
                 bg=C['panel'], fg=C['dim'], anchor='w').pack(side='left', padx=8, pady=8)

        # ── 聊天记录（中间，自动扩缩）──
        chat_box = tk.Text(win, font=('微软雅黑', 10),
                           bg=C['card'], fg=C['text'],
                           insertbackground=C['text'], relief='flat',
                           wrap='word', state='disabled',
                           padx=12, pady=10)
        chat_box.pack(fill='both', expand=True, padx=12, pady=(8, 4))

        chat_box.tag_config("user", foreground=C['accent'], font=('微软雅黑', 10, 'bold'))
        chat_box.tag_config("ai", foreground=C['green'])
        chat_box.tag_config("err", foreground=C['red'])
        chat_box.tag_config("sys", foreground=C['dim'], font=('微软雅黑', 9))
        chat_box.tag_config("sep", foreground=C['border'])

        # 初始消息
        chat_box.config(state='normal')
        chat_box.insert('end', f"模型: {model}\n", "sys")
        chat_box.insert('end', f"API:  {url}\n", "sys")
        chat_box.insert('end', "输入消息后按 Enter 或点击发送\n\n", "sys")
        chat_box.config(state='disabled')

        def append_chat(tag, text):
            chat_box.config(state='normal')
            chat_box.insert('end', text, tag)
            chat_box.see('end')
            chat_box.config(state='disabled')

        def on_send(event=None):
            msg = entry.get().strip()
            if not msg:
                return
            entry.delete(0, 'end')
            append_chat("sep", "─" * 40 + "\n")
            append_chat("user", f"你: {msg}\n")

            def _do():
                reply, ok, err = llm_service.send_message(url, api_key, model, msg)
                if ok:
                    win.after(0, lambda: append_chat("ai", f"AI: {reply}\n\n"))
                else:
                    win.after(0, lambda: append_chat("err", f"❌ {err}\n\n"))
            threading.Thread(target=_do, daemon=True).start()

        entry.bind("<Return>", on_send)
        send_btn.bind("<Button-1>", on_send)
        win.bind("<Escape>", lambda e: win.destroy())

        # ── 所有控件创建完毕后再设置窗口尺寸 ──
        win.update_idletasks()
        win.minsize(450, 350)
        win.geometry("600x500")
        entry.focus_set()
        win.grab_set()
