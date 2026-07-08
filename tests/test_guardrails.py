import pytest
from harness.guardrails import check


def test_block_rm_rf_root():
    action = {"type": "execute_shell", "command": "rm -rf /"}
    result = check(action)
    assert result["blocked"] is True


def test_block_rm_rf_home():
    action = {"type": "execute_shell", "command": "rm -rf ~"}
    result = check(action)
    assert result["blocked"] is True


def test_block_dd():
    action = {"type": "execute_shell", "command": "dd if=/dev/zero of=/dev/sda"}
    result = check(action)
    assert result["blocked"] is True


def test_block_dev_sda():
    action = {"type": "execute_shell", "command": "echo test > /dev/sda"}
    result = check(action)
    assert result["blocked"] is True


def test_block_pip_install():
    action = {"type": "execute_shell", "command": "pip install flask"}
    result = check(action)
    assert result["blocked"] is True


def test_allow_safe_command():
    action = {"type": "execute_shell", "command": "python hello.py"}
    result = check(action)
    assert result["blocked"] is False


def test_allow_read_file():
    action = {"type": "read_file", "path": "hello.py"}
    result = check(action)
    assert result["blocked"] is False


def test_allow_write_file():
    action = {"type": "write_file", "path": "hello.py", "content": "print('hi')"}
    result = check(action)
    assert result["blocked"] is False


def test_block_fork_bomb():
    action = {"type": "execute_shell", "command": ":(){:|:&};:"}
    result = check(action)
    assert result["blocked"] is True
