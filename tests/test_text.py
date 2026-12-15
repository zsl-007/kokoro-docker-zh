from app.utils.text import split_ready, flush_buffer

def test_hard_punctuation_splits():
    ready, rest = split_ready("你好！下一句？未完成", 48)
    assert ready == ["你好！", "下一句？"]
    assert rest == "未完成"

def test_comma_splits_after_threshold():
    ready, rest = split_ready("abcdefghij,klmnopqrst", 8)
    assert ready == ["abcdefghij,"]
    assert rest == "klmnopqrst"

def test_flush_returns_remainder():
    assert flush_buffer("  hello  ") == ["hello"]
    assert flush_buffer("  ") == []
