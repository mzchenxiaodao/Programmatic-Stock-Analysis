"""
DailyReportExportService — 一键复盘日报导出

把本地已有数据（板块快照 + 历史记录 + AI 分析结果）聚合成一份
完整的 Markdown / HTML 报告，方便分享或归档。

数据源（按优先级）:
  1. sector_snapshots/{date}.json   — 板块榜单 + 涨停雷达
  2. history/{date}.json            — 当日 AI 分析记录
  3. config/favorites.json          — 自选股表现
  4. ConsecutiveLimitService         — 连板梯队（v11 合并后）

不发起任何外部请求；快盘后离线也能跑。
"""
import os
from datetime import datetime
from pathlib import Path

from ..core import sector_snapshot as snap_mod
from ..core import history as hist_mod
from ..core import config as cfg_mod
from ..core.paths import DIRS


LIMIT_UP_THRESHOLD = 9.7


# ════════════════════════════════════════════════════════
# Markdown 段构造
# ════════════════════════════════════════════════════════
def _md_header(date_key):
    ymd = "{}-{}-{}".format(date_key[:4], date_key[4:6], date_key[6:8])
    return [
        "# 📋 复盘日报 · {}".format(ymd),
        "",
        "_由 涨停复盘分析工具 自动生成 · 生成时间 {}_".format(
            datetime.now().strftime("%Y-%m-%d %H:%M:%S")),
        "",
    ]


def _md_radar_summary(snap):
    """涨停雷达总览"""
    radar = snap.get('radar') or []
    if not radar:
        return ["## 📡 涨停雷达", "", "_当日无涨停雷达数据_", ""]

    lu = [s for s in radar if float(s.get('change_pct', 0)) >= LIMIT_UP_THRESHOLD]
    avg = sum(float(s.get('change_pct', 0)) for s in radar) / len(radar)
    mx = max(float(s.get('change_pct', 0)) for s in radar)

    lines = [
        "## 📡 涨停雷达",
        "",
        "| 指标 | 数值 |",
        "|---|---|",
        "| 涨停股数 | **{} 只** |".format(len(lu)),
        "| 涨幅榜数 | {} 只 |".format(len(radar)),
        "| 平均涨幅 | +{:.2f}% |".format(avg),
        "| 最高涨幅 | +{:.2f}% |".format(mx),
        "",
        "### 涨停股清单（前 30 只）",
        "",
        "| 名称 | 代码 | 现价 | 涨幅 |",
        "|---|---|---|---|",
    ]
    for s in lu[:30]:
        lines.append("| {} | `{}` | {:.2f} | +{:.2f}% |".format(
            s.get('name', ''), str(s.get('code', '')).zfill(6),
            float(s.get('price', 0)), float(s.get('change_pct', 0))))
    if len(lu) > 30:
        lines.append("| _… 还有 {} 只省略_ |  |  |  |".format(len(lu) - 30))
    lines.append("")
    return lines


def _md_sectors(snap):
    """板块榜单 Top 10"""
    sectors = snap.get('sectors') or []
    if not sectors:
        return []
    lines = [
        "## 🏭 强势板块 Top 10",
        "",
        "| 排名 | 板块 | 涨幅 | 主力净流入(亿) | 龙头 |",
        "|---|---|---|---|---|",
    ]
    sorted_sec = sorted(
        sectors,
        key=lambda x: -float(x.get('change_pct', 0)))[:10]
    for i, s in enumerate(sorted_sec, 1):
        inflow = float(s.get('main_inflow', 0)) / 1e8
        lines.append("| {} | **{}** | +{:.2f}% | {:+.2f} | {} (+{:.2f}%) |".format(
            i, s.get('name', ''), float(s.get('change_pct', 0)),
            inflow, s.get('leader_name', '—'),
            float(s.get('leader_pct', 0))))
    lines.append("")
    return lines


