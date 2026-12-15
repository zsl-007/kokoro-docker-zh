from app.utils.text import split_ready, flush_buffer

class TextBuffer:
    def __init__(self, comma_threshold: int, max_length: int):
        self.value = ""
        self.comma_threshold = comma_threshold
        self.max_length = max_length

    def append(self, text: str):
        if len(self.value) + len(text) > self.max_length:
            raise ValueError(f"Session text limit ({self.max_length}) exceeded")
        self.value += text
        ready, self.value = split_ready(self.value, self.comma_threshold)
        return ready

    def flush(self):
        ready = flush_buffer(self.value)
        self.value = ""
        return ready

    def clear(self):
        self.value = ""
