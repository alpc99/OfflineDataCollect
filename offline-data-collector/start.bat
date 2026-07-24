@echo off
chcp 65001 >nul 2>&1
REM ============================================================
REM 离线数据采集软件 - Windows 启动脚本
REM 适配: amd64+Windows
REM
REM 完全离线运行 — 无需联网、不执行任何 pip 操作。
REM 依赖已预置在 libs/ 目录中，只需系统安装 Python 3.8+。
REM ============================================================

setlocal enabledelayedexpansion

set "SCRIPT_DIR=%~dp0"
cd /d "%SCRIPT_DIR%"

echo.
echo ============================================
echo   离线数据采集软件 - 启动中...
echo ============================================
echo.

REM --------------------------------------------------
REM 1. 检测 Python
REM --------------------------------------------------
set PYTHON=
for %%c in (python3 python) do (
    where %%c >nul 2>nul
    if !ERRORLEVEL! EQU 0 (
        if "!PYTHON!"=="" set PYTHON=%%c
    )
)

if "%PYTHON%"=="" (
    echo [错误] 未找到 Python 3.8+
    echo.
    echo   请预先安装 Python 3.8 或更高版本：
    echo   下载地址: https://www.python.org/downloads/
    echo   安装时请勾选 "Add Python to PATH"
    echo.
    echo   安装完成后重新运行本脚本。
    pause
    exit /b 1
)

echo [信息] 检测到 Python
%PYTHON% --version

REM 检查版本 >= 3.8
%PYTHON% -c "import sys; sys.exit(0 if sys.version_info >= (3,8) else 1)" >nul 2>&1
if %ERRORLEVEL% NEQ 0 (
    echo [错误] Python 版本过低，需要 3.8+
    pause
    exit /b 1
)

REM --------------------------------------------------
REM 2. 检查捆绑依赖
REM --------------------------------------------------
if not exist "libs\" (
    echo [错误] 未找到预置依赖目录 libs\
    echo.
    echo   本软件采用离线捆绑方式分发，libs\ 目录包含所有 Python 依赖。
    echo.
    echo   解决方案：
    echo     1. 在一台联网的同架构机器上运行 bundle_deps.cmd 生成 libs\
    echo     2. 将整个项目目录（含 libs\）拷贝到此离线机器
    pause
    exit /b 1
)

echo [信息] 检查预置依赖...

set MISSING=
for %%p in (flask openpyxl xlrd flask_cors) do (
    if not exist "libs\%%p\" (
        set "MISSING=!MISSING! %%p"
    )
)

if not "!MISSING!"=="" (
    echo [错误] libs\ 中缺少依赖:!MISSING!
    echo   请在联网的同架构机器上运行 bundle_deps.cmd 生成 libs\
    pause
    exit /b 1
)
echo [完成] 依赖检查通过

REM --------------------------------------------------
REM 3. 启动服务 (完全离线)
REM --------------------------------------------------
echo.
echo ╔══════════════════════════════════════════════╗
echo ║       离线数据采集软件  v1.0.0               ║
echo ║       Offline Data Collector                ║
echo ╠══════════════════════════════════════════════╣
echo ║  访问地址: http://127.0.0.1:8765            ║
echo ║  按 Ctrl+C 停止服务                          ║
echo ║  运行模式: 完全离线                          ║
echo ╚══════════════════════════════════════════════╝
echo.

%PYTHON% app.py --host 127.0.0.1 --port 8765

endlocal
pause
