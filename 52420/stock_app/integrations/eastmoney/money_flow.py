"""
integrations.eastmoney.money_flow — 资金流向数据接口

  fetch_sector_money_flow  — 板块资金流向 (主力/散户)
  fetch_stock_money_flow   — 个股资金流向排行
  fetch_money_flow_history — 个股/板块资金流向历史趋势

字段参考 (东财未官方文档,以下为逆向确认):
  f62  主力净流入 (元)
  f184 主力净流入占比 (%)
  f66  超大单净流入
  f69  大单净流入
  f72  中单净流入
  f75  小单净流入
"""
import time
from ._http import em_get


def fetch_sector_money_flow(sector_type="concept", top_n=50):
    """
    板块资金流向排行。
    Args:
        sector_type: 'concept' (概念板块) 或 'industry' (行业板块)
        top_n: 返回前 N 个
    Returns: list[dict] keys:
        code, name, change_pct, main_inflow, main_pct,
        super_large, large, mid, small
    """
    try:
        fs = "m:90+t:2" if sector_type == "concept" else "m:90+t:3"
        url = "http://push2.eastmoney.com/api/qt/clist/get"
        params = {
            "pn": 1,
            "pz": top_n,
            "po": 1,
            "np": 1,
            "fltt": 2,
            "invt": 2,
            "fs": fs,
            "fields": "f2,f3,f12,f14,f62,f184,f66,f69,f72,f75,f124",
            "fid": "f62",
            "_": int(time.time() * 1000),
        }
        resp = em_get(url, params=params, timeout=15)
        data = resp.json()
        if not data or "data" not in data or not data["data"]:
            return []
        items = data["data"].get("diff", [])
        result = []
        for item in items:
            result.append({
                "code": str(item.get("f12", "")),
                "name": str(item.get("f14", "")),
                "change_pct": item.get("f3", 0),
                "main_inflow": item.get("f62", 0),
                "main_pct": item.get("f184", 0),
                "super_large": item.get("f66", 0),
                "large": item.get("f69", 0),
                "mid": item.get("f72", 0),
                "small": item.get("f75", 0),
            })
        return result
    except Exception as e:
        return []


def fetch_stock_money_flow(top_n=50, market="all"):
    """
    个股资金流向排行 (按主力净流入排序)。
    Returns: list[dict] keys:
        code, name, price, change_pct, main_inflow, main_pct,
        super_large, large, mid, small
    """
    try:
        if market == "sh":
            fs = "m:1+t:2+f:!2,m:0+t:6+f:!2,m:1+t:23+f:!2"
        elif market == "sz":
            fs = "m:0+t:6+f:!2,m:0+t:13+f:!2,m:0+t:80+f:!2"
        else:
            fs = "m:0+t:6+f:!2,m:0+t:13+f:!2,m:0+t:80+f:!2,m:1+t:2+f:!2,m:1+t:23+f:!2"

        url = "http://push2.eastmoney.com/api/qt/clist/get"
        params = {
            "pn": 1,
            "pz": top_n,
            "po": 1,
            "np": 1,
            "fltt": 2,
            "invt": 2,
            "fs": fs,
            "fields": "f2,f3,f12,f14,f62,f184,f66,f69,f72,f75,f124",
            "fid": "f62",
            "_": int(time.time() * 1000),
        }
        resp = em_get(url, params=params, timeout=15)
        data = resp.json()
        if not data or "data" not in data or not data["data"]:
            return []
        items = data["data"].get("diff", [])
        result = []
        for item in items:
            code = str(item.get("f12", "")).zfill(6)
            result.append({
                "code": code,
                "name": str(item.get("f14", "")),
                "price": item.get("f2", 0),
                "change_pct": item.get("f3", 0),
                "main_inflow": item.get("f62", 0),
                "main_pct": item.get("f184", 0),
                "super_large": item.get("f66", 0),
                "large": item.get("f69", 0),
                "mid": item.get("f72", 0),
                "small": item.get("f75", 0),
            })
        return result
    except Exception as e:
        return []


def fetch_money_flow_history(code, days=10):
    """
    个股/板块近期资金流向历史。
    Args:
        code: 个股 6 位代码或板块代码 (BKxxxx)
        days: 最近 N 天
    Returns: list[dict] keys:
        date, main_inflow, super_large, large, mid, small
    """
    try:
        # 判断是板块还是个股
        if code.startswith("BK"):
            secid = f"90.{code}"
            klt = 101  # 日线
        elif code.startswith("6"):
            secid = f"1.{code}"
            klt = 101
        else:
            secid = f"0.{code}"
            klt = 101

        url = "http://push2his.eastmoney.com/api/qt/stock/fflow/daykline/get"
        params = {
            "lmt": days,
            "klt": klt,
            "secid": secid,
            "fields1": "f1,f2,f3,f7",
            "fields2": "f51,f52,f53,f54,f55,f56,f57,f58,f59,f60,f61,f62,f63",
            "ut": "b2884a393a59ad64002292a3e90d46a5",
            "_": int(time.time() * 1000),
        }
        resp = em_get(url, params=params, timeout=15, min_interval=0.5)
        data = resp.json()
        if not data or "data" not in data or not data["data"]:
            return []
        klines = data["data"].get("klines", [])
        result = []
        for line in klines:
            parts = line.split(",")
            if len(parts) < 7:
                continue
            result.append({
                "date": parts[0],
                "main_inflow": float(parts[1]) if parts[1] else 0,
                "super_large": float(parts[5]) if parts[5] else 0,
                "large": float(parts[6]) if parts[6] else 0,
                "mid": float(parts[3]) if parts[3] else 0,
                "small": float(parts[4]) if parts[4] else 0,
            })
        return result
    except Exception as e:
        return []
