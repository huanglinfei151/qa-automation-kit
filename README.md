# qa-automation-kit

一套**开箱即跑**的 Python 自动化测试框架：接口（pytest + requests）+ UI（Playwright Page Object），自带 Mock 被测系统，clone 下来 3 分钟出报告。

> 定位：不是玩具 demo。它包含真实项目里的分层、数据驱动、失败截图、Allure 报告、CI 流水线和对真实环境的切换开关。

---

## 1. 它能做什么

| 能力 | 说明 |
|---|---|
| 接口自动化 | requests 会话封装、token 管理、断言失败自动带响应体上下文 |
| UI 自动化 | Playwright + Page Object，统一 `data-testid` 定位，无 sleep |
| 数据驱动 | 用例数据放 `data/*.yaml`，加场景不改代码 |
| 失败可追溯 | 失败自动截图进 Allure；每次请求/响应原文进报告；`reports/logs/run.log` 全量日志 |
| 双报告 | Allure（趋势/步骤/附件）+ pytest-html（单文件可邮件发） |
| 零依赖启动 | 内置 Mock 服务（标准库实现），不需要后端、不需要测试环境 |
| 一键切环境 | 改 `config.yaml` 或一个环境变量即可指向客户环境 |
| CI 就绪 | GitHub Actions：每次 push 跑全量、产出报告、发布到 Pages |

---

## 2. 架构

```mermaid
flowchart LR
    subgraph DATA["数据层"]
        Y["data/*.yaml<br/>用例数据 + 期望结果"]
    end

    subgraph CORE["框架层 framework/"]
        C["config<br/>配置加载"]
        FX["fixtures<br/>pytest 夹具"]
        API["api<br/>接口客户端"]
        PO["pages<br/>页面对象"]
        UT["utils<br/>日志·断言·数据加载"]
    end

    subgraph TESTS["用例层 tests/"]
        TA["api/<br/>接口用例"]
        TU["ui/<br/>UI 用例"]
    end

    subgraph SUT["被测系统"]
        MOCK["Mock 服务<br/>REST + HTML"]
        REAL["真实环境<br/>staging / 客户现场"]
    end

    subgraph OUT["产出"]
        ALLURE["Allure 报告"]
        HTML["pytest-html"]
        LOG["run.log"]
    end

    Y --> TA & TU
    C --> FX
    UT --> API & PO
    FX --> TA & TU
    TA --> API --> MOCK
    TU --> PO --> MOCK
    MOCK -. "改 config 切换" .-> REAL
    TA & TU --> ALLURE & HTML & LOG
```

**分层的意义**：用例只描述业务，不碰 HTTP 细节也不碰选择器。接口地址变了改配置，页面改版了改页面对象，业务场景变了改 YAML——三者互不影响。

---

## 3. 目录结构

```
qa-automation-kit/
├── config/config.yaml          # 环境、超时、浏览器、账号
├── framework/
│   ├── config/settings.py      # 配置加载（YAML + 环境变量覆盖）
│   ├── fixtures/plugins.py     # 全部 pytest 夹具
│   ├── api/client.py           # 接口客户端
│   ├── pages/                  # 页面对象（base / login / inventory）
│   └── utils/                  # logger / assertions / data_loader
├── tests/
│   ├── api/                    # 接口用例（含数据驱动）
│   └── ui/                     # UI 用例
├── data/                       # YAML 用例数据
├── mockserver/                 # 内置 Mock 服务 + 被测页面
├── conftest.py                 # 插件注册 + 失败截图钩子
├── pytest.ini                  # 标记、报告路径、pythonpath
├── .github/workflows/ci.yml    # CI 流水线
└── docs/                       # 操作手册与设计说明
```

---

## 4. 快速开始

```bash
# 1. 创建虚拟环境
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate

# 2. 安装依赖
pip install -r requirements.txt

# 3. 下载浏览器内核（约 130MB）
python -m playwright install chromium
#   国内网络慢时用镜像：
#   PLAYWRIGHT_DOWNLOAD_HOST=https://npmmirror.com/mirrors/playwright python -m playwright install chromium

# 4. 跑全量
pytest

# 5. 看报告
allure serve reports/allure-results
```

看到 `31 passed` 即环境正常。Mock 服务会由夹具自动拉起并分配随机端口，不需要手动启动。

---

## 5. 常用命令

| 命令 | 用途 |
|---|---|
| `pytest` | 全量（接口 + UI） |
| `pytest tests/api` | 只跑接口 |
| `pytest -m smoke` | 只跑冒烟，上线前最小回归集 |
| `pytest -m "not ui"` | 排除 UI（CI 或本机没浏览器时） |
| `pytest -m negative` | 只跑异常/反向场景 |
| `pytest --headed` | 打开浏览器可视化调试 |
| `pytest -n 4 -m "not ui"` | 并行加速（建议只用于接口） |
| `allure serve reports/allure-results` | 起临时服务看报告 |
| `allure generate reports/allure-results -o reports/allure-report --clean` | 生成静态报告 |
| `python -m mockserver.app --port 8000` | 手动起 Mock 服务，浏览器看被测页面 |

手动起 Mock 后：登录页 <http://127.0.0.1:8000/login.html>，账号 `qa.admin / Passw0rd!`。

---

## 6. 接到真实项目（三步）

1. **改地址**：`config/config.yaml` 里新增一个环境，或在命令行 `QA_ENV=staging pytest`。
2. **改接口**：`framework/api/client.py` 按真实接口补业务方法（只写路径和参数，不写断言）。
3. **改页面**：`framework/pages/` 按真实页面改定位，优先让前端加 `data-testid`。

再把 `data/*.yaml` 的用例数据换成真实业务场景即可。用例文件（`tests/`）基本不用动——这是分层设计的直接收益。

---

## 7. 设计取舍（面试和售前都会问）

- **为什么自带 Mock 服务**：外部依赖会让"跑不通"变成环境问题而不是代码问题。自带 Mock 后，任何人 clone 即可复现，CI 也不会因环境抖动变红。
- **为什么统一 `data-testid`**：CSS/XPath 绑定了样式，前端一改版就批量崩。测试与开发约定 testid 是成本最低的契约。
- **为什么禁止 `time.sleep`**：UI 页面用渲染序号（`window.__renderSeq`）判断异步渲染是否完成，接口断言用 Playwright 的自动重试 `expect`。sleep 只会同时带来"偶发失败"和"白白等待"。
- **为什么断言写在用例而不是客户端**：同一个接口在成功/失败/权限不足等场景要不同断言，写进客户端就锁死了复用性。
- **为什么用例要自清理**：数据驱动的创建用例在 `finally` 里删除自己造的数据，否则统计类断言（总数 25）会被污染，用例之间就产生了隐式依赖。

---

## 8. 当前验证状态

```
$ pytest
31 passed in 9.39s
```

| 分类 | 数量 | 覆盖 |
|---|---|---|
| 接口用例 | 22 | 健康检查、登录（6 组数据）、鉴权、分页、排序、搜索、CRUD 全链路、创建校验（6 组数据） |
| UI 用例 | 9 | 登录（4 组数据）、首屏、分页、搜索命中/未命中、排序切换 |

Allure 报告：`reports/allure-report/index.html`（31 passed / 0 failed / 8.3s）。

---

## 9. 上传到 GitHub 与开 CI

见 [`docs/02-上传到GitHub操作手册.md`](docs/02-上传到GitHub操作手册.md)，逐条命令、逐张截图位置都写清了，含常见报错处理。
