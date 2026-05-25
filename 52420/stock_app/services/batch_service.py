"""
批量分析服务
处理 Excel 读取、任务编排、数据持久化等业务逻辑
"""
import queue
import threading
import time
from datetime import datetime

import pandas as pd

from ..core import config as cfg_mod, history as hist_mod
from ..core.paths import DIRS
from ..core.data_logger import data_logger
from .ai_service import AIService


def read_stock_data(file_path):
    """读取 Excel，必须含【股票名称】【股票代码】，可选【涨停类别】"""
    df = pd.read_excel(file_path)
    cols = [c.strip() for c in df.columns]
    found = {}
    # 必填列
    for req in ['股票名称', '股票代码']:
        for c in cols:
            if req in c or c in req:
                found[req] = c
                break
    if len(found) < 2:
        raise ValueError("缺少列: {}".format(
            [r for r in ['股票名称', '股票代码'] if r not in found]))
    # 可选列：涨停类别
    category_col = None
    for c in cols:
        # 匹配各种变体：涨停类别 / 类别 / 标签 / 板块 / 概念
        if any(kw in c for kw in ['涨停类别', '类别', '细分标签', '板块标签']):
            category_col = c
            break

    rename_map = {found[r]: r for r in found if found[r] != r}
    if category_col and category_col != '涨停类别':
        rename_map[category_col] = '涨停类别'
    if rename_map:
        df = df.rename(columns=rename_map)

    df['股票名称'] = df['股票名称'].astype(str).str.strip().str.replace('*', '', regex=False)
    df['股票代码'] = df['股票代码'].astype(str).str.strip().str.replace(r'\D', '', regex=True).str.zfill(6).str[:6]
    if '涨停类别' in df.columns:
        df['涨停类别'] = df['涨停类别'].fillna('').astype(str).str.strip()
    else:
        df['涨停类别'] = ''  # 没有该列就填空
    df = df.drop_duplicates(subset=['股票代码'], keep='first').reset_index(drop=True)
    return df


