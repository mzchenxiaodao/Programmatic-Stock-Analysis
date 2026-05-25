# 涨停盯盘复盘分析工具

<img width="2560" height="1377" alt="image" src="https://github.com/user-attachments/assets/9f82cbae-ba29-4078-8f13-e5046f81d417" />

<img width="2560" height="1377" alt="image" src="https://github.com/user-attachments/assets/e4b78812-b49f-4d7a-9d53-15a986970fc9" />


<img width="2560" height="1377" alt="image" src="https://github.com/user-attachments/assets/d2a403b8-c32a-4864-b4a1-b9168d7b71cd" />


<img width="2560" height="1377" alt="image" src="https://github.com/user-attachments/assets/c7df3da4-e913-4e48-9e36-90fa1df0e399" />


可以看到他的涨停原因 点击一下立即ai分析就可以了
<img width="2560" height="1291" alt="image" src="https://github.com/user-attachments/assets/cb003e9a-cc62-41ef-abaa-f42027c97c17" />

可以随时点击关联个股跳转
<img width="2560" height="1291" alt="image" src="https://github.com/user-attachments/assets/1848c220-9930-45ed-b5b9-f1bfc7578768" />


随时随地整理的词语
<img width="2560" height="1377" alt="image" src="https://github.com/user-attachments/assets/bdf78083-4186-4173-b3a7-1eb74f6aec5c" />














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

感谢以上平台为开发者提供的免费额度和开放接口，让个人开发者也能用上高质量的行情数据和 AI 能力。

特别感谢东方财富和腾讯财经提供的免费实时行情接口，是本项目数据能力的基石；感谢百度千帆、DeepSeek、火山方舟等 AI 平台的免费额度，让更多用户可以零成本体验 AI 股票分析。

如果本项目对你有帮助，欢迎 Star 支持！

## 联系方式

