"""
FavoritesDashboardService — 自选股今日表现仪表盘

把 favorites.json + 实时行情(腾讯) 拼出"我的自选今天怎么样"：
  • 涨跌分布、平均涨幅、涨停命中
  • 按 tag 分组的统计
  • 相对大盘 alpha（用上证指数对比）

实时行情走 tencent.fetch_change_pct，免鉴权快。
"""
from collections import defaultdict

from ..core import config as cfg_mod
from ..integrations.tencent import quote as tx_quote


LIMIT_UP_THRESHOLD = 9.7


def _safe_pct(x):
    try:
        return float(x)
    except (TypeError, ValueError):
        return 0.0


def fetch_dashboard():
    """
    返回结构:
    {
      'total':       int,
      'fetched':     int,                # 成功取到行情的票数
      'up':          int,                # 上涨数 (>0)
      'flat':        int,
      'down':        int,
      'limit_up':    int,                # 涨停命中
      'avg_pct':     float,
      'max_pct':     float,
      'min_pct':     float,
      'top_winners': [stock, ...],       # 涨幅 Top 10
      'top_losers':  [stock, ...],       # 跌幅 Top 10
      'by_tag':      {tag: {stats}},     # 按 tag 分组
      'alpha':       float | None,       # 自选平均 - 上证指数
      'index_pct':   float | None,       # 上证今日涨幅
    }

    每只 stock 含 name/code/tag/pct/price
    """
    favs = cfg_mod.load_favorites() or []
    if not favs:
        return _empty(len(favs))

    codes = [str(f.get('code', '')).zfill(6) for f in favs if f.get('code')]
    # 同时拉上证指数 sh000001（腾讯接口能识别）
    all_codes = codes + ['sh000001']
    try:
        quotes = tx_quote.fetch_change_pct(all_codes)
    except Exception:
        quotes = {}

    # 上证指数
    idx_data = quotes.get('sh000001') or quotes.get('000001') or {}
    idx_pct = _safe_pct(idx_data.get('change_pct')) if idx_data else None

    rows = []
    for f in favs:
        code = str(f.get('code', '')).zfill(6)
        q = quotes.get(code) or {}
        if not q:
            continue
        rows.append({
            'name':  q.get('name') or f.get('name', ''),
            'code':  code,
            'tag':   f.get('tag') or '未分组',
            'pct':   _safe_pct(q.get('change_pct')),
            'price': _safe_pct(q.get('price')),
        })

    if not rows:
        return _empty(len(favs))

    pcts = [r['pct'] for r in rows]
    up   = sum(1 for p in pcts if p > 0)
    flat = sum(1 for p in pcts if p == 0)
    down = sum(1 for p in pcts if p < 0)
    lu   = sum(1 for p in pcts if p >= LIMIT_UP_THRESHOLD)
    avg  = sum(pcts) / len(pcts)

    rows_by_pct = sorted(rows, key=lambda r: -r['pct'])
    top_winners = rows_by_pct[:10]
    top_losers  = list(reversed(rows_by_pct[-10:]))

    # 按 tag 分组
    by_tag = defaultdict(list)
    for r in rows:
        by_tag[r['tag']].append(r)
    tag_stats = {}
    for tag, group in by_tag.items():
        gp = [r['pct'] for r in group]
        tag_stats[tag] = {
            'count':    len(group),
            'avg_pct':  sum(gp) / len(gp) if gp else 0,
            'up':       sum(1 for p in gp if p > 0),
            'down':     sum(1 for p in gp if p < 0),
            'limit_up': sum(1 for p in gp if p >= LIMIT_UP_THRESHOLD),
        }

    return {
        'total':       len(favs),
        'fetched':     len(rows),
        'up':          up,
        'flat':        flat,
        'down':        down,
        'limit_up':    lu,
        'avg_pct':     avg,
        'max_pct':     max(pcts),
        'min_pct':     min(pcts),
        'top_winners': top_winners,
        'top_losers':  top_losers,
        'by_tag':      tag_stats,
        'alpha':       (avg - idx_pct) if idx_pct is not None else None,
        'index_pct':   idx_pct,
    }


def _empty(total):
    return {
        'total': total, 'fetched': 0,
        'up': 0, 'flat': 0, 'down': 0, 'limit_up': 0,
        'avg_pct': 0, 'max_pct': 0, 'min_pct': 0,
        'top_winners': [], 'top_losers': [],
        'by_tag': {}, 'alpha': None, 'index_pct': None,
    }
