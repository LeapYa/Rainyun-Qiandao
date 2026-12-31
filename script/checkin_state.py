#!/usr/bin/env python3
"""按账号记录每日签到状态，供 rainyun.py 与 GitHub Actions workflow 共用。

状态文件 temp/checkin-state.json:
    {"date": "2026-12-31", "completed": ["<sha256(username)[:16]>", ...]}

只存账号名的哈希前缀，不存明文账号。纯标准库，无第三方依赖，
workflow 在安装 Chrome/依赖之前即可用系统 python3 调用本模块判断是否跳过。

退出码规则（decide_exit_code）:
    - 无任何账号成功            -> 1
    - 存在可重试失败（超时/代理/网络等临时问题）-> 1，下次定时触发重试未完成账号
    - 只剩不可重试失败（账号/密码错误等凭据类）-> 0 并输出 warning，
      避免凭据写错时每天两次定时运行都标红；已成功账号写入状态文件，
      当天后续定时运行只剩不可重试账号时由 workflow 直接 skip。
"""
import hashlib
import json
import os
import sys
from datetime import datetime
from zoneinfo import ZoneInfo

STATE_PATH = os.path.join("temp", "checkin-state.json")

# 凭据类失败关键词：重试也不会成功，判为不可重试。
# 与 rainyun.py 登录失败提示文案对应（账号或密码错误 / 未配置账号密码）。
NON_RETRYABLE_KEYWORDS = (
    "账号或密码错误",
    "密码错误",
    "账号不存在",
    "用户名或密码",
    "未配置雨云账号密码",
)


def account_key(username):
    """账号标识：sha256 前 16 位，避免状态文件/缓存里出现明文账号。"""
    return hashlib.sha256(username.strip().encode("utf-8")).hexdigest()[:16]


def today_str():
    tz_name = os.getenv("TZ", "Asia/Shanghai") or "Asia/Shanghai"
    try:
        tz = ZoneInfo(tz_name)
    except Exception:
        tz = ZoneInfo("Asia/Shanghai")
    return datetime.now(tz).strftime("%Y-%m-%d")


def load_state(path=STATE_PATH):
    """读取状态文件；不存在/损坏/非今日一律返回空的今日状态。"""
    state = {"date": today_str(), "completed": []}
    try:
        with open(path, encoding="utf-8") as f:
            data = json.load(f)
    except (OSError, ValueError):
        return state
    if isinstance(data, dict) and data.get("date") == state["date"]:
        completed = data.get("completed") or []
        state["completed"] = [k for k in completed if isinstance(k, str)]
    return state


def save_state(state, path=STATE_PATH):
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(state, f, ensure_ascii=False, indent=2)
    os.replace(tmp, path)


def parse_usernames(raw):
    return [u.strip() for u in (raw or "").split("|") if u.strip()]


def pending_usernames(usernames, state):
    """今日尚未完成的账号（保持配置顺序）。"""
    done = set(state.get("completed") or [])
    return [u for u in usernames if account_key(u) not in done]


def should_skip(usernames, state, event_name="", ignore_state=False):
    """workflow 是否整批跳过。

    - workflow_dispatch（手动触发）永不跳过；
    - IGNORE_CHECKIN_STATE=true 永不跳过；
    - 定时/push：全部账号今日已完成才跳过，部分完成必须继续跑未完成账号。
    """
    if ignore_state or event_name == "workflow_dispatch":
        return False
    if not usernames:
        return False
    return not pending_usernames(usernames, state)


def is_retryable_failure(result):
    """失败是否值得下次定时运行重试。凭据类失败不可重试，其余（超时/代理/网络/异常）可重试。"""
    if not result or result.get("status"):
        return False
    if result.get("retryable") is not None:
        return bool(result["retryable"])
    msg = str(result.get("msg") or "")
    return not any(kw in msg for kw in NON_RETRYABLE_KEYWORDS)


def decide_exit_code(results):
    """results: 每账号结果 dict 列表（含跳过成功）。返回 (exit_code, warning_or_None)。"""
    successes = [r for r in results if r and r.get("status")]
    failures = [r for r in results if not r or not r.get("status")]
    if not successes:
        return 1, None
    if any(is_retryable_failure(r) for r in failures):
        return 1, None
    if failures:
        msgs = "; ".join(str(r.get("msg") or "未知失败") for r in failures if r)
        return 0, f"部分账号不可重试失败（凭据类），本次不标红，请检查配置: {msgs}"
    return 0, None


def update_state_with_results(state, usernames, results):
    """把成功账号（含今日已签到跳过）并入状态，返回新状态。"""
    done = set(state.get("completed") or [])
    for username, result in zip(usernames, results):
        if result and result.get("status"):
            done.add(account_key(username))
    return {"date": today_str(), "completed": sorted(done)}


def _cli_check():
    """workflow 用：判断本次是否整批跳过，写 GITHUB_OUTPUT skip=true/false。"""
    usernames = parse_usernames(os.getenv("RAINYUN_USERNAME", ""))
    event_name = os.getenv("GITHUB_EVENT_NAME", "")
    ignore = os.getenv("IGNORE_CHECKIN_STATE", "").lower() == "true"
    state = load_state()
    skip = should_skip(usernames, state, event_name, ignore)
    pending = pending_usernames(usernames, state)
    print(f"今日已完成 {len(usernames) - len(pending)}/{len(usernames)} 个账号，"
          f"事件={event_name or '本地'}，ignore_state={ignore}，skip={str(skip).lower()}")
    output = os.getenv("GITHUB_OUTPUT")
    if output:
        with open(output, "a", encoding="utf-8") as f:
            f.write(f"skip={'true' if skip else 'false'}\n")
    return 0


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "check":
        sys.exit(_cli_check())
    print(__doc__)