class BatchTask:
    """批量分析任务"""

    def __init__(self, input_file, cfg, callbacks=None):
        """
        input_file: Excel 文件路径
        cfg: 配置字典
        callbacks: 回调函数字典
            - on_log(msg, tag): 日志回调
            - on_progress(done, ok, fail, total): 进度回调
            - on_complete(ok, fail, output_file): 完成回调
            - on_key_status(key_label, status, text): Key 状态回调
        """
        self.input_file = input_file
        self.cfg = cfg
        self.callbacks = callbacks or {}
        self._ai = AIService()

        self._running = False
        self._paused = threading.Event()
        self._shutdown = threading.Event()
        self._task_q = None
        self._df = None
        self._df_lock = threading.Lock()
        self._output_file = None
        self._fail_list = []

    @property
    def is_running(self):
        return self._running

    def pause(self):
        """暂停任务"""
        self._paused.set()

    def resume(self):
        """恢复任务"""
        self._paused.clear()

    def stop(self):
        """停止任务"""
        self._shutdown.set()
        self._paused.clear()

    def run(self):
        """执行批量分析任务"""
        self._running = True
        try:
            self._df = read_stock_data(self.input_file)
        except Exception as e:
            self._log("❌ 读取失败: " + str(e), 'fail')
            self._on_complete()
            return

        total = len(self._df)
        self._log("📊 共 {} 只股票".format(total), 'info')

        on_init = self.callbacks.get('on_init')
        if on_init:
            on_init(total)

        # 显示是否使用涨停类别
        has_category = '涨停类别' in self._df.columns and self._df['涨停类别'].str.len().sum() > 0
        if has_category:
            cat_count = (self._df['涨停类别'].str.len() > 0).sum()
            if self.cfg.get("use_category", True):
                self._log("📌 检测到「涨停类别」列  {}只有标签 → 已启用上下文增强".format(cat_count), 'purple')
            else:
                self._log("📌 检测到「涨停类别」列但开关已关闭，将忽略此列", 'dim')

        now = datetime.now()
        self._output_file = DIRS["output"] / "{}_{}.xlsx".format(
            self.cfg["output_prefix"], now.strftime('%Y%m%d_%H%M%S'))
        self._df['上涨原因分析'] = ''

        keys = [k for k in self.cfg.get("api_keys", []) if k.strip()]
        if not keys:
            self._log("❌ 没有可用 API Key", 'fail')
            self._on_complete()
            return

        self._task_q = queue.Queue()
        for idx, row in self._df.iterrows():
            category = row.get('涨停类别', '') if '涨停类别' in self._df.columns else ''
            self._task_q.put((idx, row['股票名称'], row['股票代码'], category))

        counter = [0]
        ok_cnt = [0]
        fail_cnt = [0]

        def _worker(api_key, key_label):
            while not self._shutdown.is_set():
                if self._paused.is_set():
                    self._key_status(key_label, 'idle', '已暂停')
                    while self._paused.is_set() and not self._shutdown.is_set():
                        time.sleep(0.3)
                    if self._shutdown.is_set():
                        break
                    self._key_status(key_label, 'idle')
                try:
                    idx, sname, scode, category = self._task_q.get(timeout=2)
                except queue.Empty:
                    break

                self._key_status(key_label, 'running', "{} ({})".format(sname, scode))
                # 富日志：显示类别
                category_str = "  📌 {}".format(category) if category else ""
                self._log("[{}] 🔍 ({}/{}) {} ({}){}".format(
                    key_label, counter[0] + 1, total, sname, scode, category_str), 'accent')

                # 用类别感知的 prompt 调用 AI
                t0 = time.time()

                # 局部日志：写入 batch 日志
                def _on_log(msg, tag='dim'):
                    self._log("  [{}] {}".format(key_label, msg), tag)

                result, ok, sources = self._ai.analyze_stock(
                    sname, scode, api_key, self.cfg,
                    on_log=_on_log if self.cfg.get("verbose_batch", True) else None,
                    category=category)
                elapsed = time.time() - t0
                src_n = len(sources)

                with self._df_lock:
                    self._df.at[idx, '上涨原因分析'] = result
                    counter[0] += 1
                    done = counter[0]
                    if ok:
                        ok_cnt[0] += 1
                    else:
                        fail_cnt[0] += 1
                        self._fail_list.append((sname, scode))
                    # 🛡️ 间隔写盘（每 10 只 / 末尾兜底）：避免每次都全量重写 xlsx 阻塞 worker
                    #    跑批中实时持久化走 CSV（快），xlsx 仅周期性写一次
                    try:
                        csv_path = self._output_file.with_suffix(".csv")
                        self._df.to_csv(csv_path, index=False, encoding="utf-8-sig")
                    except Exception:
                        data_logger.warning("batch", "CSV 间隔写盘失败")
                    if done % 10 == 0 or done == total:
                        try:
                            self._df.to_excel(self._output_file, index=False)
                        except Exception:
                            data_logger.warning("batch", "Excel 间隔写盘失败")
                    try:
                        hist_mod.save_history(sname, scode, result, success=ok, category=category)
                        if ok:
                            cfg_mod.learn_stocks([(sname, scode)])
                    except Exception:
                        data_logger.warning("batch", "保存历史记录失败: {}({})".format(sname, scode))

                self._key_status(key_label, 'ok' if ok else 'fail',
                                 "{} ({})".format(sname, scode))
                icon = '✅' if ok else '❌'
                tag = 'ok' if ok else 'fail'
                self._log("[{}] {} {} ({}) | {}字 | 数据源 {} | 耗时 {:.1f}s | {}/{}".format(
                    key_label, icon, sname, scode,
                    len(result), src_n, elapsed, done, total), tag)

                self._progress(done, ok_cnt[0], fail_cnt[0], total)

                self._task_q.task_done()
                if not self._shutdown.is_set():
                    time.sleep(self.cfg["request_delay"])

        threads = []
        for i, key in enumerate(keys):
            lbl = "Key-{}".format(i + 1)
            t = threading.Thread(target=_worker, args=(key, lbl),
                                 daemon=True, name=lbl)
            threads.append(t)
            t.start()

        self._task_q.join()

        # 备份
        backup = DIRS["backup"] / "{}_{}.xlsx".format(
            self.cfg["output_prefix"], now.strftime('%Y%m%d_%H%M%S'))
        self._df.to_excel(backup, index=False)

        try:
            cfg_mod.learn_stocks([(r['股票名称'], r['股票代码']) for _, r in self._df.iterrows()])
        except Exception:
            data_logger.warning("batch", "批量学习股票名称失败")

        self._log("=" * 52, 'dim')
        self._log("🎉  完成！✅{} ❌{}  输出: {}".format(
            ok_cnt[0], fail_cnt[0], self._output_file.name), 'ok')

        self._running = False
        self._on_complete(ok_cnt[0], fail_cnt[0], str(self._output_file))

    def _log(self, msg, tag='info'):
        """日志回调"""
        on_log = self.callbacks.get('on_log')
        if on_log:
            on_log(msg, tag)

    def _progress(self, done, ok, fail, total):
        """进度回调"""
        on_progress = self.callbacks.get('on_progress')
        if on_progress:
            on_progress(done, ok, fail, total)

    def _key_status(self, key_label, status, text=''):
        """Key 状态回调"""
        on_key_status = self.callbacks.get('on_key_status')
        if on_key_status:
            on_key_status(key_label, status, text)

    def _on_complete(self, ok=0, fail=0, output_file=''):
        """完成回调"""
        on_complete = self.callbacks.get('on_complete')
        if on_complete:
            on_complete(ok, fail, output_file)

    def get_dataframe(self):
        """获取当前 DataFrame"""
        return self._df

    def get_output_file(self):
        """获取输出文件路径"""
        return self._output_file
