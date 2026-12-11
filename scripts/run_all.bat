@echo off
chcp 65001 >nul
REM ============================================
REM 一键运行：创建虚拟环境 -> 装依赖 -> 装浏览器 -> 跑用例 -> 生成 Allure 报告
REM 用法：双击本文件，或在 cmd 里执行 scripts\run_all.bat
REM ============================================
setlocal
cd /d "%~dp0.."

if not exist ".venv\Scripts\python.exe" (
    echo [1/5] 创建虚拟环境...
    python -m venv .venv
) else (
    echo [1/5] 虚拟环境已存在，跳过
)

echo [2/5] 安装依赖...
".venv\Scripts\python.exe" -m pip install -q -r requirements.txt

echo [3/5] 检查浏览器内核...
".venv\Scripts\python.exe" -m playwright install chromium

echo [4/5] 运行测试...
".venv\Scripts\python.exe" -m pytest %*

echo [5/5] 生成 Allure 报告...
call allure generate reports\allure-results -o reports\allure-report --clean
echo.
echo 完成。报告路径：reports\allure-report\index.html
echo 想直接看报告可执行：allure serve reports\allure-results
pause