def _md_ladder(date_key):
    """连板梯队（基于 USER 的 ConsecutiveLimitService）"""
    try:
        from .consecutive_limit_service import ConsecutiveLimitService
        svc = ConsecutiveLimitService()
        data = svc.get_today_streaks(force_refresh=False) or {}
    except Exception:
        return []

    ladder = data.get('ladder') or {}
    if not ladder:
        return []

    lines = ["## 🪜 连板梯队", ""]

    # USER 的 ladder 结构是 {streak_count(int): [stock,...]}，按 streak 倒序
    try:
        streak_keys = sorted(
            (k for k in ladder.keys() if isinstance(k, int) or
                (isinstance(k, str) and k.isdigit())),
            key=lambda x: -int(x))
    except Exception:
        streak_keys = list(ladder.keys())

    for k in streak_keys:
        stocks = ladder.get(k) or []
        emoji = '🔥' if int(k) >= 4 else '🟡' if int(k) == 3 else '🟢' if int(k) == 2 else '⚪'
        label = "{} 连板".format(k) if int(k) > 1 else "1 板（首板）"
        lines.append("### {} {} · {} 只".format(emoji, label, len(stocks)))
        lines.append("")
        if stocks:
            lines.append("| 名称 | 代码 | 连板 | 今涨 |")
            lines.append("|---|---|---|---|")
            for s in stocks[:20]:
                lines.append("| {} | `{}` | {} 天 | {:+.2f}% |".format(
                    s.get('name', ''),
                    str(s.get('code', '')).zfill(6),
                    s.get('streak', k),
                    float(s.get('change_pct', 0) or 0)))
            if len(stocks) > 20:
                lines.append("| _… 还有 {} 只省略_ |  |  |  |".format(
                    len(stocks) - 20))
        else:
            lines.append("_无_")
        lines.append("")

    # 历史趋势
    try:
        history = svc.get_history_stats(days=10)
    except Exception:
        history = []
    if history:
        lines.append("### 📈 最近 10 日连板趋势")
        lines.append("")
        lines.append("| 日期 | 总连板 | 分布 |")
        lines.append("|---|---|---|")
        for d in history:
            dist = d.get('streak_counts') or {}
            dist_str = "、".join(
                "{}板×{}".format(k, v)
                for k, v in sorted(dist.items(),
                    key=lambda kv: -(int(kv[0]) if str(kv[0]).isdigit() else 0)))
            lines.append("| {} | {} | {} |".format(
                d.get('date', ''), d.get('total', 0), dist_str or '—'))
        lines.append("")

    return lines


def _md_history(date_key):
    """当日 AI 分析记录摘要"""
    try:
        recs = hist_mod.load_history(date_key)
    except Exception:
        recs = []
    if not recs:
        return []
    lines = [
        "## 🤖 当日 AI 分析记录",
        "",
        "共 **{}** 条记录".format(len(recs)),
        "",
        "| 时间 | 名称 | 代码 | 分类 | 备注 |",
        "|---|---|---|---|---|",
    ]
    for r in recs[:50]:
        ts = (r.get('created_at') or '')[-8:]
        note = (r.get('note') or '').replace('|', '/').replace('\n', ' ')
        if len(note) > 30: note = note[:28] + '…'
        lines.append("| {} | {} | `{}` | {} | {} |".format(
            ts, r.get('name', ''), str(r.get('code', '')).zfill(6),
            r.get('category', '—'), note or '—'))
    if len(recs) > 50:
        lines.append("| _… 还有 {} 条省略_ |  |  |  |  |".format(len(recs) - 50))
    lines.append("")
    return lines


def _md_favorites_summary():
    """自选股快照（仅列出，无实时行情）"""
    try:
        favs = cfg_mod.load_favorites()
    except Exception:
        favs = []
    if not favs:
        return []
    lines = [
        "## ⭐ 自选股",
        "",
        "共 **{}** 只".format(len(favs)),
        "",
    ]
    # 按 tag 分组
    by_tag = {}
    for f in favs:
        tag = f.get('tag') or '未分组'
        by_tag.setdefault(tag, []).append(f)
    for tag, group in sorted(by_tag.items()):
        lines.append("**{}** · {} 只: {}".format(
            tag, len(group),
            "、".join("{}({})".format(f.get('name', ''), f.get('code', ''))
                      for f in group[:20])))
        lines.append("")
    return lines


# ════════════════════════════════════════════════════════
# 入口
# ════════════════════════════════════════════════════════
def generate_markdown(date_key=None):
    """生成完整 Markdown 字符串"""
    if date_key is None:
        date_key = snap_mod.today_key()
    snap = snap_mod.load_snapshot(date_key) or {}

    parts = []
    parts += _md_header(date_key)
    parts += _md_radar_summary(snap)
    parts += _md_sectors(snap)
    parts += _md_ladder(date_key)
    parts += _md_history(date_key)
    parts += _md_favorites_summary()
    parts.append("")
    parts.append("---")
    parts.append("")
    parts.append("_本报告基于本地已有数据生成，未发起任何外部请求。_")
    return "\n".join(parts)


