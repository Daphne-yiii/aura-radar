# Aura Radar — 制作流程与开发文档

这份文档记录 Aura Radar 从 0 到 1 的搭建过程、模块职责和数据管线，
面向需要接手修改的协作者。产品功能说明见 `README.md`。

---

## 1. 项目定位

美妆 / 个护趋势情报看板：自动聚合 11 个信源，按 **9 个品类 × 4 个地区** 分类，
计算热度分（heat），为每条趋势配一张**真实产品实拍图**，并产出月度 digest 与
季度 Top-10 榜单。形态上既能在浏览器里跑，也能打包成 Windows 桌面窗口。

## 2. 目录结构

```
aura-radar/
├── app.py                 Flask 入口（路由 + 启动引导）
├── desktop_app.py         桌面启动器（后台起 Flask + pywebview 原生窗口）
├── launch.bat             Windows 一键启动脚本
├── AuraRadar.spec         PyInstaller 打包配置（重新打包用）
├── backend/
│   ├── config.py          全局配置：品类/地区/关键词/信源权重/刷新周期
│   ├── store.py           线程安全的 JSON 持久化（data/state.json）
│   ├── classify.py        品类与地区打标、热度打分
│   ├── digest.py          月度 digest 生成
│   ├── products.py        季度 Top-10 榜单（8 个零售平台聚合，最大模块）
│   ├── scheduler.py       后台线程：定时刷新 + 月度 rollup + 季度快照
│   └── sources/           采集层
│       ├── __init__.py    编排器 collect_all() / refresh()，三层降级
│       ├── press.py       RSS 采集（Mintel/Allure/WWD/Cosmetics Business 等）
│       ├── rss.py         RSS 解析工具
│       ├── nielsen.py     NielsenIQ（有 key 走 API，否则公开 insights 文章）
│       ├── gtrends.py     Google Trends RSS（9 个地区）
│       ├── social.py      TikTok / Rednote（DuckDuckGo HTML 代理）
│       ├── trendhunter.py TrendHunter（curl_cffi 模拟 Chrome TLS 过 WAF）
│       ├── curated.py     人工研究的种子数据（离线兜底，永远参与合并）
│       └── ogimage.py     给缺图的趋势补 og:image
├── data/                  运行数据（state.json 采集结果 + 两份静态研究数据）
├── templates/index.html   单页前端
├── static/                css / js / img
├── tools/                 一次性脚本（清洗、补图、做图标、诊断、翻译校验）
└── retired-assets/        废弃的旧图标，仅留档
```

## 3. 运行方式（任选一种）

```powershell
# 1) 浏览器模式（最省事）
python app.py                # 默认 5001，被占用/被拒时自动改用系统分配端口

# 2) 原生桌面窗口
python desktop_app.py        # 或双击 launch.bat

# 3) 独立 exe（需先打包，见第 9 节）
dist\AuraRadar.exe
```

依赖：

```powershell
python -m pip install -r requirements.txt            # 后端
python -m pip install -r requirements-desktop.txt    # 只有桌面窗口需要
```

## 4. 数据流

```
启动 app.py
   └─ _bootstrap()
        ├─ store.load_state()         读 data/state.json
        ├─ 无数据时同步跑一次 refresh()
        └─ scheduler.start()          起后台线程

refresh()（手动点刷新按钮、或调度器每 N 小时触发）
   ├─ collect_all()   11 个信源并发采集，单源 60s 超时、异常隔离
   ├─ store.upsert_trends()   按 url / 标题去重，保留最新 1500 条
   ├─ ogimage.enrich_missing() 补产品实拍图（单轮上限 40 条）
   ├─ digest.build_digest()    生成本月 digest
   └─ store.save_state()      原子写回（tmp + os.replace）

前端
   ├─ GET  /api/trends?region=&category=&month=&q=   趋势卡片
   ├─ GET  /api/products/top?quarter=                Top-10 榜单
   ├─ GET  /api/digest/<month>                       月度 digest
   ├─ GET  /api/status                               信源健康度/枚举值
   ├─ POST /api/refresh                              触发后台刷新
   └─ GET  /api/img?url=...                          图片代理（去 Referer 防盗链）
```

