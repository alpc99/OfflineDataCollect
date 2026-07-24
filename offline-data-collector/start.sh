#!/bin/bash
# ============================================================
# 离线数据采集软件 - Linux 启动脚本
# 适配: ARM64+Linux / amd64+Linux
#
# 完全离线运行 — 无需联网、不执行任何 apt/pip 操作。
# 依赖已预置在 libs/ 目录中，只需系统安装 Python 3.8+。
# ============================================================

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$SCRIPT_DIR"

RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
CYAN='\033[0;36m'
NC='\033[0m'

info()  { echo -e "${CYAN}[信息]${NC} $1"; }
warn()  { echo -e "${YELLOW}[警告]${NC} $1"; }
error() { echo -e "${RED}[错误]${NC} $1"; }
ok()    { echo -e "${GREEN}[完成]${NC} $1"; }

echo ""
echo "============================================"
echo "  离线数据采集软件 - 启动中..."
echo "============================================"
echo ""

# --------------------------------------------------
# 1. 检测 Python (仅使用系统已安装的，不联网安装)
# --------------------------------------------------
PYTHON=""
for cmd in python3 python; do
    if command -v $cmd &>/dev/null; then
        PYTHON=$cmd
        break
    fi
done

if [ -z "$PYTHON" ]; then
    error "未找到 Python 3.8+"
    echo ""
    echo "  请预先安装 Python 3.8 或更高版本："
    echo "    Ubuntu/Debian: sudo apt install python3"
    echo "    CentOS/RHEL:   sudo yum install python3"
    echo "    openEuler/麒麟: sudo dnf install python3"
    echo ""
    echo "  然后重新运行本脚本。"
    exit 1
fi

PY_VER=$($PYTHON --version 2>&1)
info "检测到 $PY_VER"

# 用 Python 自身检查版本号
$PYTHON -c "import sys; sys.exit(0 if sys.version_info >= (3,8) else 1)" 2>/dev/null
if [ $? -ne 0 ]; then
    error "Python 版本过低 (需要 3.8+)"
    exit 1
fi

# --------------------------------------------------
# 2. 检查捆绑依赖
# --------------------------------------------------
LIBS_DIR="$SCRIPT_DIR/libs"
if [ ! -d "$LIBS_DIR" ]; then
    error "未找到预置依赖目录 libs/"
    echo ""
    echo "  本软件采用离线捆绑方式分发，libs/ 目录包含所有 Python 依赖。"
    echo ""
    echo "  解决方案："
    echo "    1. 在一台联网的同架构机器上运行 bundle_deps.sh 生成 libs/"
    echo "    2. 将整个项目目录（含 libs/）拷贝到此离线机器"
    exit 1
fi

info "检查预置依赖... $LIBS_DIR"

# 验证关键依赖是否存在
MISSING=""
for pkg in flask openpyxl xlrd flask_cors; do
    if [ ! -d "$LIBS_DIR/$pkg" ]; then
        MISSING="$MISSING $pkg"
    fi
done

if [ -n "$MISSING" ]; then
    error "libs/ 中缺少以下依赖:$MISSING"
    echo ""
    echo "  请在一台联网的同架构机器上运行: bash bundle_deps.sh"
    exit 1
fi
ok "依赖检查通过"

# --------------------------------------------------
# 3. 检查端口占用
# --------------------------------------------------
PORT=8765
if command -v ss &>/dev/null; then
    if ss -tlnp | grep -q ":$PORT "; then
        warn "端口 $PORT 已被占用，正在尝试释放..."
    fi
elif command -v netstat &>/dev/null; then
    if netstat -tlnp 2>/dev/null | grep -q ":$PORT "; then
        warn "端口 $PORT 已被占用，正在尝试释放..."
    fi
fi

# --------------------------------------------------
# 4. 启动服务 (完全离线)
# --------------------------------------------------
echo ""
echo "╔══════════════════════════════════════════════╗"
echo "║       离线数据采集软件  v1.0.0               ║"
echo "║       Offline Data Collector                ║"
echo "╠══════════════════════════════════════════════╣"
echo "║  访问地址: http://127.0.0.1:8765            ║"
echo "║  按 Ctrl+C 停止服务                          ║"
echo "║  运行模式: 完全离线                          ║"
echo "╚══════════════════════════════════════════════╝"
echo ""

cd "$SCRIPT_DIR"
exec $PYTHON app.py --host 127.0.0.1 --port $PORT
