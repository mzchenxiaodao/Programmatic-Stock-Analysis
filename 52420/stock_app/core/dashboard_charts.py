"""
dashboard_charts — Canvas 图表绘制引擎

所有图表用纯 Tkinter Canvas 绘制,无第三方依赖。
深色科技风格: 深蓝黑底 + 青蓝/紫/绿/橙高亮。

图表类型:
  draw_donut      圆环图 (带中心数字)
  draw_pie        饼图
  draw_radar      雷达图 (五边形网格)
  draw_hbar       水平柱状图 (Top N 排行)
  draw_gauge      仪表盘 (半圆弧)
  draw_spark      迷你趋势线
  draw_matrix     强弱矩阵 (小方块网格)
"""


# ── 科技蓝配色 ──
C_BG        = "#060b18"
C_CARD      = "#0d1628"
C_BORDER    = "#1a2a55"
C_BLUE      = "#00d4ff"
C_CYAN      = "#00e5cc"
C_PURPLE    = "#a78bfa"
C_ORANGE    = "#ff9a3c"
C_YELLOW    = "#ffb627"
C_GREEN     = "#51cf66"
C_RED_SOFT  = "#ff6b6b"
C_RED       = "#e63946"
C_DIM       = "#4a5a7a"
C_TEXT      = "#d0dce8"
C_WHITE     = "#ffffff"
C_GLOW      = "#1a4a80"

# 图表配色列表 (循环使用)
CHART_COLORS = [
    "#00d4ff", "#a78bfa", "#ff9a3c", "#51cf66",
    "#ff6b6b", "#00e5cc", "#ffd700", "#339af0",
    "#e599f7", "#69db7c", "#ffa94d", "#748ffc",
]


def _hex_to_rgb(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i+2], 16) for i in (0, 2, 4))


def _rgb_to_hex(r, g, b):
    return f"#{max(0,min(255,r)):02x}{max(0,min(255,g)):02x}{max(0,min(255,b)):02x}"


def _lighten(hex_color, factor=0.3):
    r, g, b = _hex_to_rgb(hex_color)
    r = int(r + (255 - r) * factor)
    g = int(g + (255 - g) * factor)
    b = int(b + (255 - b) * factor)
    return _rgb_to_hex(r, g, b)


# ═══════════════════════════════════════════
# 圆环图 (Donut)
# ═══════════════════════════════════════════
def draw_donut(cv, cx, cy, radius, data, title=""):
    """
    绘制圆环图。
    data: list[(label, value, color)]
    title: 中心文字
    """
    total = sum(v for _, v, _ in data)
    if total == 0:
        return

    # 绘制圆弧
    start = 0
    for label, value, color in data:
        extent = 360 * value / total
        if extent < 0.5:
            start += extent
            continue
        # 外圆弧
        r_outer = radius
        r_inner = int(radius * 0.62)
        # 用 create_arc 绘制
        cv.create_arc(
            cx - r_outer, cy - r_outer, cx + r_outer, cy + r_outer,
            start=start, extent=extent - 0.8,  # 留小缝隙
            fill=color, outline="", width=0,
            style='pieslice',
        )
        # 内圆遮挡 (挖空效果)
        cv.create_oval(
            cx - r_inner, cy - r_inner, cx + r_inner, cy + r_inner,
            fill=C_CARD, outline="",
        )
        start += extent

    # 中心文字
    if title:
        cv.create_text(cx, cy - 6, text=title, font=('微软雅黑', 11, 'bold'),
                        fill=C_WHITE, anchor='center')
    # 中心数字
    cv.create_text(cx, cy + 12, text=str(int(total)), font=('微软雅黑', 9),
                    fill=C_DIM, anchor='center')


def draw_donut_legend(cv, x, y, data, max_cols=2):
    """在圆环图旁边绘制图例。"""
    col_w = 100
    for i, (label, value, color) in enumerate(data):
        col = i % max_cols
        row = i // max_cols
        lx = x + col * col_w
        ly = y + row * 18
        cv.create_rectangle(lx, ly + 3, lx + 8, ly + 11, fill=color, outline="")
        pct = f"{value/sum(v for _,v,_ in data)*100:.0f}%" if sum(v for _,v,_ in data) else "0%"
        cv.create_text(lx + 12, ly + 7, text=f"{label} {pct}",
                        font=('微软雅黑', 7), fill=C_TEXT, anchor='w')


