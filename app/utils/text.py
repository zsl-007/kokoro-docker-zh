HARD_BOUNDARIES = set("。！？!?\n")
SOFT_BOUNDARIES = set("，,、；;：:")

def split_ready(buffer: str, comma_threshold: int = 48):
    output, start = [], 0
    for i, char in enumerate(buffer):
        if char in HARD_BOUNDARIES:
            part = buffer[start:i + 1].strip()
            if part:
                output.append(part)
            start = i + 1
        elif char in SOFT_BOUNDARIES and len(buffer[start:i + 1].strip()) >= comma_threshold:
            part = buffer[start:i + 1].strip()
            if part:
                output.append(part)
            start = i + 1
    return output, buffer[start:]

def flush_buffer(buffer: str):
    value = buffer.strip()
    return [value] if value else []
