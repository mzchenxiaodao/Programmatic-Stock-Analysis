"""
HexinService — 同花顺联动的业务逻辑

从 settings_tab.py 抽出:
  - diagnose: 活体诊断
  - test_push: 测试推送
  - save_settings: 配置校验 + 持久化
"""
from ..core import config as cfg_mod


class HexinService:

    @staticmethod
    def diagnose(settings=None):
        """
        执行同花顺活体诊断。

        Args:
            settings: 配置字典，为 None 时自动从 cfg_mod 加载

        Returns:
            str: 诊断结果文本
        """
        if settings is None:
            settings = cfg_mod.load_settings()
        try:
            from ..integrations.hexin import bridge as hexin
            try:
                off_raw = settings.get("hexin_offset", "0x1E9A5B0")
                if isinstance(off_raw, int):
                    offset = off_raw
                else:
                    off_raw = str(off_raw)
                    offset = int(off_raw, 16) if off_raw.lower().startswith("0x") \
                        else int(off_raw)
            except (ValueError, TypeError):
                offset = 0x1E9A5B0
            return hexin.diagnose_now(
                offset=offset,
                process_name=settings.get("hexin_process_name", "hexin.exe"),
                str_len=int(settings.get("hexin_string_length", 32)),
                encoding=settings.get("hexin_encoding", "ascii"),
            )
        except Exception as e:
            import traceback
            return "诊断过程异常: " + repr(e) + "\n\n" + traceback.format_exc()

    @staticmethod
    def test_push(code):
        """
        测试一次推送：让同花顺跳到指定代码。

        Args:
            code: 股票代码

        Returns:
            tuple: (ok: bool, reason: str)
        """
        try:
            from ..integrations.hexin import bridge as hexin
            return hexin.push_code_to_hexin(code)
        except Exception as e:
            return False, repr(e)

    @staticmethod
    def save_settings(offset, proc, enc, poll, enabled):
        """
        校验并保存同花顺配置。

        Returns:
            tuple: (ok: bool, error_msg: str or None)
        """
        # 偏移量校验
        if not offset.startswith('0x'):
            offset = '0x' + offset
        try:
            int(offset, 16)
        except ValueError:
            return False, "偏移量格式无效，必须是 0x 开头的十六进制数"

        # 轮询间隔校验
        try:
            poll_val = max(10, int(poll))
        except ValueError:
            poll_val = 30

        s = cfg_mod.load_settings()
        s['hexin_watcher_enabled'] = enabled
        s['hexin_offset'] = offset
        s['hexin_process_name'] = proc or 'hexin.exe'
        s['hexin_encoding'] = enc or 'gbk'
        s['hexin_poll_ms'] = poll_val
        cfg_mod.save_settings(s)
        return True, None
