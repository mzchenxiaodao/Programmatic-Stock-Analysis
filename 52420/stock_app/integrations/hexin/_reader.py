"""
同花顺桥接 - 内存读取器
封装 pymem 二级指针读取，attach 一次后复用
"""
from ._common import IS_WIN, HAS_PYMEM, _CODE_RE


class MemReader:
    """封装 pymem 二级指针读取，attach 一次后复用"""
    def __init__(self, process_name, offset, str_len, encoding):
        self.process_name = process_name
        self.offset = offset
        # 默认 32 字节：旧默认 6 在某些版本/状态下会截掉带前缀字符串的尾巴
        self.str_len = max(6, int(str_len or 32))
        # 实测 ascii 比 gbk 稳；保留配置项做向后兼容
        self.encoding = encoding or "ascii"
        self._pm = None
        self._pointer_addr = None
        # 失败现场（给诊断用）
        self.last_error = ""
        self.last_raw = b""
        self.last_addr = 0
        self.attach_attempts = 0
        self.attach_failures = 0
        self.read_ok_count = 0

    def attach(self):
        if self._pm is not None:
            return True
        if not HAS_PYMEM:
            self.last_error = "pymem 未安装"
            return False
        self.attach_attempts += 1
        try:
            import pymem
            import pymem.process
            self._pm = pymem.Pymem(self.process_name)
            mod = pymem.process.module_from_name(
                self._pm.process_handle, self.process_name)
            self._pointer_addr = mod.lpBaseOfDll + self.offset
            self.last_error = ""
            return True
        except Exception as e:
            self.attach_failures += 1
            etype = type(e).__name__
            msg = str(e) or repr(e)
            low = msg.lower()
            if "could not be found" in low or "not found" in low:
                hint = "进程未运行（同花顺没开？）"
            elif "access" in low or "denied" in low or "0x5" in msg:
                hint = "拒绝访问（同花顺以管理员启动？请同样以管理员启动主程序）"
            elif "module" in low and "not" in low:
                hint = "模块定位失败（进程名是否真的叫 {}？）".format(self.process_name)
            else:
                hint = msg
            self.last_error = "{}: {}".format(etype, hint)
            self._pm = None
            self._pointer_addr = None
            return False

    def detach(self):
        self._pm = None
        self._pointer_addr = None

    def read(self):
        """
        读一次。返回 6 位代码字符串，或 None。
        失败原因留在 self.last_error。
        """
        if self._pm is None and not self.attach():
            return None
        try:
            # 先读取指针地址处的值（二级指针的第一级）
            addr = self._pm.read_int(self._pointer_addr)
            self.last_addr = addr
            # 再读取指针指向的内容
            raw = self._pm.read_bytes(addr, self.str_len)
            self.last_raw = raw
            # ① 截断到 NUL（保留前缀字符）
            chunk = raw.split(b'\x00')[0]
            # ② 解码（按配置 → 失败则降级 ASCII）
            try:
                txt = chunk.decode(self.encoding, errors='ignore')
            except Exception:
                txt = chunk.decode('ascii', errors='ignore')
            # ③ 用正则找第一个"独立的 6 位数字"
            m = _CODE_RE.search(txt)
            if m:
                self.read_ok_count += 1
                self.last_error = ""
                return m.group(1)
            # ④ 兜底：纯数字串（无前缀）filter 后正好 6 位也算
            val = ''.join(ch for ch in txt if ch.isdigit())
            if len(val) == 6:
                self.read_ok_count += 1
                self.last_error = ""
                return val
            # 没找到：记录现场
            self.last_error = (
                "已 attach 但提不到 6 位代码: "
                "raw={!r} 解码后={!r} 净化={!r}(len={})"
            ).format(bytes(raw), txt, val, len(val))
            return None
        except Exception as e:
            self.last_error = "read 异常 ({}): {}".format(
                type(e).__name__, str(e) or repr(e))
            # 进程消失 / 偏移瞬时失效 → 解附加，下次循环重 attach
            self.detach()
            return None