## 5. 信源与三层降级

`backend/config.py` 的 `SOURCES` 是唯一信源注册表，每项含 `tier` / `weight` /
`default_region`；前端的图例颜色来自 `TIER_COLORS`。

| tier | 含义 | 触发条件 |
| --- | --- | --- |
| `paid` | 官方 API | 配了 `MINTEL_API_KEY` / `NIELSEN_API_KEY` / `TIKTOK_CLIENT_KEY` / `REDNOTE_COOKIE` |
| `live` | 公开网页 / RSS / 代理 | 没 key 时的默认路径 |
| `curated` | 人工研究种子 | **永远合并进结果**，保证断网也有内容 |

关键约定：

- 任一信源崩溃不影响整体（`_safe()` 吞异常，状态写进 `source_status` 前端可见）。
- TikTok / Rednote 走 DuckDuckGo HTML 代理，只有带 `product_image` 才保留。
- 企业新闻（人事任命、财报）用 `_CORPORATE` 正则过滤掉，不算趋势。
- `is_beauty_related()` 必须用**词边界正则**，否则 `spa` 会误命中 `espagne` / `sparks`。
- Google Trends 只保留**标题本身含美妆词**的条目。

## 6. 定时任务

`backend/scheduler.py` 一个守护线程，循环周期 `REFRESH_INTERVAL_HOURS`（默认 6 小时）：

1. `refresh()` 重新采集；
2. 重建本月 digest；
3. 到 `MONTHLY_DIGEST_DAY`（默认每月 1 号）补上月 digest；
4. 季度滚动时冻结上一季榜单、开启新一季榜单。

改频率不用改代码：写进 `.env` 即可（`REFRESH_INTERVAL_HOURS=24`）。

## 7. 图片策略（硬性要求）

每条趋势卡片必须显示**真实产品实拍图**，不用图库图 / AI 生成图。

- curated 种子自带品牌官网 og:image（Rare Beauty / Shiseido / Olaplex / COSRX / Ulta CDN 等）。
- 采集后缺图的由 `ogimage.py` 回补：抓 `og:image`，`urljoin` 处理相对路径，
  过滤 logo / icon 类小图。
- 展示走 `/api/img` 代理：先用 `curl_cffi` 模拟 Chrome TLS 指纹，失败再退回
  普通 `requests`，并去掉 `Referer` 绕过防盗链；>5 MB 直接 502。
- 校验：`python tools/verify_images.py`。

## 8. 前端

`templates/index.html` 单文件（Jinja 渲染时注入 insights / personas），
交互逻辑在 `static/js/`，样式在 `static/css/`。
`/api/trends` 已按 heat 倒序返回，前端只做筛选与渲染，不再二次排序。

## 9. 打包 Windows 桌面 exe

```powershell
python -m pip install pyinstaller
python -m PyInstaller --noconfirm --onefile --noconsole --name AuraRadar `
    --icon static/img/favicon.ico `
    --add-data "templates;templates" --add-data "static;static" --add-data "data;data" `
    desktop_app.py
