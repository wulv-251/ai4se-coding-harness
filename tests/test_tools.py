import os
import tempfile
import pytest
from harness.tools.file_ops import read_file, write_file
from harness.tools.shell import execute_shell


def test_write_and_read_file():
    with tempfile.TemporaryDirectory() as d:
        path = os.path.join(d, "test.txt")
        result = write_file(path, "hello")
        assert result["success"] is True
        result = read_file(path)
        assert result["success"] is True
        assert result["content"] == "hello"


def test_read_nonexistent_file():
    result = read_file("/nonexistent/file.txt")
    assert result["success"] is False
    assert "error" in result


def test_execute_shell_success():
    result = execute_shell("echo hello")
    assert result["success"] is True
    assert "hello" in result["stdout"]


def test_execute_shell_failure():
    result = execute_shell("exit 1")
    assert result["success"] is False
    assert result["exit_code"] == 1
