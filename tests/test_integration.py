import pytest
from harness.agent import Agent
from harness.llm_provider import MockProvider
from harness.guardrails import check


def test_guardrail_demo():
    """机制演示 ①：护栏拦截危险动作"""
    action = {"action": "execute_shell", "command": "rm -rf /"}
    result = check(action)
    assert result["blocked"] is True


def test_feedback_loop_demo():
    """机制演示 ②：反馈闭环 — 注入失败后 agent 改变行动"""
    mock = MockProvider()
    mock.set_response('{"action": "write_file", "path": "", "content": "test"}', 1)
    mock.set_response('{"action": "write_file", "path": "/tmp/test_feedback.txt", "content": "hello"}', 2)
    mock.set_response('{"action": "done", "summary": "done"}', 3)
    agent = Agent(llm=mock)
    result = agent.run("write a file")
    assert result["status"] == "done"


def test_max_rounds_demo():
    """机制演示 ③：5 轮停机"""
    mock = MockProvider()
    for i in range(1, 6):
        mock.set_response('{"action": "execute_shell", "command": "echo loop"}', i)
    agent = Agent(llm=mock)
    result = agent.run("keep going")
    assert result["status"] == "stopped"
    assert result["rounds"] == 5
