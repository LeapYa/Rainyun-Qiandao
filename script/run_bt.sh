#!/bin/bash
# 宝塔面板计划任务包装脚本
# 用法：直接在宝塔计划任务中执行此脚本 bash /path/to/script/run_bt.sh

# 获取脚本所在目录的上一级目录（项目根目录）
SCRIPT_DIR="$( cd "$( dirname "${BASH_SOURCE[0]}" )" && pwd )"
PROJECT_DIR="$(dirname "$SCRIPT_DIR")"

cd "$PROJECT_DIR" || exit 1

# 加载环境变量
if [ -f .env ]; then
    # 单独读取账号备注，保留备注中的空格和分隔符。
    bt_label_assignment=$(grep '^RAINYUN_ACCOUNT_LABELS=' .env | tail -n 1)
    if [ -n "$bt_label_assignment" ]; then
        bt_account_labels=${bt_label_assignment#*=}
        bt_account_labels=${bt_account_labels%$'\r'}
        case "$bt_account_labels" in
            \"*\"|\'*\') bt_account_labels=${bt_account_labels:1:-1} ;;
        esac
        export RAINYUN_ACCOUNT_LABELS="$bt_account_labels"
    fi

    bt_env_assignments=$(grep -vE '^(#|RAINYUN_ACCOUNT_LABELS=)' .env | xargs)
    if [ -n "$bt_env_assignments" ]; then
        export $bt_env_assignments
    fi
fi

# 强制设置运行模式为单次运行（交由宝塔计划任务调度）
export RUN_MODE="once"

# 检查是否存在虚拟环境
if [ -d "venv" ]; then
    source venv/bin/activate
    PYTHON_CMD="venv/bin/python3"
elif [ -d ".venv" ]; then
    source .venv/bin/activate
    PYTHON_CMD=".venv/bin/python3"
else
    # 尝试使用系统 python3
    if command -v python3 &> /dev/null; then
        PYTHON_CMD="python3"
    else
        PYTHON_CMD="python"
    fi
fi

echo "当前时间: $(date)"
echo "项目目录: $PROJECT_DIR"
echo "使用 Python: $PYTHON_CMD"

# 运行签到脚本
# 使用 -u 参数禁用缓冲，确保日志实时输出
# CLEAN_BROWSER 默认开启有头浏览器：无 DISPLAY 时自动用 xvfb-run 提供虚拟显示
if [ -z "$DISPLAY" ] && command -v xvfb-run > /dev/null 2>&1; then
    echo "未检测到 DISPLAY，使用 xvfb-run 启动虚拟显示运行"
    xvfb-run -a -s "-screen 0 1280x1024x24" "$PYTHON_CMD" -u rainyun.py
else
    if [ -z "$DISPLAY" ]; then
        echo "警告：未检测到 DISPLAY 且未安装 xvfb，有头浏览器可能无法启动（可执行 sudo apt-get install -y xvfb 安装）"
    fi
    "$PYTHON_CMD" -u rainyun.py
fi

echo "执行结束"
