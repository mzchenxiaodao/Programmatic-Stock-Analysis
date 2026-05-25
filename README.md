# 涨停复盘分析工具

A 股涨停板智能分析桌面工具，基于 Python + tkinter，集成多家 AI 模型和东方财富/腾讯财经/同花顺数据源。

## 功能一览

| 模块 | 功能 |
|------|------|
| 市场总览 | 指数卡片、涨跌统计、情绪温度计、板块排名、涨停时间线，30秒自动刷新 |
| 批量分析 | 多 Key 多线程 AI 分析，Excel 导入，暂停/恢复，HTML 报告导出，失败重试 |
| 单股搜索 | 股名自动补全，AI 实时分析，微信格式转换，HTML 导出 |
| 我的板块 | 自选股管理、自建板块、标签关联度分析、自选仪表盘，支持智能批量导入 |
| 复盘中心 | 复盘日报、个股档案、热点演化（180天趋势）、相似日匹配、次日追踪验证 |
| 板块分析 | 板块排名 + 强度评分 + 龙头阶梯 + 历史回溯；涨停雷达 |
| 龙虎榜 | 当日龙虎榜、席位明细（前10买卖）、机构排行（30天累计） |
| 资金流向 | 板块资金、个股排行、资金趋势图 |
| 热力图 | 仪表盘大屏：环形图/仪表盘/雷达图/柱状图/饼图/矩阵图，支持板块下钻 |
| 连板追踪 | 连板阶梯视图（金银铜高亮）+ 历史连板统计 |
| 复盘日记 | 交易日记编辑器，标签系统（追涨/打板/低吸/止盈/止损等），日期级盈亏统计 |
| 历史记录 | 日期浏览、关键词搜索、星标过滤、富文本编辑（自动保存）、批量重识别、Excel 子标签导入 |
| API 管理 | 9 家供应商 100+ 模型一键切换，模型商城，Key 池管理，测试对话 |
| 浮窗 | 实时行情浮窗、同花顺双向联动、浮动球、K 线图窗口 |

## 快速开始

### 1. 安装依赖

```bash
pip install pandas matplotlib requests
```

同花顺联动功能（仅 Windows）额外需要：
```bash
pip install pywin32 pymem psutil
```

### 2. 配置 API Key

启动程序后，打开 **API管理** Tab，粘贴你的 API Key（每行一个），选择模型，点击保存。

### 3. 启动

```bash
cd 52420
python main.pyw
```

### 4. 开始分析

- **单股分析**: **单股搜索** Tab → 输入股票名称或代码 → 搜索
- **批量分析**: 准备 Excel（含【股票名称】【股票代码】列）→ **批量分析** Tab → 选择文件 → 开始

## 项目结构

```
52420/
  main.pyw                 ← 入口
  stock_app/
    app/                   ← 启动、事件总线、全局状态
    tabs/                  ← 15 个 UI 标签页
    services/              ← 业务逻辑层
    repositories/          ← 数据访问层
    integrations/          ← 外部 API（东方财富/腾讯/千帆AI/同花顺）
    core/                  ← 基础设施（配置/缓存/数据库）
    popup/                 ← 浮窗系统
  data/                    ← 运行时数据（自动生成）
```

## 架构分层

```
tabs (UI) → services (业务) → repositories / integrations (数据)
```

详细架构说明见 [ARCHITECTURE.md](ARCHITECTURE.md)，使用说明见 [USAGE.md](USAGE.md)。

## 技术栈

- Python 3 + tkinter（桌面 UI）
- pandas（Excel 读写）
- matplotlib（图表）
- SQLite WAL 模式 + JSON 文件（数据存储）
- 东方财富 API（行情数据）
- 腾讯财经 API（实时行情）
- 百度千帆 / 火山方舟 / DeepSeek 等（AI 分析）
- 同花顺桌面端内存读写（双向联动，仅 Windows）

## 致谢

本项目使用了以下免费/开放的数据和 AI 服务，在此表示感谢：

- **[东方财富](https://www.eastmoney.com/)** — 提供板块行情、涨停板、龙虎榜、资金流向等 A 股市场数据 API
- **[腾讯财经](https://stockapp.finance.qq.com/)** — 提供实时股票行情查询接口
- **[百度千帆](https://cloud.baidu.com/product/wenxinworkshop)** — 提供文心一言大模型 API，支持联网搜索
- **[火山方舟](https://www.volcengine.com/product/ark)** — 提供豆包等大模型 API
- **[DeepSeek](https://www.deepseek.com/)** — 提供 DeepSeek 系列大模型 API
- **[智谱 AI](https://open.bigmodel.cn/)** — 提供 GLM 系列大模型 API
- **[月之暗面](https://platform.moonshot.cn/)** — 提供 Kimi 大模型 API
- **[通义千问](https://dashscope.aliyun.com/)** — 提供通义系列大模型 API
- **[MiniMax](https://www.minimaxi.com/)** — 提供 MiniMax 大模型 API
- **[小米 MiMo](https://mimodel.xiaomi.com/)** — 提供 MiMo 大模型 API
- **[SiliconFlow](https://siliconflow.cn/)** — 提供多种开源模型 API

感谢以上平台为开发者提供的免费额度和开放接口。

## License

MIT
