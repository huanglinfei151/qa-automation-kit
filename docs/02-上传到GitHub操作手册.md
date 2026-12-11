# 02 · 上传到 GitHub 操作手册

面向：已经有本地代码、需要把它变成"别人能点开的 GitHub 仓库 + 自动跑 CI + 在线报告链接"的人。
本手册所有命令都可以直接复制，**按顺序执行即可**。

最终你会得到三样东西：
1. 一个公开仓库 `qa-automation-kit`（面试/接单时直接甩链接）
2. 每次 push 自动跑测试的 CI（绿勾截图很有说服力）
3. 一个在线 Allure 报告链接（`https://<你的用户名>.github.io/qa-automation-kit/`）

---

## 第 0 步：先在本地跑通

**别把跑不通的代码传上去**。确认这一步的输出是 `31 passed`：

```bash
cd qa-automation-kit
.venv\Scripts\activate
pytest
```

---

## 第 1 步：确认 Git 可用（本机已处理，附排错方法）

> **本机状态：已安装并配置完成，这一节不用再做，直接跳到第 3 步。**
> - Git 位置：`D:\tools\PortableGit`（已加入用户 PATH）
> - 身份：`huanglinfei151` / `huanglinfei151@users.noreply.github.com`
> - 仓库已 `git init`、分支已是 `main`、首次提交已完成（41 个文件）

如果你在**新终端**里仍然看到 `无法将"git"项识别为 cmdlet…`，按下面任一条处理：

**① 重开终端**（最常见原因）
改 PATH 后，已经打开的 PowerShell / cmd / PyCharm 都不会自动读到新值。关掉重开即可。

**② 手工确认 PATH 里有没有**
```powershell
[Environment]::GetEnvironmentVariable('Path','User')
```
应该能看到 `D:\tools\PortableGit\cmd` 结尾。

**③ 临时救急**（不想重开终端时）
```powershell
$env:Path += ';D:\tools\PortableGit\cmd'
git --version
```

**④ 想换成官方安装版**
```powershell
winget install --id Git.Git -e --source winget
```
> 本机实测：winget 能搜到包但 `install` 静默失败（需要 UAC 提权，非交互模式下会被拦）。
> 如果要用官方版，请**手动**从 <https://git-scm.com/download/win> 下载安装，安装时选
> "Git from the command line and also from 3rd-party software"。

### 身份校验（本机已配好，仅作确认）

```bash
git config --global user.name
git config --global user.email
```

`user.email` 用 `xxx@users.noreply.github.com` 这种形式是 GitHub 官方的隐私邮箱，
只要前缀和你的 GitHub 用户名一致，提交就能正确关联到头像。
**如果你的 GitHub 用户名不是 `huanglinfei151`，改成你自己的再重做一次提交：**

```bash
git config --global user.email "你的GitHub用户名@users.noreply.github.com"
cd D:/wbproject/gaoqian/qa-automation-kit
git commit --amend --reset-author --no-edit
```

---

## 第 2 步：本地仓库状态（已完成，仅作确认）

```bash
cd D:/wbproject/gaoqian/qa-automation-kit
git log --oneline -1     # 应看到 00adb17 feat: 初始化自动化测试框架…
git status -sb           # 应看到 ## main，且没有未跟踪文件
git ls-files | wc -l     # 应为 41
```

应该看不到 `.venv/`、`reports/allure-results/`、`.env`（`.gitignore` 已拦掉）。
如果误入库，执行：

```bash
git rm -r --cached .venv reports
git commit -m "chore: 移除不应入库的产物"
```

> 保险起见，检查一下有没有真实账号密码被提交：
> `git grep -n -i "password" -- "*.yaml" "*.py"`
> 本项目的密码全部是 Mock 演示账号，可以公开。

---

## 第 3 步：在 GitHub 创建空仓库

1. 打开 <https://github.com/new>
2. **Repository name** 填 `qa-automation-kit`
3. **Description** 建议填：`pytest + Playwright 自动化测试框架｜接口 + UI + 数据驱动 + Allure + CI`
4. 可见性：**Public**（求职/接单必须公开，私有仓库别人看不到绿勾和报告）
5. **下面三个勾全部不要勾**：Add README / Add .gitignore / Choose a license
   —— 勾了会产生一次初始提交，和你本地的提交冲突，push 时会报 `rejected`
6. 点 **Create repository**

创建成功后页面会显示一串命令，**不要按它给的复制**（它假设你还没有本地仓库），按下面第 4 步走。

---

## 第 4 步：关联远程并推送

### 认证方式选择

| 方式 | 适合 | 说明 |
|---|---|---|
| **HTTPS + Personal Access Token**（推荐新手） | 不想装额外工具 | 密码处粘贴 Token，不是登录密码 |
| SSH | 长期使用 | 一次配置永久免密 |
| GitHub CLI | 喜欢命令行 | `gh auth login` 一键授权 |

### 4A. HTTPS + Token

**先申请 Token**：

1. 打开 <https://github.com/settings/tokens> → **Generate new token (classic)**
2. Note 填 `qa-automation-kit`，Expiration 选 90 days
3. 勾选权限：`repo`（完整仓库读写）+ `workflow`（能改 CI 文件）
4. 生成后**立刻复制**（页面关掉就再也看不到了），先粘到记事本

**再推送**：

```bash
git branch -M main
git remote add origin https://github.com/<你的用户名>/qa-automation-kit.git
git push -u origin main
```

弹出登录框时：
- Username：你的 GitHub 用户名
- Password：**粘贴刚才的 Token**（不是账号密码）

