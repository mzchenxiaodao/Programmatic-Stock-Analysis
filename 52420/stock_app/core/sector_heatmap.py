"""
core/sector_heatmap — 热力图颜色映射和布局算法

v11.1: 多级分段颜色映射,不再全红
纯函数,无 UI 依赖。
"""


def compute_heatmap_color(change_pct, min_pct=-5, max_pct=8):
    """
    多级分段颜色映射,解决"全红"问题。

    色阶设计 (A 股行情特色):
      跌停(≤-9%)  深翠绿      #00c853
      大跌(-5%)   深绿        #1a6b3c
      中跌(-2%)   暗青绿      #0d3b3a
      小跌(-0.5%) 暗青        #0f2d3d
      平盘(0%)    深蓝灰      #0d1b2a (中性基底)
      小涨(+0.5%) 暗靛        #1a1a3e
      中涨(+2%)   暗红        #6e2020
      大涨(+5%)   中红        #b42828
      强涨(+8%)   亮红        #e63946
      涨停(+10%)  炽红        #ff2d55

    Returns: '#RRGGBB'
    """
    pct = max(min_pct, min(max_pct, change_pct or 0))

    # 多级渐变色阶: (阈值%, R, G, B)
    stops = [
        (-10.0,   0, 140,  60),   # 深翠绿 (跌停)
        (-5.0,   20, 100,  55),   # 深绿
        (-2.0,   13,  59,  58),   # 暗青绿
        (-0.5,   15,  45,  61),   # 暗青
        ( 0.0,   13,  27,  42),   # 深蓝灰 (中性基底)
        ( 0.3,   22,  22,  58),   # 暗靛 (极小涨,几乎看不出红)
        ( 0.8,   55,  18,  42),   # 暗紫红 (小涨)
        ( 1.5,   90,  25,  32),   # 暗红
        ( 2.5,  130,  30,  30),   # 中暗红
        ( 4.0,  170,  40,  35),   # 砖红
        ( 6.0,  210,  50,  45),   # 亮红
        ( 8.0,  230,  57,  70),   # 强红
        (10.0,  255,  45,  85),   # 炽红 (涨停)
    ]

    # 找到 pct 所在的区间
    if pct <= stops[0][0]:
        _, r, g, b = stops[0]
        return f"#{r:02x}{g:02x}{b:02x}"
    if pct >= stops[-1][0]:
        _, r, g, b = stops[-1]
        return f"#{r:02x}{g:02x}{b:02x}"

    for i in range(len(stops) - 1):
        t0, r0, g0, b0 = stops[i]
        t1, r1, g1, b1 = stops[i + 1]
        if t0 <= pct <= t1:
            # 线性插值 (在当前区间内的比例)
            span = t1 - t0
            if span == 0:
                frac = 0
            else:
                frac = (pct - t0) / span
            # 使用 smoothstep 让过渡更自然
            frac = frac * frac * (3 - 2 * frac)
            r = int(r0 + (r1 - r0) * frac)
            g = int(g0 + (g1 - g0) * frac)
            b = int(b0 + (b1 - b0) * frac)
            return f"#{r:02x}{g:02x}{b:02x}"

    # fallback
    return "#0d1b2a"


def compute_text_color(change_pct):
    """根据涨跌幅决定文字颜色。涨停/跌停用金色/亮绿,其他用白色。"""
    pct = change_pct or 0
    if pct >= 9.5:
        return "#ffd700"   # 金色 (涨停)
    if pct <= -9.5:
        return "#69f0ae"   # 亮绿 (跌停)
    if abs(pct) < 0.3:
        return "#7a8ba0"   # 暗淡色 (接近平盘,文字不抢眼)
    return "#e0e8f0"       # 浅蓝白 (正常)


def layout_treemap(items, x, y, width, height, gap=3):
    """
    改进的 treemap 布局 (带间距)。
    Args:
        items: list[dict], 每项需有 'amount' 或 'value' 字段
        x, y: 左上角坐标
        width, height: 可用区域宽高
        gap: 区块之间的间距 (像素)
    Returns: 同一列表,每项添加 _x, _y, _w, _h 字段
    """
    if not items:
        return items

    valid = [it for it in items if (it.get("amount") or 0) > 0]
    if not valid:
        n = len(items)
        if n == 0:
            return items
        cols = max(1, int(n ** 0.5))
        rows = (n + cols - 1) // cols
        cw = (width - gap * (cols - 1)) / cols if cols else width
        ch = (height - gap * (rows - 1)) / rows if rows else height
        for i, it in enumerate(items):
            col = i % cols
            row = i // cols
            it["_x"] = x + col * (cw + gap)
            it["_y"] = y + row * (ch + gap)
            it["_w"] = max(2, cw)
            it["_h"] = max(2, ch)
        return items

    total_value = sum(it.get("amount", 0) for it in valid)
    if total_value <= 0:
        total_value = 1

    _slice_layout(valid, x, y, width, height, total_value, gap)

    # 无效项放在末尾
    used_ids = {id(it) for it in valid}
    remaining = [it for it in items if id(it) not in used_ids]
    if remaining:
        last = valid[-1]
        nx = last["_x"] + last["_w"] + gap * 2
        ny = last["_y"]
        nw = max(2, x + width - nx)
        nh = last["_h"]
        if nw < 20:
            nx = x
            ny = last["_y"] + last["_h"] + gap * 2
            nw = width
            nh = max(2, y + height - ny)
        n = len(remaining)
        cols = max(1, int(n ** 0.5))
        rows = (n + cols - 1) // cols
        cw = (nw - gap * (cols - 1)) / cols if cols else nw
        ch = (nh - gap * (rows - 1)) / rows if rows else nh
        for i, it in enumerate(remaining):
            col = i % cols
            row = i // cols
            it["_x"] = nx + col * (cw + gap)
            it["_y"] = ny + row * (ch + gap)
            it["_w"] = max(2, cw)
            it["_h"] = max(2, ch)

    return items


def _slice_layout(items, x, y, w, h, total, gap=3):
    """带间距的矩形切片布局。"""
    if not items:
        return

    n = len(items)
    if w >= h:
        # 水平切
        cx = x
        remaining_w = w - gap * (n - 1)
        for i, it in enumerate(items):
            val = it.get("amount", 0)
            ratio = val / total if total > 0 else 1 / n
            iw = max(2, remaining_w * ratio)
            it["_x"] = cx
            it["_y"] = y
            it["_w"] = max(2, iw)
            it["_h"] = max(2, h)
            cx += iw + gap
    else:
        # 垂直切
        cy = y
        remaining_h = h - gap * (n - 1)
        for i, it in enumerate(items):
            val = it.get("amount", 0)
            ratio = val / total if total > 0 else 1 / n
            ih = max(2, remaining_h * ratio)
            it["_x"] = x
            it["_y"] = cy
            it["_w"] = max(2, w)
            it["_h"] = max(2, ih)
            cy += ih + gap
