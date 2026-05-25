"""
同花顺桥接 - 诊断功能
能力查询和活体诊断
"""
from ._common import IS_WIN, HAS_WIN32, HAS_PYMEM, HAS_PSUTIL
from ._reader import MemReader
from ._writer import _find_hexin_pid, _find_hexin_main_hwnd
from ...infrastructure.logging import get_logger
log = get_logger(__name__)


def capabilities():
    return {
        "platform_ok": IS_WIN,
        "can_read_mem": IS_WIN and HAS_PYMEM,
        "can_write": IS_WIN and HAS_WIN32 and HAS_PSUTIL,
        "has_win32": HAS_WIN32,
        "has_pymem": HAS_PYMEM,
        "has_psutil": HAS_PSUTIL,
    }


def diagnose():
    """返回诊断字符串，用户看一眼就知道哪能用哪不能用"""
    c = capabilities()
    lines = []
    lines.append("平台: " + ("Windows ✅" if c["platform_ok"] else "非 Windows ❌"))
    lines.append("pywin32: " + ("已安装 ✅" if c["has_win32"]
                                 else "未安装 ❌  pip install pywin32"))
    lines.append("pymem: "   + ("已安装 ✅" if c["has_pymem"]
                                 else "未安装 ❌  pip install pymem"))
    lines.append("psutil: "  + ("已安装 ✅" if c["has_psutil"]
                                 else "未安装 ❌  pip install psutil"))
    lines.append("─" * 36)
    lines.append("📥 跟随同花顺 (读): " +
                  ("可用 ✅" if c["can_read_mem"] else "不可用 ❌"))
    lines.append("📤 推送同花顺 (写): " +
                  ("可用 ✅" if c["can_write"] else "不可用 ❌"))
    pid = _find_hexin_pid() if c["has_psutil"] else None
    if pid:
        hwnd, title = _find_hexin_main_hwnd(pid)
        if hwnd:
            lines.append("同花顺进程: ✅ PID={} HWND={}".format(pid, hwnd))
            lines.append("  └─ 主窗口标题: " + (title or "<空>"))
        else:
            lines.append("同花顺进程: PID={} 但找不到主窗口".format(pid))
    else:
        lines.append("同花顺进程: 未检测到 ❌")
    return "\n".join(lines)


def diagnose_now(offset=0x1E9A5B0, process_name="hexin.exe",
                 str_len=32, encoding="ascii"):
    """活体诊断：同步跑一次完整探测，把每条路径的具体失败原因写出来。"""
    out = [diagnose(), "─" * 36, "【实时探测】"]

    # 1) 读：内存法
    if HAS_PYMEM and IS_WIN:
        r = MemReader(process_name, offset, str_len, encoding)
        if r.attach():
            v = r.read()
            if v:
                out.append("内存法 ✅ 当前读到 → {}  (基址+偏移={})".format(
                    v, hex(r._pointer_addr)))
            else:
                out.append("内存法 ⚠️ attach 成功但 read 没拿到 6 位代码")
                out.append("    └─ 失败原因: " + (r.last_error or "未知"))
                out.append("    └─ 指针目标地址: " + hex(r.last_addr))
                try:
                    hex_dump = " ".join("{:02X}".format(b) for b in r.last_raw)
                    out.append("    └─ 原始 6 字节: " + hex_dump)
                except Exception:
                    log.debug("格式化 hex dump 失败")
                out.append("    💡 这通常意味着偏移漂移了。试着改 settings 里的 hexin_offset。")
        else:
            out.append("内存法 ❌ attach 失败")
            out.append("    └─ " + (r.last_error or "未知错误"))
            if "拒绝访问" in r.last_error:
                out.append("    💡 解决方案：右键主程序 → 以管理员身份运行")
    elif not HAS_PYMEM:
        out.append("内存法 ⊘ 跳过 (pymem 未安装)")
    else:
        out.append("内存法 ⊘ 跳过 (非 Windows)")

    # 2) 写：进程定位
    if IS_WIN and HAS_PSUTIL and HAS_WIN32:
        pid = _find_hexin_pid()
        if pid:
            hwnd, title = _find_hexin_main_hwnd(pid)
            if hwnd:
                out.append("推送链路 ✅ PID={} HWND={} 标题={!r}".format(
                    pid, hwnd, title))
            else:
                out.append("推送链路 ⚠️ 找到 PID={} 但无可见主窗口".format(pid))
        else:
            out.append("推送链路 ⊘ 同花顺进程未找到")
    else:
        out.append("推送链路 ⊘ 跳过 (缺 pywin32/psutil 或非 Windows)")

    return "\n".join(out)
