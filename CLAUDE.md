# 52420 Responsive — 涨停分析桌面应用

## 项目概述
基于 tkinter 的 A 股涨停板分析工具，支持板块热力图、批量 AI 分析、龙虎榜、资金流、历史复盘等。

## 目录结构
```
52420/stock_app/
  app/           — 启动、事件总线、全局状态
  core/          — 配置、API 客户端、历史记录、路径、调度器
  services/      — 业务逻辑层（不允许 import tkinter）
  tabs/          — UI 标签页（只负责渲染和事件绑定）
  integrations/  — 外部 API 对接（东方财富、千帆AI、同花顺、腾讯）
  popup/         — 浮窗（跟随同花顺）
  ui/            — 通用 UI 组件（主题、命令面板、toast）
  repositories/  — 数据仓库层
  schemas/       — 数据模型
  skills/        — AI 技能（标签聚类、股票分析等）
  cache/         — 内存缓存策略
  database/      — SQLite schema 和迁移
  widgets.py     — 公共 UI 小部件
  data/          — 运行时数据（历史 JSON、配置、快照）
```

## 架构分层
```
tabs (UI)  →  services (业务)  →  integrations / repositories (数据)
```
- **tabs**: 只做 UI 渲染和事件绑定，不含业务逻辑
- **services**: 纯业务逻辑，不 import tkinter，通过 callback 返回进度
- **integrations**: 外部 API 调用封装
- **repositories**: 本地数据持久化

## 技术栈
- Python 3 + tkinter（桌面 UI）
- pandas（Excel 读写）
- matplotlib（图表）
- SQLite + JSON 文件（数据存储）
- 千帆 / Volcano / DeepSeek API（AI 分析）

## 常用命令
```bash
# 启动应用
py 52420/main.py
```