# ═══════════════════════════════════════════
# 饼图 (Pie)
# ═══════════════════════════════════════════
def draw_pie(cv, cx, cy, radius, data):
    """
    绘制饼图 (实心)。
    data: list[(label, value, color)]
    """
    total = sum(v for _, v, _ in data)
    if total == 0:
        return

    start = 0
    for label, value, color in data:
        extent = 360 * value / total
        if extent < 0.5:
            start += extent
            continue
        cv.create_arc(
            cx - radius, cy - radius, cx + radius, cy + radius,
            start=start, extent=extent - 0.5,
            fill=color, outline=C_CARD, width=1,
            style='pieslice',
        )
        # 标签 (只在大扇区上显示)
        if extent > 25:
            import math
            mid_angle = math.radians(start + extent / 2)
            lx = cx + radius * 0.55 * math.cos(mid_angle)
            ly = cy - radius * 0.55 * math.sin(mid_angle)
            cv.create_text(lx, ly, text=label, font=('微软雅黑', 7),
                            fill=C_WHITE, anchor='center')
        start += extent


# ═══════════════════════════════════════════
# 雷达图 (Radar)
# ═══════════════════════════════════════════
def draw_radar(cv, cx, cy, radius, labels, values, color=C_BLUE, fill_alpha=0.25):
    """
    绘制雷达图 (五边形网格 + 数据多边形)。
    labels: list[str] 维度名
    values: list[float] 0-100
    """
    import math
    n = len(labels)
    if n < 3:
        return
    angle_step = 2 * math.pi / n

    # 绘制网格 (3 层)
    for level in [0.33, 0.66, 1.0]:
        r = radius * level
        points = []
        for i in range(n):
            angle = -math.pi / 2 + i * angle_step
            x = cx + r * math.cos(angle)
            y = cy + r * math.sin(angle)
            points.extend([x, y])
        cv.create_polygon(points, outline=C_BORDER, fill="", width=1, dash=(2, 2))

    # 绘制轴线
    for i in range(n):
        angle = -math.pi / 2 + i * angle_step
        x = cx + radius * math.cos(angle)
        y = cy + radius * math.sin(angle)
        cv.create_line(cx, cy, x, y, fill=C_BORDER, width=1)

    # 绘制标签
    for i in range(n):
        angle = -math.pi / 2 + i * angle_step
        lx = cx + (radius + 14) * math.cos(angle)
        ly = cy + (radius + 14) * math.sin(angle)
        cv.create_text(lx, ly, text=labels[i], font=('微软雅黑', 7),
                        fill=C_DIM, anchor='center')

    # 绘制数据多边形
    data_points = []
    for i in range(n):
        angle = -math.pi / 2 + i * angle_step
        val = min(100, max(0, values[i])) / 100
        r = radius * val
        x = cx + r * math.cos(angle)
        y = cy + r * math.sin(angle)
        data_points.extend([x, y])

    # 填充 (半透明效果用浅色模拟)
    fill_color = _lighten(color, 0.7)
    cv.create_polygon(data_points, outline=color, fill=fill_color, width=2)

    # 数据点
    for i in range(n):
        angle = -math.pi / 2 + i * angle_step
        val = min(100, max(0, values[i])) / 100
        r = radius * val
        x = cx + r * math.cos(angle)
        y = cy + r * math.sin(angle)
        cv.create_oval(x - 3, y - 3, x + 3, y + 3, fill=color, outline=C_WHITE, width=1)


