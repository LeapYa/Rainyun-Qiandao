#!/usr/bin/env python3
"""checkin_state 自测：四场景 + workflow 跳过判断。python3 script/test_checkin_state.py"""
import os
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from checkin_state import (  # noqa: E402
    account_key, decide_exit_code, is_retryable_failure, load_state,
    pending_usernames, save_state, should_skip, today_str,
    update_state_with_results,
)

A, B = "alice@example.com", "bob@example.com"
OK = {"status": True, "msg": "签到成功", "points": 500}
SKIP = {"status": True, "msg": "今日已签到，跳过（状态文件）", "points": 0, "skipped": True}
TIMEOUT = {"status": False, "msg": "登录超时（30秒内无跳转且无错误提示），请检查网络或账号密码", "points": 0}
BAD_PWD = {"status": False, "msg": "账号或密码错误（密码错误），请检查环境变量/GitHub Secrets 中的 RAINYUN_USERNAME / RAINYUN_PASSWORD", "points": 0}


def check(name, cond):
    print(f"{'PASS' if cond else 'FAIL'} {name}")
    assert cond, name


with tempfile.TemporaryDirectory() as d:
    path = os.path.join(d, "temp", "checkin-state.json")

    # 场景1 全部成功：exit0，状态含两账号，后续定时整批 skip，手动永不 skip
    state = update_state_with_results(load_state(path), [A, B], [OK, OK])
    save_state(state, path)
    code, warn = decide_exit_code([OK, OK])
    check("1 全部成功 exit0 无warning", code == 0 and warn is None)
    check("1 状态含两账号哈希", set(load_state(path)["completed"]) == {account_key(A), account_key(B)})
    check("1 定时全部完成 skip", should_skip([A, B], load_state(path), "schedule"))
    check("1 push全部完成 skip", should_skip([A, B], load_state(path), "push"))
    check("1 手动永不skip", not should_skip([A, B], load_state(path), "workflow_dispatch"))
    check("1 IGNORE永不skip", not should_skip([A, B], load_state(path), "schedule", ignore_state=True))

    # 场景2 临时失败 A成 B超时：exit1，状态只记A，下次定时只跑B
    state = update_state_with_results({"date": today_str(), "completed": []}, [A, B], [OK, TIMEOUT])
    code, _ = decide_exit_code([OK, TIMEOUT])
    check("2 A成B超时 exit1", code == 1)
    check("2 超时可重试", is_retryable_failure(TIMEOUT))
    check("2 状态只记A", state["completed"] == [account_key(A)])
    check("2 下次只跑B", pending_usernames([A, B], state) == [B])
    check("2 部分完成不skip", not should_skip([A, B], state, "schedule"))
    # 下次 B 成功（A 跳过成功结果）-> exit0
    code, _ = decide_exit_code([SKIP, OK])
    check("2 补跑成功 exit0", code == 0)

    # 场景3 永久失败 B密码错：不可重试，exit0+warning，状态记A
    state = update_state_with_results({"date": today_str(), "completed": []}, [A, B], [OK, BAD_PWD])
    code, warn = decide_exit_code([OK, BAD_PWD])
    check("3 密码错不可重试", not is_retryable_failure(BAD_PWD))
    check("3 只剩不可重试 exit0+warning", code == 0 and bool(warn))
    check("3 状态记A不记B", state["completed"] == [account_key(A)])

    # 场景4 全部失败：无成功 exit1（哪怕全是凭据错也标红）
    check("4 全超时 exit1", decide_exit_code([TIMEOUT, TIMEOUT])[0] == 1)
    check("4 全密码错 exit1", decide_exit_code([BAD_PWD, BAD_PWD])[0] == 1)
    state = update_state_with_results({"date": today_str(), "completed": []}, [A, B], [TIMEOUT, BAD_PWD])
    check("4 状态为空", state["completed"] == [])

    # 过期/损坏状态视为今日未完成
    save_state({"date": "2000-01-01", "completed": [account_key(A)]}, path)
    check("过期状态不skip", not should_skip([A, B], load_state(path), "schedule"))

print("ALL PASS")
