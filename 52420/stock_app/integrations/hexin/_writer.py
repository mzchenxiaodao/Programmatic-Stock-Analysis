"""
同花顺桥接 - 写方向
WriteProcessMemory + WM_HEXIN_PUSH (0x490)
"""
import ctypes

from ._common import IS_WIN, HAS_WIN32, HAS_PSUTIL, _safe_call
from ...infrastructure.logging import get_logger
log = get_logger(__name__)

# 常量
PROCESS_ALL_ACCESS  = 0x001F0FFF
MEM_COMMIT_RESERVE  = 0x1000 | 0x2000
PAGE_READWRITE      = 0x04
MEM_RELEASE         = 0x8000
WM_HEXIN_PUSH       = 0x490

# kernel32 句柄惰性初始化（非 Win 系统也能 import 这个模块）
_kernel32 = ctypes.windll.kernel32 if IS_WIN else None


def _get_prefix_byte(code):
    """
    根据股票代码前缀返回"市场前缀字节"。
    沿用《写入同花顺.py》里的实测对照表。
    """
    if "ST" in code.upper():
        return 0x16
    if code.startswith("6"):
        return 0x11
    if code.startswith("11"):
        return 0x13
    if code.startswith("12"):
        return 0x23
    if code.startswith("92"):
        return 0x97
    if code.startswith("43") or code.startswith("87") or code.startswith("83"):
        return 0x91
    if code.startswith("0") or code.startswith("3"):
        return 0x21
    return 0x21  # 兜底深市


def _find_hexin_pid():
    """枚举进程找 hexin.exe"""
    if not HAS_PSUTIL:
        return None
    import psutil
    for p in psutil.process_iter(['name']):
        try:
            if p.info['name'] and p.info['name'].lower() == 'hexin.exe':
                return p.pid
        except Exception:
            log.debug("枚举进程时跳过异常项")
            continue
    return None


def _find_hexin_main_hwnd(pid):
    """
    在指定 PID 下找到面积最大且标题以"同花顺"开头的可见窗口。
    返回 (hwnd, title) 或 (None, None)。
    """
    if not HAS_WIN32:
        return None, None
    import win32gui
    import win32process
    candidates = []

    def _cb(hwnd, _):
        try:
            if not win32gui.IsWindowVisible(hwnd):
                return True
            _, p = win32process.GetWindowThreadProcessId(hwnd)
            if p != pid:
                return True
            title = win32gui.GetWindowText(hwnd) or ""
            if title.startswith('同花顺'):
                r = win32gui.GetWindowRect(hwnd)
                area = (r[2] - r[0]) * (r[3] - r[1])
                candidates.append((hwnd, area, title))
        except Exception:
            log.debug("EnumWindows 回调跳过异常窗口")
        return True

    _safe_call(win32gui.EnumWindows, _cb, None)
    if not candidates:
        return None, None
    candidates.sort(key=lambda x: -x[1])
    return candidates[0][0], candidates[0][2]


def push_code_to_hexin(code, focus_back_hwnd=None, silencer=None):
    """
    把 code 推送给同花顺。返回 (ok: bool, reason: str)
    成功的 reason 形如 "0x11"（实际用的市场前缀，方便调试）。

    focus_back_hwnd：写完后焦点切回的窗口（一般传主程序 HWND）。
                     0x490 方案不抢焦点，但保留这个参数维持调用方签名。
    silencer: _PushSilencer 实例，用于标记已推送的代码
    """
    code = str(code or "").strip()
    if not (code.isdigit() and len(code) == 6):
        return False, "代码格式不对（应为 6 位数字）"
    if not IS_WIN:
        return False, "非 Windows 平台，不支持推送"
    if not HAS_WIN32:
        return False, "缺少 pywin32 (pip install pywin32)"
    if not HAS_PSUTIL:
        return False, "缺少 psutil (pip install psutil)"

    pid = _find_hexin_pid()
    if not pid:
        return False, "找不到同花顺进程（请先启动同花顺）"
    hwnd, title = _find_hexin_main_hwnd(pid)
    if not hwnd:
        return False, "找不到同花顺主窗口"

    proc = _kernel32.OpenProcess(PROCESS_ALL_ACCESS, False, pid)
    if not proc:
        return False, "OpenProcess 失败（可能权限不足；同花顺如以管理员启动，请同样以管理员启动本程序）"
    addr = None
    try:
        prefix = _get_prefix_byte(code)
        addr = _kernel32.VirtualAllocEx(
            proc, 0, 8, MEM_COMMIT_RESERVE, PAGE_READWRITE)
        if not addr:
            return False, "VirtualAllocEx 失败"
        payload = bytes([prefix]) + code.encode('ascii')
        written = ctypes.c_size_t(0)
        ok = _kernel32.WriteProcessMemory(
            proc, addr, payload, len(payload), ctypes.byref(written))
        if not ok:
            return False, "WriteProcessMemory 失败"
        # 自定义消息：同花顺主窗口收到后会跳转。lParam 为缓冲区地址
        import win32api
        win32api.SendMessage(hwnd, WM_HEXIN_PUSH, 0, addr)
        # 推送完登记静默期，让 watcher 别把"我自己推的代码"绕回来再触发联动
        if silencer:
            silencer.mark(code)
        return True, "0x{:02X}".format(prefix)
    except Exception as e:
        return False, "推送异常 ({}): {}".format(type(e).__name__,
                                                  str(e) or repr(e))
    finally:
        try:
            if addr:
                _kernel32.VirtualFreeEx(proc, addr, 0, MEM_RELEASE)
            _kernel32.CloseHandle(proc)
        except Exception:
            log.debug("释放进程资源失败")