```

产物 `dist/AuraRadar.exe`（约 27 MB）。注意：**未签名 exe 会被 Windows
智能应用控制拦截**（表现为双击无反应），可右键 → 属性 → 解除锁定，或改用
`pythonw` 快捷方式（`python tools/install_desktop_shortcut.py`）。

## 10. 环境变量

复制 `.env.example` 为 `.env`（已在 `.gitignore` 中，**不要提交**）：

```
MINTEL_API_KEY=         # 可选，付费层
NIELSEN_API_KEY=        # 可选
TIKTOK_CLIENT_KEY=      # 可选
REDNOTE_COOKIE=         # 可选
REFRESH_INTERVAL_HOURS=6
MONTHLY_DIGEST_DAY=1
AURA_PORT=5001          # 端口被系统拒绝时自动改用系统分配端口
```

## 11. 常见改法

| 想改什么 | 改哪里 |
| --- | --- |
| 加/删信源 | `backend/config.py` 的 `SOURCES` + `backend/sources/__init__.py` 的 `jobs` |
| 加品类或调关键词 | `backend/config.py` 的 `CATEGORIES` / `CATEGORY_KEYWORDS` |
| 调地区判断 | `REGION_KEYWORDS` |
| 调热度算法 | `backend/classify.py` |
| 改刷新频率 | `.env` 的 `REFRESH_INTERVAL_HOURS` |
| 改种子内容 | `backend/sources/curated.py`（改完跑 `tools/refresh_curated.py`） |
| 改榜单规则 | `backend/products.py` |
| 换图标 | `tools/make_icon.py` → `tools/verify_icons.py` |

## 12. 已知坑（排错先看这里）

1. **端口被拒（WinError 10013）**：某些 Windows 机器 / 终端管控会拒绝所有显式
   端口，只有让系统分配（bind 到 0）才成功。`desktop_app.py` 与 `app.py` 已内置
   自动回退，日志会打印实际端口——**看控制台输出的地址，不要死记 5001**。
2. **`python` 命令静默不执行**：PATH 上只有微软商店别名，真实解释器要写完整路径
   （如 `C:\Users\26430\AppData\Local\Python\pythoncore-3.14-64\python.exe`），
   `launch.bat` 已处理。
3. **僵尸进程占端口**：Windows `SO_REUSEADDR` 允许多个进程绑同一端口，重启前先
   `netstat -ano | findstr :<端口>` 找到 PID 再杀。
4. **PowerShell 编码**：跑脚本前加 `$env:PYTHONIOENCODING='utf-8'`，否则 GBK 报错。
5. **Python 3.14**：`HTTPResponse.read()` 不再接受 `decode` 参数。
6. **PyInstaller onefile 有两个进程**：父进程（bootloader，无窗口）+ 子进程（真窗口），
   排查时别只盯着启动 PID。

## 13. 数据文件

| 文件 | 说明 | 是否提交 |
| --- | --- | --- |
| `data/state.json` | 采集结果（趋势、digest、榜单、信源状态），保留最新 1500 条 | 提交，方便 clone 后直接有内容 |
| `data/consumer_insights.json` | 「Beauty Consumer Pulse」面板静态数据 | 提交 |
| `data/consumer_personas.json` | 消费者 personas 静态数据 | 提交 |
| `.env` | 密钥 | **不提交** |
| `dist/` | 打包产物 | **不提交** |

## 14. tools/ 脚本一览

一次性维护脚本，不是运行时依赖，保留下来是为了追溯"这块数据是怎么洗出来的"。

- **采集/清洗**：`refresh_curated.py`、`rebuild_state.py`、`redistribute_dates.py`、
  `purge_bad_xhs.py`、`final_catalog_cleanup.py`、`refresh_product_boards.py`
- **图片**：`extract_images*.py`（手工抓 og:image）、`verify_images.py`（校验全加载）
- **图标**：`make_icon.py`、`verify_icons.py`、`verify_icon_live.py`、
  `preview_icon_sizes.py`、`preview_fonts.py`
- **诊断**：`diag.py`、`diag_state.py`、`final_diag.py`、`debug_match.py`、
  `inspect_catalog.py`、`check_board.py`、`verify_timeseries.py`
- **文案/语种**：`translate_consumer_insights.py`、`translate_personas.py`、
  `audit_cjk.py`、`dump_cjk.py`、`check_personas_cjk.py`、`verify_english.py`
- **安装**：`install_desktop_shortcut.py`（建桌面 .lnk）
