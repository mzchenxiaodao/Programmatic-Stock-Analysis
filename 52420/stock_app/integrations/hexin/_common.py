"""
同花顺桥接 - 公共基础设施
平台探测、工具函数、常量定义
"""
import ctypes
import re
import sys
import threading
import time

from ...infrastructure.logging import get_logger
log = get_logger(__name__)

# ════════════════════════════════════════════════════════════════
# 平台 / 依赖能力探测
# ════════════════════════════════════════════════════════════════
IS_WIN = sys.platform == "win32"

try:
    import win32api      # type: ignore
    import win32gui      # type: ignore
    import win32process  # type: ignore
    HAS_WIN32 = True
except Exception:
    HAS_WIN32 = False

try:
    import psutil  # type: ignore
    HAS_PSUTIL = True
except Exception:
    HAS_PSUTIL = False

try:
    import pymem          # type: ignore
    import pymem.process  # type: ignore
    HAS_PYMEM = True
except Exception:
    HAS_PYMEM = False


# 6 位股票代码（沪深 A 股 + 创业板 + 科创板 + 北交所等）—— 由 text_utils 统一管理
from ...core.text_utils import _CODE_RE


# ════════════════════════════════════════════════════════════════
# 工具
# ════════════════════════════════════════════════════════════════
def _safe_call(fn, *a, **kw):
    """调任何 win32 函数都包一下，防止偶发抛错把监听线程拖死"""
    try:
        return fn(*a, **kw)
    except Exception:
        log.debug("_safe_call 异常: %s", fn.__name__ if hasattr(fn, '__name__') else fn)
        return None


def _extract_code_from_text(text):
    """从字符串里挑出 6 位股票代码（取第一个匹配）"""
    if not text:
        return None
    m = _CODE_RE.search(text)
    return m.group(1) if m else None
