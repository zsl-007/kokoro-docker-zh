import pytest
from app.ws.buffer import TextBuffer

def test_buffer_emits_and_retains_remainder():
    buffer = TextBuffer(48, 100)
    assert buffer.append("第一句。第二句") == ["第一句。"]
    assert buffer.flush() == ["第二句"]

def test_buffer_limit():
    buffer = TextBuffer(48, 3)
    with pytest.raises(ValueError):
        buffer.append("abcd")
