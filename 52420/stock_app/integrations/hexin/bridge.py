"""
同花顺双向桥（v10.0 重构版）
═══════════════════════════════════════════════════════════════════
原 593 行单文件已拆分为：
  - _common.py   : 平台探测、工具函数
  - _reader.py   : 内存读取器 (MemReader)
  - _writer.py   : 写方向 (push_code_to_hexin)
  - _silencer.py : 防回环静默器 (PushSilencer)
  - _watcher.py  : 读监听器 (HexinReadWatcher)
  - _diag.py     : 诊断功能

本文件保留公共 API 入口，保持向后兼容。
═══════════════════════════════════════════════════════════════════
"""
from ._common import IS_WIN, HAS_WIN32, HAS_PYMEM, HAS_PSUTIL
from ._writer import push_code_to_hexin as _push_raw
from ._writer import _find_hexin_pid, _find_hexin_main_hwnd
from ._watcher import HexinReadWatcher
from ._silencer import PushSilencer
from ._diag import capabilities, diagnose, diagnose_now

# 全局静默器实例
_push_silencer = PushSilencer(ttl=10.0)


def push_code_to_hexin(code, focus_back_hwnd=None):
    """公共 API：推送代码到同花顺"""
    return _push_raw(code, focus_back_hwnd, silencer=_push_silencer)


def create_watcher(on_change, on_status=None, enabled_fn=None, settings=None):
    """公共 API：创建监听器实例"""
    return HexinReadWatcher(
        on_change=on_change,
        on_status=on_status,
        enabled_fn=enabled_fn,
        settings=settings,
        silencer=_push_silencer
    )


# 向后兼容导出
__all__ = [
    'push_code_to_hexin',
    'create_watcher',
    'HexinReadWatcher',
    'capabilities',
    'diagnose',
    'diagnose_now',
    'IS_WIN',
    'HAS_WIN32',
    'HAS_PYMEM',
    'HAS_PSUTIL',
]
