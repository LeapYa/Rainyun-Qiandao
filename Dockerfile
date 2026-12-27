# Debian 13 (trixie) slim + 官方 chromium / chromium-driver，原生支持 amd64 与 arm64
# 相比 selenium/standalone-chrome 不带 Grid/JRE/VNC 等无关组件，压缩体积约 450MB（官方镜像约 1GB）
FROM debian:trixie-slim

ENV DEBIAN_FRONTEND=noninteractive \
    PYTHONUNBUFFERED=1 \
    DISPLAY=:99 \
    TZ=Asia/Shanghai \
    # 默认通过虚拟显示运行有头 Chromium
    CLEAN_BROWSER=true

# 换清华 apt 源（debian.sources 为 deb822 格式），安装 Chromium、驱动、Python 与 Xvfb
# procps 提供 pgrep/ps，供脚本清理僵尸进程及 compose 健康检查使用
RUN set -eux; \
    if [ -f /etc/apt/sources.list.d/debian.sources ]; then \
        sed -i 's|deb.debian.org|mirrors.tuna.tsinghua.edu.cn|g; s|security.debian.org|mirrors.tuna.tsinghua.edu.cn|g' \
            /etc/apt/sources.list.d/debian.sources; \
    fi; \
    apt-get update; \
    apt-get install -y --no-install-recommends \
        chromium chromium-driver \
        python3 python3-pip \
        xvfb xauth procps \
        fonts-wqy-zenhei tzdata ca-certificates; \
    rm -rf /var/lib/apt/lists/* /var/cache/apt/archives/*

# 设置工作目录
WORKDIR /app

# 复制 requirements 文件
COPY requirements.txt .

# 配置 pip 国内镜像源并安装依赖（Debian 12+ PEP 668 需 --break-system-packages）
RUN pip3 install --no-cache-dir --break-system-packages \
        -i https://pypi.tuna.tsinghua.edu.cn/simple \
        --trusted-host pypi.tuna.tsinghua.edu.cn \
        -r requirements.txt

# 复制应用代码
COPY . .

# 创建必要目录
RUN mkdir -p temp logs && \
    ln -snf /usr/share/zoneinfo/${TZ} /etc/localtime && \
    echo ${TZ} > /etc/timezone

# 自行启动 Xvfb 并等它就绪后运行应用
# 不用 xvfb-run：它靠 SIGUSR1 握手等 Xvfb 就绪，在本镜像里需要 init 进程转发信号，
# 否则容器会静默卡住、脚本永不执行
CMD ["sh", "-c", "Xvfb :99 -screen 0 1280x1024x24 -nolisten tcp & for i in $(seq 1 50); do [ -e /tmp/.X11-unix/X99 ] && break; sleep 0.2; done; exec python3 rainyun.py"]