- 邮箱：2162973368@qq.com
- GitHub：[@mzchenxiaodao](https://github.com/mzchenxiaodao)

## License

MIT
# 涨停复盘分析工具 — 架构总说明

> 版本: v12.0 | 代码量: ~28,600 行 Python | 框架: tkinter | 平台: Windows

---

## 目录

- [Part 1: 功能总览](#part-1-功能总览)
  - [1.1 核心功能清单](#11-核心功能清单)
  - [1.2 外部集成能力](#12-外部集成能力)
- [Part 2: 技术架构](#part-2-技术架构)
  - [2.1 项目概述](#21-项目概述)
  - [2.2 启动与关闭流程](#22-启动与关闭流程)
  - [2.3 架构分层](#23-架构分层)
  - [2.4 Tab 注册与 Mixin 机制](#24-tab-注册与-mixin-机制)
  - [2.5 事件总线系统](#25-事件总线系统)
  - [2.6 全局状态与线程模型](#26-全局状态与线程模型)
  - [2.7 数据缓存架构](#27-数据缓存架构)
  - [2.8 数据库 Schema](#28-数据库-schema)
  - [2.9 服务层规范](#29-服务层规范)
  - [2.10 仓库层规范](#210-仓库层规范)
  - [2.11 快捷键系统](#211-快捷键系统)
  - [2.12 浮窗系统架构](#212-浮窗系统架构)
  - [2.13 数据目录结构](#213-数据目录结构)

---

# Part 1: 功能总览

## 1.1 核心功能清单

### 市场总览 (`MarketOverviewTab`)

市场全景仪表盘，包含五大面板：

| 面板 | 内容 |
|------|------|
| 指数卡片 | 上证/深证/创业板 指数价格、涨跌幅、涨跌额 |
| 涨跌统计 | 上涨/下跌/平盘/涨停/跌停 股票数量 |
| 情绪温度计 | 0-100 可视化温度条，从"恐慌"到"亢奋"渐变色 |
| 板块排名 | 涨幅前5和跌幅前5板块，含涨跌幅、主力资金流入、领涨股 |
| 涨停时间线 | 当日所有涨停股列表：时间、代码、名称、涨幅、成交量、连板数、所属板块/原因 |

支持手动刷新和 30 秒自动刷新，首次加载优先读取本地缓存。

---

### 批量分析 (`BatchTab`)

核心 AI 分析引擎，对批量股票进行智能分析。

- **输入**: Excel 文件（含股票名称、股票代码，可选涨停类别列）
- **多 Key 多线程**: 支持多个 API Key 并行工作，每个 Key 一个线程
- **实时监控**: Key 状态卡（运行中/成功/失败），进度条，成功/失败计数
- **控制**: 暂停/恢复/停止，已完成结果不丢失
- **输出**: Excel + CSV 双格式实时写盘，每 10 只或结尾自动保存
- **完成弹窗**: 导出 HTML 报告 / 重试失败股票 / 打开输出目录
- **跨 Tab 触发**: 自选股、龙虎榜、连板追踪、历史记录等 Tab 均可发起批量分析请求

---

### 单股搜索 (`SingleTab`)

单只股票的 AI 深度分析。

- **搜索**: 输入股票名称（带自动补全建议）或 6 位代码
- **上下文增强**: 可指定涨停类别作为 AI prompt 上下文
- **结果展示**: 数据源列表、完整分析文本、耗时统计
- **输出工具**: 字号调整、复制到剪贴板、微信格式转换、导出 HTML
- **代码联动**: 输出中的 6 位股票代码渲染为蓝色下划线，点击推送同花顺

---

### 我的板块 (`MySectorsTab`)

自选股和板块管理中枢，左侧导航 + 右侧四视图切换：

| 视图 | 功能 |
|------|------|
| 自选股 (`FavoritesMixin`) | 自选股列表（名称/代码/标签/最近分析/次日表现），添加/删除/编辑标签，批量分析 |
| 自建板块 (`UserSectorMixin`) | 用户自建板块的 CRUD，板块内股票管理，行情刷新，批量分析 |
| 标签关联度 (`TagRelationMixin`) | 标签共现分析、AI 标签推理、关联度图表（matplotlib）、标签 CRUD |
| 自选仪表盘 (`FavDashboardMixin`) | 自选股当日表现仪表盘 |

**快速导入栏**: 粘贴 "半导体：寒武纪 海光信息 600519" 自动建板块 + 加股票。

---

### 复盘中心 (`ReplayTab`)

五大子功能的复盘分析枢纽：

| 子功能 | 描述 |
|--------|------|
| 复盘日报 | 从本地历史生成日期市场摘要：分析总量、成功/失败统计、高频概念、热门联动股、星标股票、次日胜率。支持导出 Markdown / HTML |
| 个股档案 | 输入代码查看完整历史档案：实时行情、所有历史分析记录（含星标和次日表现）、次日胜率、高频逻辑/概念、常联动股票 |
| 热点演化 | 输入概念关键词（如"AI算力"），生成 180 天趋势时间线：每日提及次数、柱状图、阶段标签（爆发/延续/衰退） |
| 相似日匹配 | 选择历史日期，系统匹配最相似的 10 个交易日，显示相似度、规模、主要主题 |
| 次日追踪 | 批量获取某日所有分析股票的次日行情，写回历史记录，用于验证 AI 分析准确率 |

---

### 板块分析 (`SectorTab`)

两个子 Tab：

**板块分析**:
- 日期选择（今日实时 / 历史快照）
- 概念板块 / 行业板块 切换
- 左侧：板块排名表（涨跌幅、主力资金流入、领涨股）
- 右侧（点击板块后展开）：
  - 强度评分 (0-100) + 四维度拆解（涨停数/板块涨幅/上涨比例/主力资金）
  - 龙头阶梯：将成分股分为龙头/跟风/炸板/回落 四档
  - 历史回溯：该板块在本地历史中出现过的所有日期
- "分析当前龙头" 按钮：一键跳转单股搜索

**涨停雷达**:
- 涨幅排名（可设最低涨幅和页数）
- 热门股面板：雷达列表与历史数据的交集，按历史分析次数排序
- 右键菜单：查看详情、AI 分析、推送同花顺、加入自选、复制

---

### 龙虎榜 (`DragonTigerTab`)

三个子 Tab：

| 子 Tab | 功能 |
|--------|------|
| 当日龙虎榜 | 按日期查询上榜股票：代码/名称/涨幅/上榜原因/买入额/卖出额/净额。双击打开浮窗，右键分析/推送/查看席位 |
| 席位明细 | 输入股票代码，查看前 10 买入机构和前 10 卖出机构的买卖额和净额 |
| 机构排行 | 可配天数（默认 30 天），按累计买卖净额排名机构。前 3 名高亮 |

---

### 资金流向 (`MoneyFlowTab`)

三个子 Tab：

| 子 Tab | 功能 |
|--------|------|
| 板块资金 | 概念/行业切换，按主力资金净流入排名板块。统计卡（净流/总流入/总流出），列表含涨跌幅/主力净流入/主力占比/超大单/大单 |
| 个股排行 | 全市场/沪市/深市切换，按主力资金净流入排名个股。双击打开浮窗 |
| 趋势图 | 输入股票或板块代码 + 天数，Canvas 绘制每日资金流入/流出柱状图（红入绿出） |

---

### 板块热力图 (`HeatmapTab`)

金融数据大屏仪表盘，六个可视化图表：

| 图表 | 类型 | 展示内容 |
|------|------|----------|
| 涨跌分布 | 环形图 | 大跌/小跌/平盘/小涨/中涨/大涨 板块数量 |
| 市场强度 | 仪表盘 | 综合强度 0-100 分，含上涨/下跌/平盘计数 |
| 板块强度雷达 | 雷达图 | 五维度：上涨占比/平均涨幅/强势数量/热点集中/成交活跃 |
| 涨幅 Top 10 | 水平柱状图 | 涨幅最大的 10 个板块 |
| 热门板块占比 | 饼图 | Top 7 板块成交额占比 |
| 板块强弱矩阵 | 热力矩阵 | 40 个板块的颜色编码涨跌矩阵，点击可下钻 |

**板块下钻**: 点击矩阵/排行中的板块，底部展开成分股列表（代码/名称/涨幅/成交额/状态）。

支持概念/行业切换、手动刷新、API 连通性测试。

---

### 连板追踪 (`ConsecutiveTab`)

两个视图：

**连板阶梯**:
- 按连板天数分组（2 板、3 板、4+ 板），从高到低排列
- 3 板以上金银铜色高亮
- 头部汇总："3板x3, 2板x5"
- 右键：AI 分析 / 推送同花顺
- 代码蓝色下划线可点击

**历史连板统计**:
- 最近 20 个交易日的连板统计表：日期/总涨停数/2板数/3板数/4+板数
- 有 3+ 板股的日期高亮

---

### 复盘日记 (`JournalTab`)

交易日记系统，分栏布局：

**左侧 — 条目列表**:
- 日期输入 + 加载按钮 + 搜索
- Treeview 展示：时间/标题/交易类型/盈亏/标签
- 盈利红色、亏损绿色

**右侧 — 编辑器**:
- 标题、交易类型（观察/买入/卖出/持有）
- 盈亏金额和百分比
- 交易标签复选框（追涨/打板/低吸/半路/止盈/止损/做T/格局）
- 自由文本内容区
- 保存 / 新建 按钮

**底部统计栏**: 当日总盈亏、交易笔数、盈利笔数、亏损笔数、胜率。

---

### 历史记录 (`HistoryTab`)

功能最丰富的 Tab，核心特性：

**浏览与搜索**:
- 日期下拉选择 + 关键词搜索 + 仅星标过滤

**左侧列表**:
- 星标/时间/名称/代码/成功失败/备注
- 双击编辑备注，多选标签编辑，删除，清空当日，加入自选
- 右键菜单：查看浮窗、复制、AI 重分析、删除

**右侧详情**:
- 可编辑的富文本区域，自动保存（1.5 秒防抖）
- 颜色标签：政策（黄色）/ 概念（绿色）/ 资金（红色）/ 百分比（蓝色）/ 分类标签（紫色背景）
- 次日表现展示（涨绿跌红 + 箭头）
- 按钮：保存、字号±、自动高亮、重识别行情

**自动模式**: 定时（默认 5 分钟）批量重识别当日所有记录的联动行情。

**批量操作**: 一键重识别当日全部 / 从 Excel 导入细分标签（带备份和冲突处理）

**导出**: 星标导出 Excel / HTML / 当日行情 Excel / 微信格式

**右键菜单**: 详情区支持 6 色手动高亮、自动关键词高亮、清除高亮、微信转换、HTML 导出、撤销/重做

---

### API 管理 (`ApiTab`)

全局 AI 模型配置管理：

| 功能 | 描述 |
|------|------|
| 模型切换 | 下拉选择模型，自动切换 API URL 和 Key 池。快捷按钮：百度千帆 / DeepSeek / 小米 MiMo |
| 模型商城 | 弹窗展示 9 家供应商（火山方舟/百度千帆/DeepSeek/智谱GLM/月之暗面/通义千问/MiniMax/小米MiMo/SiliconFlow），每个模型显示标签（推理/视觉/代码/免费/快速/长上下文），点击即切换。支持自定义模型面板 |
| Key 管理 | 三个独立 Key 池（千帆/火山/其他），切换模型时自动切换 Key 池 |
| 测试对话 | 弹出聊天窗口，使用当前模型和 Key 进行实时对话测试 |

---

### 提示词 (`PromptTab`)

双模式提示词模板编辑器：

- **股票分析模板**: 变量 `{stock_name}`, `{stock_code}`
- **标签聚类模板**: 变量 `{tag_list}`, `{cooccur_list}`

每个模式独立存储，支持编辑、字符计数、保存、重置为默认。

---

### 设置 (`SettingsTab`)

全局应用设置：

| 分类 | 配置项 |
|------|--------|
| 界面主题 | 暗色/亮色（需重启生效） |
| 关键词高亮 | 启用/禁用（政策/概念/资金/百分比） |
| 定时任务 | 每天定时自动拉取涨停板并保存 JSON |
| 同花顺联动 | 启用开关、内存偏移量、进程名、编码、轮询间隔、诊断、测试推送、重启浮窗 |
| 快捷键 | 17 个快捷键全部可自定义（tkinter bind 格式），支持冲突检测、重置默认、立即生效 |
| 数据统计 | 自选股数量、股票字典条数、历史记录条数、数据目录路径 |

---

### 浮窗系统 (`Popup`)

持久化、置顶的实时股票伴随窗口：

**信息展示**:
- 股票名称（大号加粗）、代码（蓝色下划线，单击推送同花顺，三击浏览器搜索）
- 实时价格（大号加粗）、涨跌额、涨跌幅、行情时间戳
- 历史分析内容（富文本，带颜色标签）
- 联动股票网格（2x3，点击推送同花顺）
- 日期导航（下拉切换不同分析日期）

**同花顺双向联动**:
- 浮窗监听同花顺进程的内存，检测用户切股时自动跟随刷新
- 点击浮窗内蓝色代码可推送同花顺切股
- PushSilencer 防回声机制：推送后 10 秒内抑制同花顺读回声
- 顶栏 Follow 开关控制是否跟随

**浮动球**:
- 最小化为 40px 红色圆球，可拖拽
- 单击恢复浮窗，右键菜单（推送同花顺/关闭）
- 同花顺切股时闪烁提示
- 位置跨会话持久化

**K 线图窗口**:
- 独立 Toplevel 窗口，显示东方财富图表（分时/5日/日K/周K/月K）
- 单例模式，同一时间只能打开一个

**标题栏控件**: 最小化、置顶切换、跟随切换、关闭、AI 分析按钮。状态栏显示同花顺同步状态和切股计数。

---

## 1.2 外部集成能力

### 东方财富 (Eastmoney)

| 模块 | 功能 | API 端点 |
|------|------|----------|
| `sectors.py` | 板块排名、板块成分股 | `push2.eastmoney.com/api/qt/clist/get` |
| `limit_up.py` | 涨停板股票 | `push2.eastmoney.com/api/qt/clist/get` |
| `market.py` | 全市场快照（分页，最大 6000 股） | `push2.eastmoney.com/api/qt/clist/get` |
| `market_overview.py` | 指数数据、涨跌统计、涨停时间线 | `push2.eastmoney.com` |
| `money_flow.py` | 板块/个股资金流向、流向历史 | `push2.eastmoney.com` |
| `dragon_tiger.py` | 龙虎榜机构买卖、机构排名 | `datacenter-web.eastmoney.com` |
| `cached_api.py` | 缓存层包装器 | — |

### 腾讯财经 (Tencent Finance)

| 模块 | 功能 |
|------|------|
| `quote.py` | 批量实时行情查询 (`qt.gtimg.cn`)，GBK 解码 |
| `names.py` | 股票代码↔名称反查，磁盘优先缓存 (`code_name_cache.json`) |

### AI 模型 (千帆 / 火山方舟 / DeepSeek 等)

- 支持百度千帆 (`qianfan.baidubce.com`)、火山方舟 (`volces.com`) 及所有 OpenAI 兼容端点
- 自动检测供应商：从 URL 判断走千帆、火山还是第三方协议
- 100+ 模型可选（涵盖推理、视觉、代码、长上下文等类型）
- 启用百度搜索 (`search_source: "baidu_search_v2"`) 获取实时数据源

### 同花顺桌面端 (Hexin Bridge)

仅 Windows，通过进程内存读写实现双向联动：

| 模块 | 功能 |
|------|------|
| `_reader.py` | `MemReader`: pymem attach → 双级指针读取当前股票代码 |
| `_writer.py` | `WriteProcessMemory` + 自定义消息 `WM_HEXIN_PUSH=0x490` 推送代码 |
| `_watcher.py` | `HexinReadWatcher`: 后台轮询线程，检测切股时回调 |
| `_silencer.py` | `PushSilencer`: TTL 10 秒的防回声锁，防止推送→读回→推送死循环 |
| `_diag.py` | 能力检测 + 活体诊断（实际 attach + read 一次） |
| `bridge.py` | 门面模块：`push_code_to_hexin()` / `create_watcher()` / `diagnose_now()` |

---

# Part 2: 技术架构

## 2.1 项目概述

```
技术栈: Python 3 + tkinter (桌面 UI) + pandas (Excel) + matplotlib (图表)
数据存储: SQLite (WAL 模式) + JSON 文件 + Excel
外部 API: 东方财富 / 腾讯财经 / 百度千帆 / 火山方舟 / DeepSeek 等
代码量: ~28,600 行 Python (213 个 .py 文件)
```

### 目录结构

```
52420/
  main.pyw                    ← 入口文件
  stock_app/
    __init__.py               ← 懒加载 App
    app/
      bootstrap.py            ← App 主类 (619 行)
      state.py                ← AppState 全局单例
      event_bus.py            ← EventBus + Events 常量
    tabs/                     ← UI 标签页 (15 个内置 Tab)
      base.py                 ← BaseTab 基类
      __init__.py             ← Tab 注册表
      history/                ← 5 个 Mixin 子文件
      my_sectors/             ← 9 个 Mixin 子文件
      sector/                 ← 3 个 Mixin 子文件
      replay/                 ← 5 个 Mixin 子文件
      ... (10 个子包)
    services/                 ← 业务逻辑层
      batch_service.py        ← BatchTask + read_stock_data
      heatmap_service.py      ← HeatmapService
      history_service.py      ← 4 个 Service + build_history_index
      hexin_service.py        ← HexinService
      ai_service.py           ← AIService
      ... (14 个 Service)
    repositories/             ← 数据访问层 (7 个 Repository)
    integrations/             ← 外部 API 集成
      eastmoney/              ← 7 个模块
      tencent/                ← 2 个模块
      qianfan/                ← 1 个模块
      hexin/                  ← 7 个模块
    core/                     ← 基础设施
    cache/                    ← 内存缓存策略
    database/                 ← SQLite schema + 迁移
    schemas/                  ← 数据模型
    skills/                   ← AI 技能 (标签聚类/股票分析)
    popup/                    ← 浮窗 MVC (11 个文件)
    ui/                       ← 通用 UI 组件
    widgets.py                ← 公共小部件
  data/                       ← 运行时数据
```

---

## 2.2 启动与关闭流程

### 启动序列 (16 步)

```
main.pyw
  → stock_app/__init__.py (懒加载 App)
    → App.__init__() [bootstrap.py]:
      1.  ensure_dirs()                     # 创建 15 个数据子目录
      2.  init_db() + start_archive_scheduler()  # SQLite 初始化 + 归档调度
      3.  cfg = load_config()               # 加载 config.json
      4.  s = load_settings()               # 加载 app_settings.json
      5.  set_theme(s['theme'])             # 设置暗色/亮色主题
      6.  self.C = theme()                  # 获取主题颜色字典
      7.  tk.Tk()                           # 创建根窗口 (1200x820)
      8.  root.configure(bg=C['bg'])        # 设置背景色
      9.  root.protocol(WM_DELETE_WINDOW)   # 注册关闭回调
      10. self.tabs = {}                    # 初始化 Tab 字典
      11. _build_ui()                       # 构建头部 + Notebook + 加载 15 个 Tab
      12. _setup_shortcuts()                # 绑定 17 个快捷键
      13. _setup_signals()                  # SIGINT 处理 (设置 state.shutdown)
      14. _poll_queues()                    # 启动 80ms 队列轮询循环
      15. PopupWindow(self)                 # 创建浮窗 (可失败，降级为 _NullPopup)
      16. lazy-init: _chart_window, _command_palette, _toast = None
    → App.run():
      root.mainloop()                       # 进入 tkinter 主循环
```

### 关闭序列 (6 步)

```
_on_close():
  1. 批量分析运行中 → 提示确认 → state.shutdown.set()
  2. stop_archive_scheduler() + shutdown_db()  # 停止归档 + 关闭 DB 写入线程
  3. SectorTab._save_partial_on_close()        # 保存板块部分数据
  4. popup.destroy()                           # 销毁浮窗 (停止同花顺监听线程)
  5. 停止涨停提醒服务 (如运行中)
  6. root.destroy()                            # 销毁主窗口
```

---

## 2.3 架构分层

```
┌─────────────────────────────────────────────────┐
│                   tabs (UI 层)                    │
│  只做 UI 渲染和事件绑定，不含业务逻辑            │
│  通过 state.ui_queue / state.log_queue 接收结果  │
│  通过 bus.emit() 发送跨 Tab 请求                 │
├─────────────────────────────────────────────────┤
│                services (业务层)                  │
│  纯业务逻辑，不 import tkinter                   │
│  通过 callback 返回进度，通过返回值返回结果       │
│  调用 integrations / repositories                │
├─────────────────────────────────────────────────┤
│             repositories (数据访问层)             │
│  无状态 OO 包装，模块级单例                      │
│  路由调用到 core/ 和 integrations/               │
├─────────────────────────────────────────────────┤
│            integrations (外部 API 层)             │
│  东方财富 / 腾讯 / 千帆AI / 同花顺              │
│  HTTP 客户端、限流、重试、响应解析               │
├─────────────────────────────────────────────────┤
│               core (基础设施层)                   │
│  config / paths / history / cache_manager        │
│  database_manager / scheduler / data_logger      │
├─────────────────────────────────────────────────┤
│                data (持久化层)                    │
│  JSON 文件 / SQLite 数据库 / Excel / CSV         │
└─────────────────────────────────────────────────┘
```

**调用方向**: tabs → services → repositories / integrations → core → data

**核心原则**:
- UI 层不包含业务逻辑（应下沉到 services）
- Services 不 import tkinter（通过 callback 通知 UI）
- Tab 间不直接引用（通过 EventBus 通信）

---

## 2.4 Tab 注册与 Mixin 机制

### Tab 注册表 (`tabs/__init__.py`)

```python
_builtin_tabs = [
    ("  🌐  市场总览  ", MarketOverviewTab),
    ("  📊  批量分析  ", BatchTab),
    ("  🔍  单股搜索  ", SingleTab),
    ("  🗂️  我的板块  ", MySectorsTab),
    ("  🎯  复盘中心  ", ReplayTab),
    ("  🏭  板块分析  ", SectorTab),
    ("  📋  龙虎榜   ", DragonTigerTab),
    ("  💰  资金流向  ", MoneyFlowTab),
    ("  🔥  热力图   ", HeatmapTab),
    ("  ⛓️  连板追踪  ", ConsecutiveTab),
    ("  📝  复盘日记  ", JournalTab),
    ("  📜  历史记录  ", HistoryTab),
    ("  🔑  API管理   ", ApiTab),
    ("  📝  提示词     ", PromptTab),
    ("  ⚙️  设置       ", SettingsTab),
]
```

支持运行时通过 `register_tab(title, tab_class, position)` 注册自定义 Tab。

### BaseTab 基类

```python
class BaseTab:
    title = "Tab"           # 子类覆盖
    def __init__(self, app):
        self.app = app      # App 实例 (cfg, state, bus, nb, show_message)
        self.frame = None   # tkinter Frame
        self.C = app.C      # 主题颜色字典
    def build(self, parent): # 子类实现：构建 UI
```

### Mixin 拆分模式

大 Tab 通过多继承 + 子包拆分为多个 Mixin：

```python
class MySectorsTab(BaseTab, FavoritesMixin, UserSectorMixin,
                   TagRelationMixin, FavDashboardMixin):
```

| Tab | 子包 | Mixin 文件数 |
|-----|------|-------------|
| HistoryTab | `tabs/history/` | 5 (detail_view, menus, operations, auto_mode, import_subtags) |
| MySectorsTab | `tabs/my_sectors/` | 9 (fav, user_sector, dashboard, tag_relation + 4 子 Mixin) |
| ReplayTab | `tabs/replay/` | 5 (daily, profile, trend, similar, track) |
| MarketOverviewTab | `tabs/market_overview/` | 5 (indices, breadth, sentiment, sector_rank, timeline) |
| SectorTab | `tabs/sector/` | 3 (sector_data, sector_detail, sector_radar) |
| DragonTigerTab | `tabs/dragon_tiger/` | 3 (daily, detail, institution) |
| MoneyFlowTab | `tabs/money_flow/` | 3 (sector_flow, stock_flow, flow_chart) |
| ConsecutiveTab | `tabs/consecutive/` | 2 (ladder, history) |
| JournalTab | `tabs/journal/` | 3 (editor, list, stats) |
| ApiTab | `tabs/api/` | 3 (model_switch, model_store, test_chat) |

---

## 2.5 事件总线系统

### EventBus 实现 (`app/event_bus.py`)

```python
bus = EventBus()  # 模块级单例

bus.on(event_name, callback)     # 订阅
bus.off(event_name, callback)    # 取消
bus.once(event_name, callback)   # 一次性订阅
bus.emit(event_name, *args)      # 发布 (线程安全)
```

**线程安全**: `threading.Lock` 保护 `_subs` 字典。`emit()` 时先在锁内复制 handler 列表，再在锁外遍历执行，防止死锁。

**异常隔离**: 每个 handler 独立 try/except，单个 handler 异常不影响后续 handler。

### Events 常量清单

#### Legacy 事件 (v9.x)

| 常量 | 字符串值 | 用途 |
|------|----------|------|
| `API_KEYS_CHANGED` | `api_keys_changed` | API Key 变更 |
| `THEME_CHANGED` | `theme_changed` | 主题切换 |
| `PROMPT_CHANGED` | `prompt_changed` | 提示词模板编辑 |
| `SETTINGS_CHANGED` | `settings_changed` | 设置保存 |
| `HISTORY_UPDATED` | `history_updated` | 分析历史写入 |
| `FAVORITES_UPDATED` | `favorites_updated` | 自选股列表变更 |
| `BATCH_STARTED` | `batch_started` | 批量分析开始 |
| `BATCH_COMPLETED` | `batch_completed` | 批量分析完成 |
| `REQUEST_BATCH_RUN` | `request_batch_run` | 请求启动批量分析 |

#### Phase 1 事件 (v9.9.8)

| 常量 | 用途 |
|------|------|
| `POPUP_STOCK_SHOWN` | 浮窗正在展示某只股票 |
| `POPUP_MINIMIZED` / `POPUP_RESTORED` | 浮窗最小化/恢复 |
| `POPUP_FOLLOW_CHANGED` | 跟随模式切换 |
| `HEXIN_STOCK_DETECTED` | 同花顺检测到切股 |
| `HEXIN_PUSH_OK` / `HEXIN_PUSH_FAILED` | 推送同花顺成功/失败 |

#### v11.0 新增

| 常量 | 用途 |
|------|------|
| `MARKET_DATA_REFRESHED` | 市场数据刷新 |
| `MARKET_SENTIMENT_CHANGED` | 市场情绪变更 |
| `DRAGON_TIGER_LOADED` | 龙虎榜数据加载 |
| `MONEY_FLOW_UPDATED` | 资金流向更新 |
| `CONSECUTIVE_DATA_READY` | 连板数据就绪 |
| `WATCHLIST_ADD_REQUEST` | 请求加入自选 |
| `JOURNAL_ENTRY_ADDED` / `UPDATED` | 日记条目增/改 |

#### v12.0 预留 (量化框架)

`WS_CONNECTED` / `WS_DISCONNECTED` / `WS_QUOTE_UPDATE` / `WS_DEPTH_UPDATE` / `TRADE_SIGNAL` / `TRADE_EXECUTED` / `TRADE_FAILED` / `BACKTEST_STARTED` / `BACKTEST_PROGRESS` / `BACKTEST_COMPLETED` / `PLUGIN_LOADED` / `PLUGIN_UNLOADED` / `PLUGIN_ERROR`

### 核心事件流转

```
                    ┌─── RadarTab ──────────┐
                    ├─── DragonTigerTab/daily ┤
REQUEST_BATCH_RUN ──┼─── ConsecutiveTab/ladder ┼──→ BatchTab (唯一消费者)
(6 个生产者)        ├─── HistoryTab/menus ────┤
                    ├─── MySectorsTab/fav ───┤
                    └─── MySectorsTab/sector ─┘

FAVORITES_UPDATED:
  RadarTab, HistoryTab, MySectorsTab, SectorTab ──→ MySectorsTab (刷新视图)

HISTORY_UPDATED:
  BatchTab, SingleTab, HistoryTab/import, ReplayTab/track ──→ HistoryTab + MySectorsTab

API_KEYS_CHANGED:
  ApiTab ──→ BatchTab (重建 Key 状态卡)
```

---

## 2.6 全局状态与线程模型

### AppState 单例 (`app/state.py`)

| 属性 | 类型 | 用途 |
|------|------|------|
| `save_lock` | `threading.Lock` | 保存操作的全局锁 |
| `shutdown` | `threading.Event` | 关闭信号 |
| `paused` | `threading.Event` | 批量分析暂停信号 |
| `log_queue` | `queue.Queue` | 工作线程 → 主线程日志写入 |
| `ui_queue` | `queue.Queue` | 工作线程 → 主线程 UI 更新 |
| `running` | `bool` | 批量分析是否运行中 |
| `failed_stocks` | `list` | 失败股票列表 |
| `last_batch_df` | `DataFrame` | 最近一次批量分析结果 |
| `last_output` | `str` | 最近输出文件路径 |

### 队列轮询机制 (`_poll_queues`)

**间隔**: 80 毫秒，通过 `root.after(80, self._poll_queues)` 自调度。

```
工作线程                          主线程 (tkinter)
   │                                  │
   │── state.log_queue.put(...) ──→   │ drain queue → write_log(widget, msg, tag)
   │                                  │
   │── state.ui_queue.put(fn) ──→     │ drain queue → fn()
   │                                  │
```

**log_queue 格式**:
- `(widget, msg, tag)` — 写入指定 widget
- `(msg, tag)` — 默认写入 BatchTab.log_w

**ui_queue 格式**: 无参 callable，主线程直接调用 `fn()`

### 后台线程模式

所有耗时操作遵循同一模式：

```python
# UI 层 (tab)
def _start(self):
    threading.Thread(target=self._worker, daemon=True).start()

def _worker(self):
    result = service.do_work()              # 在工作线程执行
    state.ui_queue.put(lambda: self._update_ui(result))  # 回传主线程
```

### 锁清单

| 锁 | 位置 | 保护对象 |
|----|------|----------|
| `_EM_LOCK` | `eastmoney/_http.py` | HTTP Session 单例 + 请求时间戳限流 |
| `_mem_lock` | `cache/memory_cache.py` | 内存缓存字典 |
| `_WRITE_LOCK` | `core/database_manager.py` | DB 写入队列 |
| `_NAME_CACHE_LOCK` | `tencent/names.py` | 股票名称磁盘缓存 |
| `PushSilencer._lock` | `hexin/_silencer.py` | 防回声 TTL 追踪字典 |

---

## 2.7 数据缓存架构

### 三级缓存

```
┌─────────────┐    未命中    ┌─────────────┐    未命中    ┌─────────────┐
│  Tier 1     │  ────────→  │  Tier 2     │  ────────→  │  Tier 3     │
│  内存缓存   │             │  SQLite DB  │             │  外部 API   │
│  TTL 5 分钟 │             │  WAL 模式   │             │  东方财富等 │
└─────────────┘             └─────────────┘             └─────────────┘
     命中 ↓                      命中 ↓                      成功 ↓
   立即返回                   回填内存 → 返回           写内存+入DB队列 → 返回
                                                          失败 ↓
                                                       DB 兜底 → 返回
```

### cached_api_call 完整流程

1. 查内存缓存 → 命中且未 force_refresh → **返回**
2. 离线模式 (`_prefer_db_for_reads=True`) → 查 DB → 命中 → 回填内存 → **返回**
3. 调用 API 函数
4. API 成功（非空、无 error key）→ 写内存 + 入 DB 异步写入队列 → **返回**
5. API 失败 → 尝试 DB 兜底 → 有数据 → 回填内存 → **返回**
6. 全部失败 → **返回空**

### 数据库异步写入

- `enqueue_write(table, data)` → 追加到 `_WRITE_QUEUE` (锁保护)
- 后台守护线程 `db-writer` 批量 drain 队列，执行 UPSERT
- `write_now()` 提供同步写入（关键操作用）
- SQLite WAL 模式 + `busy_timeout=5000` 支持并发读

---

## 2.8 数据库 Schema

SQLite 数据库路径: `data/cache/market_data.db`

| 表名 | 用途 | 唯一键 |
|------|------|--------|
| `sectors` | 板块排名（概念/行业） | `(date_key, sector_type, code)` |
| `sector_stocks` | 板块成分股 | `(date_key, sector_code, code)` |
| `limit_up` | 每日涨停板 | `(date_key, code)` |
| `market_indices` | 主要指数数据 | `(date_key, code)` |
| `market_breadth` | 涨跌统计 | `(date_key)` |
| `money_flow` | 板块/个股资金流向 | `(date_key, flow_type, code)` |
| `dragon_tiger` | 龙虎榜机构数据 | `(date_key, code)` |
| `stocks_snapshot` | 全市场快照 | `(date_key, code)` |
| `limit_up_timeline` | 涨停时间分布 | `(date_key, code)` |
| `money_flow_history` | 资金流向历史 | `(date_key, code, flow_date)` |

每张表均包含 `raw_json TEXT`（原始 API 响应）和 `updated_at TEXT` 列。

**自动迁移**: `database/migrations.py` 检查现有表列与期望定义的差异，自动 `ALTER TABLE ADD COLUMN` 补齐缺失列。

---

## 2.9 服务层规范

### 设计规范

1. **不 import tkinter** — Service 内不允许写 UI
2. **通过 callback 通知进度** — 长任务接受 `on_progress` / `on_log` 回调
3. **通过返回值返回结果** — 结构化数据直接 return
4. **异常往外抛** — 由调用方决定如何展示
5. **构造器注入** — `__init__(repo=None)` 模式，repo 默认为模块级单例

### 三种通信模式

| 模式 | 适用场景 | 示例 |
|------|----------|------|
| 直接返回值 | 短操作 | `HeatmapService.load_data()` → `(data, source)` |
| Callback 进度 | 长任务 | `BatchTask` 的 `on_log` / `on_progress` / `on_complete` |
| 元组返回 | 带错误信息 | `read_excel_tags()` → `(data, error_msg_or_None)` |

### Service 清单

| Service | 文件 | 职责 |
|---------|------|------|
| `BatchTask` | `batch_service.py` | 批量分析任务编排、多线程调度、数据持久化 |
| `HeatmapService` | `heatmap_service.py` | 板块数据加载、统计计算、API 测试 |
| `AIService` | `ai_service.py` | AI 分析封装 |
| `LLMService` | `llm_service.py` | LLM 通用调用 |
| `HexinService` | `hexin_service.py` | 同花顺诊断/测试/配置管理 |
| `BatchRequeryService` | `history_service.py` | 批量重查行情 |
| `DailyQuotesExporter` | `history_service.py` | 当日行情导出 |
| `ContentEditService` | `history_service.py` | 详情面板内容回写历史 |
| `StarredExportService` | `history_service.py` | 星标记录导出 |
| `SectorAnalysisService` | `sector_service.py` | 板块分析 |
| `SectorRefreshService` | `sector_service.py` | 板块数据刷新 |
| `MarketOverviewService` | `market_overview_service.py` | 市场总览数据聚合 |
| `DragonTigerService` | `dragon_tiger_service.py` | 龙虎榜数据 |
| `MoneyFlowService` | `money_flow_service.py` | 资金流向数据 |
| `ConsecutiveLimitService` | `consecutive_limit_service.py` | 连板追踪数据 |
| `JournalService` | `journal_service.py` | 复盘日记 CRUD |

---

## 2.10 仓库层规范

### 设计原则

- **无状态**: 实例无字段，只做路由调用
- **单例**: 模块级 `xxx_repo = XxxRepository()` (所有实例等价)
- **纯数据访问**: 不含业务逻辑，不操作 UI
- **渐进迁移**: 旧 `core/*` 模块保留向后兼容，新代码使用 Repository

### Repository 清单

| Repository | 单例 | 封装 |
|------------|------|------|
| `HistoryRepository` | `history_repo` | 分析历史 CRUD、搜索、导出 |
| `SectorRepository` | `sector_repo` | 板块快照、板块数据、缓存 API |
| `MarketOverviewRepository` | `market_overview_repo` | 市场概览数据 |
| `DragonTigerRepository` | `dragon_tiger_repo` | 龙虎榜数据 |
| `MoneyFlowRepository` | `money_flow_repo` | 资金流向数据 |
| `ConsecutiveLimitRepository` | `consecutive_limit_repo` | 连板追踪数据 |
| `JournalRepository` | `journal_repo` | 复盘日记 |

---

## 2.11 快捷键系统

### 快捷键清单

| 设置键 | 默认绑定 | 功能 |
|--------|----------|------|
| `shortcut_search` | `<Control-Return>` | 触发单股搜索 |
| `shortcut_clear_log` | `<Control-l>` | 清空当前 Tab 日志 |
| `shortcut_undo` | `<Control-z>` | 浮窗回退上一只股票 |
| `shortcut_toggle_popup` | `<F1>` | 显示/隐藏浮窗 |
| `shortcut_minimize_popup` | `<F2>` | 最小化/恢复浮窗 |
| `shortcut_palette` | `<Control-k>` | 打开命令面板 |
| `shortcut_chart` | `<Control-m>` | 打开 K 线图窗口 |
| `shortcut_toggle_alert` | `<Control-Alt-l>` | 切换涨停提醒监控 |
| `shortcut_tab_1` ~ `shortcut_tab_8` | `<Control-Key-1>` ~ `<Control-Key-8>` | 切换到第 1~8 个 Tab |

### 实现细节

- 使用 `root.bind_all(seq, handler)` **全局绑定**（不是 `root.bind`），确保在 Entry/Text/Treeview 等获得焦点时快捷键仍然生效
- 闭包陷阱规避: `lambda e, a=action: a()`
- 支持运行时重绑: `rebind_shortcuts(new_mapping)` 先 unbind 旧序列再 bind 新序列
- 用户在设置 Tab 编辑后**立即生效**，无需重启

---

## 2.12 浮窗系统架构

### MVC 拆分 (11 个文件)

```
popup/
  facade.py          → PopupWindow        # 向后兼容门面，委托给 PopupController
  controller.py      → PopupController     # 核心协调器 (继承 HexinCtrlMixin + LifecycleMixin)
  view.py            → PopupView           # tkinter 控件构建和渲染
  render.py          → PopupRenderMixin    # 渲染方法 Mixin
  state.py           → PopupState          # 浮窗本地运行状态 (code, name, follow_mode, records)
  sync.py            → HexinSync           # 同花顺文件监听 + 防回声
  ball.py            → FloatingBall        # 最小化浮动球
  drag.py            → DragResizeHandler   # 拖拽、调整大小、几何持久化
  updater.py         → QuoteUpdater        # 异步行情获取
  hexin_ctrl.py      → PopupHexinCtrlMixin # 同花顺推送/控制方法
  lifecycle.py       → PopupLifecycleMixin # 窗口显示/隐藏/销毁生命周期
  chart_window.py    → ChartWindow         # K 线图独立窗口 (单例)
```

### 三条数据流

```
同花顺进程 ←→ HexinSync (内存读写) → PopupController → PopupView (更新 UI)
    ↑                                                      │
    └──── push_code_to_hexin() ←── 用户点击蓝色代码 ────────┘

主程序 Tab → App.notify_stock_focus() → PopupController → 浮窗切换股票
浮窗       → App._do_ai_analyze_from_popup() → SingleTab (AI 分析)
```

### 防回声机制

```
用户在浮窗点击代码 "000001"
  → push_code_to_hexin("000001")  → 写入同花顺内存
  → silencer.suppress("000001", ttl=10s)  → 标记抑制
  → HexinSync 读到 "000001"  → silencer.is_suppressed() == True  → 忽略
  → 10 秒后 silencer 过期  → 正常监听恢复
```

---

## 2.13 数据目录结构

### DIRS (15 个目录)

| 键 | 路径 | 用途 |
|----|------|------|
| `config` | `data/config` | 配置文件 |
| `output` | `data/output` | 批量分析 Excel 结果 |
| `backup` | `data/output/backup` | 输出备份 |
| `history` | `data/history` | 分析历史记录 |
| `reports` | `data/reports` | HTML 报告 |
| `exports` | `data/exports` | 星标/自选导出 |
| `logs` | `data/logs` | 运行日志 |
| `temp` | `data/temp` | 临时文件 |
| `market` | `data/market` | 市场数据 |
| `sector_snapshots` | `data/sector_snapshots` | 板块每日快照 |
| `dragon_tiger` | `data/dragon_tiger` | 龙虎榜数据 |
| `money_flow` | `data/money_flow` | 资金流向数据 |
| `consecutive_limit` | `data/consecutive_limit` | 连板追踪数据 |
| `journal` | `data/journal` | 复盘日记数据 |
| `cache` | `data/cache` | SQLite 数据库缓存 |

### PATHS (5 个文件)

| 键 | 路径 | 用途 |
|----|------|------|
| `config` | `data/config/config.json` | API 配置、prompt 模板 |
| `favorites` | `data/config/favorites.json` | 自选股列表 |
| `stock_dict` | `data/config/stock_dict.json` | 股票名称↔代码字典 |
| `settings` | `data/config/app_settings.json` | 应用设置 |
| `log` | `data/logs/app.log` | 应用日志 |
