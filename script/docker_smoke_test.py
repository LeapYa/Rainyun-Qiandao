"""Docker 镜像冒烟测试：不连雨云、不需要账号，在 Xvfb 下用 Selenium 打开页面验证浏览器与依赖可用。

用法：
    docker run --rm rainyun sh -c 'Xvfb :99 -screen 0 1280x1024x24 -nolisten tcp & sleep 1; python3 script/docker_smoke_test.py'

QEMU 模拟 arm64 时多进程 renderer 易崩，可设置 SMOKE_SINGLE_PROCESS=1 加 --single-process 验证。
"""
import os
import platform
import subprocess

import cv2
import numpy
import selenium
from selenium import webdriver
from selenium.webdriver.chrome.service import Service


def find_binary(candidates):
    for path in candidates:
        if os.path.exists(path):
            return path
    return None


def main():
    print("arch:", platform.machine(), flush=True)
    browser_bin = os.environ.get("CHROME_BIN") or find_binary([
        "/usr/bin/google-chrome",
        "/usr/bin/chromium",
        "/usr/bin/chromium-browser",
    ])
    driver_bin = os.environ.get("CHROMEDRIVER_BIN") or find_binary([
        "/usr/bin/chromedriver",
        "/usr/local/bin/chromedriver",
    ])
    assert browser_bin, "未找到浏览器二进制（google-chrome / chromium）"
    assert driver_bin, "未找到 chromedriver"

    print(subprocess.check_output([browser_bin, "--version"], text=True).strip(), flush=True)
    print(subprocess.check_output([driver_bin, "--version"], text=True).strip(), flush=True)
    print(f"cv2 {cv2.__version__} numpy {numpy.__version__} selenium {selenium.__version__}", flush=True)

    options = webdriver.ChromeOptions()
    options.binary_location = browser_bin
    options.add_argument("--no-sandbox")
    options.add_argument("--disable-dev-shm-usage")
    options.add_argument("--disable-gpu")
    if os.environ.get("SMOKE_SINGLE_PROCESS") == "1":
        options.add_argument("--single-process")
        options.add_argument("--no-zygote")

    driver = webdriver.Chrome(service=Service(driver_bin), options=options)
    try:
        driver.get("about:blank")
        ua = driver.execute_script("return navigator.userAgent")
        print("browser:", browser_bin, flush=True)
        print("ua:", ua, flush=True)
    finally:
        driver.quit()

    print("smoke test OK", flush=True)


if __name__ == "__main__":
    main()