# ═══════════════════════════════════════════
# 水平柱状图 (Top N 排行)
# ═══════════════════════════════════════════
def draw_hbar(cv, x, y, width, height, data, bar_color=C_BLUE):
    """
    绘制水平柱状图 (Top N 排行)。
    data: list[(label, value)] 按 value 降序
    bar_color: 基础颜色
    """
    if not data:
        return
    n = len(data)
    max_val = max(abs(v) for _, v in data) or 1
    bar_h = max(8, min(22, (height - 10) // n - 2))
    gap = max(2, (height - bar_h * n) // (n + 1))

    for i, (label, value) in enumerate(data):
        by = y + gap + i * (bar_h + gap)
        # 标签
        cv.create_text(x, by + bar_h // 2, text=label,
                        font=('微软雅黑', 8), fill=C_TEXT, anchor='w')
        # 柱子起点
        bar_x = x + 90
        bar_max_w = width - 160
        bar_w = max(2, abs(value) / max_val * bar_max_w)

        # 颜色渐变 (根据排名)
        if n > 1:
            t = i / (n - 1)
        else:
            t = 0
        r, g, b = _hex_to_rgb(bar_color)
        # 从亮到暗
        fr = int(r * (1 - t * 0.5))
        fg = int(g * (1 - t * 0.3))
        fb = int(b * (1 - t * 0.3))
        color = _rgb_to_hex(fr, fg, fb)

        # 柱子
        cv.create_rectangle(bar_x, by + 2, bar_x + bar_w, by + bar_h - 2,
                             fill=color, outline="", width=0)
        # 数值
        cv.create_text(bar_x + bar_w + 6, by + bar_h // 2,
                        text=f"{value:+.2f}%", font=('微软雅黑', 8, 'bold'),
                        fill=C_WHITE, anchor='w')


# ═══════════════════════════════════════════
# 仪表盘 (半圆弧)
# ═══════════════════════════════════════════
def draw_gauge(cv, cx, cy, radius, value, max_val=100, title="", color=C_CYAN):
    """
    绘制半圆仪表盘。
    value: 当前值
    max_val: 最大值
    """
    import math
    # 背景弧
    cv.create_arc(
        cx - radius, cy - radius, cx + radius, cy + radius,
        start=0, extent=180,
        outline=C_BORDER, style='arc', width=8,
    )
    # 数值弧
    ratio = min(1, max(0, value / max_val))
    extent = 180 * ratio
    cv.create_arc(
        cx - radius, cy - radius, cx + radius, cy + radius,
        start=0, extent=extent,
        outline=color, style='arc', width=8,
    )
    # 刻度线
    for i in range(11):
        angle = math.radians(180 - i * 18)
        x1 = cx + (radius - 5) * math.cos(angle)
        y1 = cy - (radius - 5) * math.sin(angle)
        x2 = cx + (radius + 5) * math.cos(angle)
        y2 = cy - (radius + 5) * math.sin(angle)
        cv.create_line(x1, y1, x2, y2, fill=C_DIM, width=1)
    # 指针
    needle_angle = math.radians(180 - extent)
    nx = cx + (radius * 0.7) * math.cos(needle_angle)
    ny = cy - (radius * 0.7) * math.sin(needle_angle)
    cv.create_line(cx, cy, nx, ny, fill=color, width=2, capstyle='round')
    cv.create_oval(cx - 4, cy - 4, cx + 4, cy + 4, fill=color, outline="")
    # 中心数字
    cv.create_text(cx, cy + 14, text=f"{value:.0f}", font=('微软雅黑', 14, 'bold'),
                    fill=C_WHITE, anchor='center')
    if title:
        cv.create_text(cx, cy + 32, text=title, font=('微软雅黑', 8),
                        fill=C_DIM, anchor='center')


# ═══════════════════════════════════════════
# 强弱矩阵 (小方块网格)
# ═══════════════════════════════════════════
def draw_matrix(cv, x, y, width, height, data, cols=8):
    """
    绘制板块强弱矩阵 (小方块)。
    data: list[(label, value, color)]
    """
    n = len(data)
    if n == 0:
        return
    rows = (n + cols - 1) // cols
    cell_w = max(20, (width - 10) // cols - 2)
    cell_h = max(16, (height - 10) // rows - 2)

    for i, (label, value, color) in enumerate(data):
        col = i % cols
        row = i // cols
        cx = x + 5 + col * (cell_w + 2)
        cy = y + 5 + row * (cell_h + 2)
        if cx + cell_w > x + width or cy + cell_h > y + height:
            continue
        cv.create_rectangle(cx, cy, cx + cell_w, cy + cell_h,
                             fill=color, outline=C_CARD, width=1)
        # 文字
        short = label[:4] if len(label) > 4 else label
        text_color = C_WHITE if value > 1 else C_DIM
        cv.create_text(cx + cell_w // 2, cy + cell_h // 2 - 4,
                        text=short, font=('微软雅黑', 6), fill=text_color)
        cv.create_text(cx + cell_w // 2, cy + cell_h // 2 + 5,
                        text=f"{value:+.1f}", font=('微软雅黑', 6, 'bold'), fill=text_color)
