"""
integrations.eastmoney.dragon_tiger — 龙虎榜数据接口

  fetch_dragon_tiger_list      — 当日/历史龙虎榜明细
  fetch_dragon_tiger_detail    — 个股龙虎榜席位明细
  fetch_institution_ranking    — 机构活跃度排行

数据源: datacenter-web.eastmoney.com
"""
import time
from ._http import em_get

# 龙虎榜 API 使用独立 session (可能需要不同 headers)
_DT_HEADERS = {
    "Referer": "https://data.eastmoney.com/",
}


def fetch_dragon_tiger_list(date_str=None, page=1, page_size=50):
    """
    获取龙虎榜每日明细。
    Args:
        date_str: 'YYYY-MM-DD' 格式, None 为今日
        page: 页码 (1-indexed)
        page_size: 每页条数
    Returns: list[dict] keys:
        code, name, close_price, change_pct, reason,
        buy_total, sell_total, net_amount, turnover
    """
    try:
        url = "https://datacenter-web.eastmoney.com/api/data/v1/get"
        params = {
            "reportName": "RPT_DAILYBILLBOARD_DETAILSNEW",
            "columns": "ALL",
            "source": "WEB",
            "client": "WEB",
            "sortColumns": "TRADE_DATE,SECURITY_CODE",
            "sortTypes": "-1,-1",
            "pageNumber": page,
            "pageSize": page_size,
            "_": int(time.time() * 1000),
        }
        if date_str:
            params["filter"] = f"(TRADE_DATE='{date_str}')"
        else:
            params["filter"] = ""

        sess = _get_dt_session()
        resp = sess.get(url, params=params, timeout=15)
        data = resp.json()
        if not data or not data.get("result") or not data["result"].get("data"):
            return []
        items = data["result"]["data"]
        result = []
        for item in items:
            result.append({
                "code": str(item.get("SECURITY_CODE", "")).zfill(6),
                "name": str(item.get("SECURITY_NAME_ABBR", "")),
                "close_price": item.get("CLOSE_PRICE", 0),
                "change_pct": item.get("CHANGE_RATE", 0),
                "reason": str(item.get("EXPLAIN", "")),
                "buy_total": item.get("BUY_TOTAL", 0),
                "sell_total": item.get("SELL_TOTAL", 0),
                "net_amount": item.get("NET_BUY_AMT", 0) if item.get("NET_BUY_AMT") else 0,
                "turnover": item.get("TURNOVERRATE", 0),
                "trade_date": str(item.get("TRADE_DATE", ""))[:10],
            })
        return result
    except Exception as e:
        return []


def fetch_dragon_tiger_detail(code, date_str=None):
    """
    获取个股龙虎榜席位买卖明细。
    Returns: dict with buy_institutions, sell_institutions, or empty dict
    """
    try:
        url = "https://datacenter-web.eastmoney.com/api/data/v1/get"
        params = {
            "reportName": "RPT_BILLBOARD_DAILYDETAILSBUY",
            "columns": "ALL",
            "source": "WEB",
            "client": "WEB",
            "sortColumns": "BUY_AMOUNT",
            "sortTypes": "-1",
            "pageNumber": 1,
            "pageSize": 20,
            "_": int(time.time() * 1000),
        }
        filters = [f"(SECURITY_CODE='{code}')"]
        if date_str:
            filters.append(f"(TRADE_DATE='{date_str}')")
        params["filter"] = " AND ".join(filters)

        sess = _get_dt_session()
        resp = sess.get(url, params=params, timeout=15)
        data = resp.json()
        buy_list = []
        if data and data.get("result") and data["result"].get("data"):
            for item in data["result"]["data"]:
                buy_list.append({
                    "name": str(item.get("BUYER_NAME", "")),
                    "buy_amount": item.get("BUY_AMOUNT", 0),
                    "sell_amount": item.get("SELL_AMOUNT", 0),
                    "net_amount": item.get("NET_BUY_AMT", 0) if item.get("NET_BUY_AMT") else 0,
                })

        # 卖出席位
        params["reportName"] = "RPT_BILLBOARD_DAILYDETAILSSELL"
        params["sortColumns"] = "SELL_AMOUNT"
        resp = sess.get(url, params=params, timeout=15)
        data = resp.json()
        sell_list = []
        if data and data.get("result") and data["result"].get("data"):
            for item in data["result"]["data"]:
                sell_list.append({
                    "name": str(item.get("SELLER_NAME", "")),
                    "buy_amount": item.get("BUY_AMOUNT", 0),
                    "sell_amount": item.get("SELL_AMOUNT", 0),
                    "net_amount": item.get("NET_BUY_AMT", 0) if item.get("NET_BUY_AMT") else 0,
                })

        return {
            "buy_institutions": buy_list,
            "sell_institutions": sell_list,
        }
    except Exception as e:
        return {}


def fetch_institution_ranking(days=30):
    """
    获取机构近期活跃度排行。
    Returns: list[dict] keys: institution_name, total_buy, total_sell, net, stock_count
    """
    try:
        url = "https://datacenter-web.eastmoney.com/api/data/v1/get"
        end_date = time.strftime("%Y-%m-%d")
        start_ts = time.time() - days * 86400
        start_date = time.strftime("%Y-%m-%d", time.localtime(start_ts))

        params = {
            "reportName": "RPT_BILLBOARD_DAILYDETAILSBUY",
            "columns": "ALL",
            "source": "WEB",
            "client": "WEB",
            "sortColumns": "BUY_AMOUNT",
            "sortTypes": "-1",
            "pageNumber": 1,
            "pageSize": 200,
            "filter": f"(TRADE_DATE>='{start_date}')(TRADE_DATE<='{end_date}')",
            "_": int(time.time() * 1000),
        }
        sess = _get_dt_session()
        resp = sess.get(url, params=params, timeout=15)
        data = resp.json()
        if not data or not data.get("result") or not data["result"].get("data"):
            return []

        # 聚合机构数据
        inst_map = {}
        for item in data["result"]["data"]:
            name = str(item.get("BUYER_NAME", ""))
            if not name:
                continue
            if name not in inst_map:
                inst_map[name] = {
                    "institution_name": name,
                    "total_buy": 0,
                    "total_sell": 0,
                    "net": 0,
                    "stocks": set(),
                }
            inst_map[name]["total_buy"] += item.get("BUY_AMOUNT", 0) or 0
            inst_map[name]["total_sell"] += item.get("SELL_AMOUNT", 0) or 0
            code = item.get("SECURITY_CODE", "")
            if code:
                inst_map[name]["stocks"].add(str(code).zfill(6))

        result = []
        for name, info in inst_map.items():
            info["net"] = info["total_buy"] - info["total_sell"]
            info["stock_count"] = len(info["stocks"])
            info["stocks"] = sorted(info["stocks"])
            result.append(info)
        result.sort(key=lambda x: abs(x["net"]), reverse=True)
        return result[:100]
    except Exception as e:
        return []


# ── 龙虎榜专用 Session ──
_DT_SESSION = None

def _get_dt_session():
    global _DT_SESSION
    if _DT_SESSION is None:
        import requests
        from requests.adapters import HTTPAdapter
        try:
            from urllib3.util.retry import Retry
        except ImportError:
            from urllib3.util import Retry
        s = requests.Session()
        retry = Retry(total=2, backoff_factor=1, status_forcelist=[429, 500, 502, 503])
        adapter = HTTPAdapter(max_retries=retry, pool_connections=2, pool_maxsize=2)
        s.mount("https://", adapter)
        s.headers.update(_DT_HEADERS)
        _DT_SESSION = s
    return _DT_SESSION
