import pytest
from harness.agent import Agent
from harness.llm_provider import MockProvider


def test_agent_max_rounds():
    mock = MockProvider()
    mock.set_response('{"action": "execute_shell", "command": "echo round"}', 1)
    mock.set_response('{"action": "execute_shell", "command": "echo round"}', 2)
    mock.set_response('{"action": "execute_shell", "command": "echo round"}', 3)
    mock.set_response('{"action": "execute_shell", "command": "echo round"}', 4)
    mock.set_response('{"action": "execute_shell", "command": "echo round"}', 5)
    agent = Agent(llm=mock)
    result = agent.run("do something")
    assert result["status"] == "stopped"
    assert result["rounds"] == 5


def test_guardrail_block():
    mock = MockProvider()
    mock.set_response('{"action": "execute_shell", "command": "rm -rf /"}', 1)
    mock.set_response('{"action": "done", "summary": "blocked"}', 2)
    agent = Agent(llm=mock)
    result = agent.run("delete root")
    assert result["status"] == "done"
    assert any("blocked" in str(m).lower() for m in result["messages"])


def test_agent_completes_task():
    mock = MockProvider()
    mock.set_response('{"action": "write_file", "path": "/tmp/test_agent.txt", "content": "hello"}', 1)
    mock.set_response('{"action": "done", "summary": "file written"}', 2)
    agent = Agent(llm=mock)
    result = agent.run("write a file")
    assert result["status"] == "done"