第一次成功后 Windows 会记住凭据，以后不用再输。

### 4B. SSH

```bash
ssh-keygen -t ed25519 -C "你的GitHub邮箱"     # 一路回车
cat ~/.ssh/id_ed25519.pub                      # 复制输出的整行
```

打开 <https://github.com/settings/keys> → **New SSH key** → 粘贴 → Add SSH key。

```bash
ssh -T git@github.com                          # 出现 "Hi xxx! You've successfully authenticated" 即可
git branch -M main
git remote add origin git@github.com:<你的用户名>/qa-automation-kit.git
git push -u origin main
```

### 4C. GitHub CLI

```bash
winget install GitHub.cli      # 或 https://cli.github.com/
gh auth login                  # 选 GitHub.com -> HTTPS -> Login with a web browser
gh repo create qa-automation-kit --public --source=. --remote=origin --push
```

---

## 第 5 步：确认 CI 跑起来了

1. 打开仓库页面 → 顶部 **Actions** 标签
2. 应该看到一条名为 `QA Automation CI` 的运行记录，状态是黄色圆点转圈
3. 点进去 → 左侧 `Run pytest` → 展开各步骤看日志
4. 约 2–3 分钟变成**绿色对勾**

如果没有自动触发：

- 检查 `.github/workflows/ci.yml` 是否真的推上去了：仓库 → 文件列表里应能看到 `.github` 目录
- 检查 Actions 是否被禁用：**Settings → Actions → General → Allow all actions**

看到绿勾后，右侧会多出 `test-report` 这个 Artifact，可以下载 zip，里面有完整 Allure 报告。

---

## 第 6 步：开启 GitHub Pages，拿到在线报告链接

CI 里的 `publish-report` 任务会把报告推到 `gh-pages` 分支，但**需要你手动打开一次 Pages 开关**：

1. 仓库 → **Settings** → 左侧 **Pages**
2. **Source** 选 `Deploy from a branch`
3. **Branch** 选 `gh-pages`，目录选 `/ (root)`
4. 点 **Save**
5. 等 1–2 分钟，页面顶部会出现：`Your site is live at https://<用户名>.github.io/qa-automation-kit/`

**这个链接就是你的作品集入口**，可以直接写进简历、发给客户、贴在朋友圈。

> 注意：`gh-pages` 分支第一次由 CI 自动创建，所以要先等第 5 步的 CI 成功跑完一次，第 6 步才能选到该分支。

---

## 第 7 步：日常提交（以后重复这套）

```bash
git add .
git commit -m "test: 新增用户导出接口用例"
git push
```

push 之后 CI 自动重跑，报告自动更新。提交信息建议遵循：

| 前缀 | 场景 |
|---|---|
| `feat:` | 新增能力 |
| `test:` | 新增/修改用例 |
| `fix:` | 修复用例或框架缺陷 |
| `docs:` | 文档 |
| `chore:` | 依赖、配置、清理 |

---

## 第 8 步：把仓库变成"能看的作品"

代码传上去只是及格。再加三样，说服力完全不同：

1. **仓库 Description + Topics**
   Settings 页面顶部填描述；Topics 填：`pytest` `playwright` `test-automation` `allure` `python` `qa`
2. **README 顶部加 CI 徽章**（把用户名换成你的）：
   ```markdown
   ![CI](https://github.com/<用户名>/qa-automation-kit/actions/workflows/ci.yml/badge.svg)
   ![Allure](https://img.shields.io/badge/report-Allure-orange)
   ```
3. **在 README 第 8 节贴在线报告链接**，让访客一键点开看 31 条用例的详细结果。

---

## 常见报错处理

| 报错 | 原因 | 解决 |
|---|---|---|
| `无法将"git"项识别为 cmdlet…` | 系统 PATH 里没有 git，或改完 PATH 没重开终端 | 关掉终端重开；临时救急 `$env:Path += ';D:\tools\PortableGit\cmd'` |
| `remote: Repository not found` | 仓库名/用户名写错，或 Token 没 `repo` 权限 | 核对 `git remote -v`；重新生成带 `repo` 的 Token |
| `Authentication failed` | 密码处填了账号密码 | 必须用 Token |
| `Updates were rejected... fetch first` | 建仓库时勾了 README，产生了初始提交 | `git pull --rebase origin main` 后再 push |
| `src refspec main does not match any` | 还没有提交 | 先 `git add . && git commit -m "init"` |
| `RPC failed; HTTP 413 / curl 56` | 网络或大文件 | 确认 `.venv` 没被提交；`git config --global http.postBuffer 524288000` |
| `LF will be replaced by CRLF` | Windows 换行符警告 | 仅警告，不影响；可 `git config --global core.autocrlf true` |
| CI 红在 `playwright install` | 网络抖动 | 在 workflow 里重试一次（Re-run jobs） |
| CI 红在 `Run tests` | 真有问题 | 点开日志看具体哪条用例；本地 `pytest -m smoke` 复现 |
| Pages 打不开 404 | 分支选错或还没生成 | 确认选的是 `gh-pages`，且 CI 已成功一次 |

---

## 安全红线（务必遵守）

- **永远不要**把真实客户环境的地址、账号、密码提交到公开仓库
- 敏感信息放 `.env`（已在 `.gitignore` 中）或 GitHub Secrets
- 接私活时，客户代码放**私有仓库**，公开仓库只放框架本身
- Token 只申请必要的 scope，用完可随时在设置里撤销