def export_to_file(date_key=None, fmt='md'):
    """导出为文件，返回文件路径"""
    if date_key is None:
        date_key = snap_mod.today_key()
    md = generate_markdown(date_key)

    out_dir = DIRS['reports']
    out_dir.mkdir(parents=True, exist_ok=True)

    if fmt == 'md':
        path = out_dir / "复盘日报_{}.md".format(date_key)
        path.write_text(md, encoding='utf-8')
        return str(path)
    elif fmt == 'html':
        html = _md_to_html(md, date_key)
        path = out_dir / "复盘日报_{}.html".format(date_key)
        path.write_text(html, encoding='utf-8')
        return str(path)
    else:
        raise ValueError("fmt must be 'md' or 'html'")


def _md_to_html(md, date_key):
    """轻量 Markdown → HTML，不依赖外部库"""
    # 极简实现：表格 + 标题 + 段落 + 强调 + 代码
    lines = md.split('\n')
    html_body = []
    in_table = False
    in_table_header = False
    for ln in lines:
        s = ln.rstrip()
        if not s:
            if in_table:
                html_body.append('</table>')
                in_table = False
                in_table_header = False
            html_body.append('')
            continue
        if s.startswith('# '):
            html_body.append('<h1>{}</h1>'.format(_inline(s[2:])))
        elif s.startswith('## '):
            html_body.append('<h2>{}</h2>'.format(_inline(s[3:])))
        elif s.startswith('### '):
            html_body.append('<h3>{}</h3>'.format(_inline(s[4:])))
        elif s.startswith('|'):
            # 表格行
            cells = [c.strip() for c in s.strip('|').split('|')]
            if all(set(c) <= set('-: ') for c in cells):
                in_table_header = False  # 分隔行，标记 thead 结束
                continue
            if not in_table:
                html_body.append('<table>')
                in_table = True
                in_table_header = True
                html_body.append('<thead><tr>')
                html_body.extend('<th>{}</th>'.format(_inline(c)) for c in cells)
                html_body.append('</tr></thead><tbody>')
            else:
                html_body.append('<tr>')
                html_body.extend('<td>{}</td>'.format(_inline(c)) for c in cells)
                html_body.append('</tr>')
        elif s.startswith('---'):
            html_body.append('<hr>')
        elif s.startswith('_') and s.endswith('_'):
            html_body.append('<p><em>{}</em></p>'.format(_inline(s[1:-1])))
        else:
            html_body.append('<p>{}</p>'.format(_inline(s)))
    if in_table:
        html_body.append('</tbody></table>')

    title = "复盘日报 {}".format(date_key)
    return _HTML_SHELL.format(title=title, body='\n'.join(html_body))


def _inline(s):
    """**bold** / `code` / 简单转义"""
    # 转义 HTML
    s = s.replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')
    # **bold**
    while '**' in s:
        i = s.find('**')
        j = s.find('**', i + 2)
        if j == -1:
            break
        s = s[:i] + '<strong>' + s[i+2:j] + '</strong>' + s[j+2:]
    # `code`
    out = []
    parts = s.split('`')
    for k, part in enumerate(parts):
        if k % 2 == 0:
            out.append(part)
        else:
            out.append('<code>{}</code>'.format(part))
    return ''.join(out)


_HTML_SHELL = """<!doctype html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<title>{title}</title>
<style>
  body {{
    font-family: -apple-system, BlinkMacSystemFont, "Microsoft YaHei", sans-serif;
    max-width: 960px; margin: 32px auto; padding: 0 16px;
    color: #1f2330; background: #f5f6fa; line-height: 1.6;
  }}
  h1 {{ border-bottom: 3px solid #2680ff; padding-bottom: 8px; }}
  h2 {{ color: #2680ff; margin-top: 32px; }}
  h3 {{ color: #444; }}
  table {{ border-collapse: collapse; margin: 12px 0; width: 100%;
           font-size: 13px; background: #fff; }}
  th, td {{ border: 1px solid #d0d4dc; padding: 6px 10px; text-align: left; }}
  th {{ background: #eef0f5; }}
  code {{ background: #eef0f5; padding: 2px 5px; border-radius: 3px;
          font-family: Menlo, Consolas, monospace; font-size: 12px; }}
  em {{ color: #6b7080; }}
  hr {{ border: none; border-top: 1px dashed #d0d4dc; margin: 24px 0; }}
</style>
</head>
<body>
{body}
</body>
</html>
"""
