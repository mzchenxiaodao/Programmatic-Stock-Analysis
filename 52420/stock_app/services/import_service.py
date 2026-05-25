"""
导入服务
处理 Excel 导入、历史记录更新等业务逻辑
"""
import json
import shutil
from pathlib import Path
from typing import Tuple, List, Dict, Optional


def read_excel_tags(excel_path: str) -> Tuple[Dict[str, str], Optional[str]]:
    """
    从 Excel 读取股票名称到细分标签的映射

    Args:
        excel_path: Excel 文件路径

    Returns:
        (name_to_sub, error_message)
        成功时 error_message 为 None
    """
    try:
        import pandas as pd
    except ImportError:
        return {}, "需要 pandas: pip install pandas openpyxl"

    try:
        df = pd.read_excel(excel_path)
    except Exception as e:
        return {}, "Excel 打不开: {}".format(e)

    if '股票名称' not in df.columns:
        return {}, "Excel 中必须包含 '股票名称' 列（当前列：{}）".format(list(df.columns))
    if df.shape[1] < 7:
        return {}, "Excel 至少要有 7 列（G 列 = 细分标签），当前只有 {} 列".format(df.shape[1])

    # 建立 名称 → 细分标签 映射（G 列 = 第 7 列，索引 6）
    sub_series = df.iloc[:, 6]
    name_to_sub = {}
    for idx, row in df.iterrows():
        name = str(row['股票名称']).strip()
        sub_val = sub_series.iloc[idx] if hasattr(sub_series, 'iloc') else sub_series[idx]
        sub = str(sub_val).strip() if pd.notna(sub_val) else ''
        if name and sub and sub.lower() != 'nan':
            name_to_sub[name] = sub

    if not name_to_sub:
        return {}, "G 列里一个有效的细分标签都没找到。"

    return name_to_sub, None


def load_history_records(date_key: str) -> Tuple[List[dict], Optional[str]]:
    """
    加载历史记录

    Args:
        date_key: 日期键 (YYYYMMDD)

    Returns:
        (records, error_message)
    """
    from ..core.paths import DIRS
    history_file = Path(DIRS["history"]) / "{}.json".format(date_key)

    if not history_file.exists():
        return [], "找不到历史文件: {}".format(history_file)

    try:
        with open(history_file, 'r', encoding='utf-8') as f:
            records = json.load(f)
        return records, None
    except Exception as e:
        return [], "历史文件损坏: {}".format(e)


def backup_history_file(date_key: str) -> Tuple[Optional[Path], Optional[str]]:
    """
    备份历史文件

    Args:
        date_key: 日期键

    Returns:
        (backup_path, error_message)
    """
    from ..core.paths import DIRS
    history_file = Path(DIRS["history"]) / "{}.json".format(date_key)

    if not history_file.exists():
        return None, "历史文件不存在"

    try:
        backup = history_file.with_suffix(".json.bak")
        shutil.copy(history_file, backup)
        return backup, None
    except Exception as e:
        return None, "备份失败: {}".format(e)


def record_has_tag(rec: dict) -> bool:
    """判断记录是否已有细分标签"""
    if rec.get('category'):
        return True
    # 向后兼容：旧版 content 里嵌入的标签
    content = (rec.get('content') or '')[:200]
    return '【细分标签】' in content


def apply_tags_to_records(
    records: List[dict],
    name_to_sub: Dict[str, str],
    skip_existing: bool = True
) -> Tuple[int, int, int, List[str]]:
    """
    将标签应用到历史记录

    Args:
        records: 历史记录列表
        name_to_sub: 名称到标签的映射
        skip_existing: 是否跳过已有标签的记录

    Returns:
        (updated, skipped_has_tag, skipped_no_match, log_lines)
    """
    updated = 0
    skipped_has_tag = 0
    skipped_no_match = 0
    log_lines = []

    for rec in records:
        name = (rec.get('name', '') or '').strip()
        if name not in name_to_sub:
            skipped_no_match += 1
            continue
        sub = name_to_sub[name]

        # 判断是否已有标签
        if record_has_tag(rec):
            if skip_existing:
                # 跳过模式：已有标签的不改
                skipped_has_tag += 1
                continue
            else:
                # 覆盖模式：更新为新标签
                rec['category'] = sub
                updated += 1
                log_lines.append("↻ {} → {}".format(name, sub))
                continue

        # 没有标签：直接写 category
        rec['category'] = sub
        updated += 1
        log_lines.append("✓ {} → {}".format(name, sub))

    return updated, skipped_has_tag, skipped_no_match, log_lines


def save_history_records(date_key: str, records: List[dict]) -> Optional[str]:
    """
    保存历史记录

    Args:
        date_key: 日期键
        records: 记录列表

    Returns:
        error_message 或 None
    """
    from ..core.paths import DIRS
    history_file = Path(DIRS["history"]) / "{}.json".format(date_key)

    try:
        with open(history_file, 'w', encoding='utf-8') as f:
            json.dump(records, f, ensure_ascii=False, indent=2)
        return None
    except Exception as e:
        return "写入失败: {}".format(e)
