import os
import pytest
from app import save_key, load_key, clear_key


def test_save_and_load_key():
    key = "sk-test-key-12345"
    save_key(key)
    loaded = load_key()
    assert loaded == key
    clear_key()
    assert load_key() is None


def test_clear_key():
    save_key("test-key")
    clear_key()
    assert load_key() is None
