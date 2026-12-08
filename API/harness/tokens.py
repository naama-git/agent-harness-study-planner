"""ספירת טוקנים: מסכם את usage מכל קריאה למודל בתור הנוכחי."""
from shared.log import make_logger

log = make_logger("API/harness/tokens.py")


class TurnUsage:
    def __init__(self):
        self.input_tokens = 0
        self.cache_read_tokens = 0
        self.cache_write_tokens = 0
        self.output_tokens = 0
        self.model_calls = 0
        self.last_prompt_size = 0  # גודל הפרומפט בקריאה האחרונה - משמש את compaction

    def add(self, usage) -> None:
        read = usage.cache_read_input_tokens or 0
        write = usage.cache_creation_input_tokens or 0
        self.input_tokens += usage.input_tokens
        self.cache_read_tokens += read
        self.cache_write_tokens += write
        self.output_tokens += usage.output_tokens
        self.model_calls += 1
        self.last_prompt_size = usage.input_tokens + read + write
        log(f"call #{self.model_calls}: in={usage.input_tokens} cache_read={read} "
            f"cache_write={write} out={usage.output_tokens}")

    def as_dict(self) -> dict:
        return {"input_tokens": self.input_tokens, "cache_read_tokens": self.cache_read_tokens,
                "cache_write_tokens": self.cache_write_tokens, "output_tokens": self.output_tokens,
                "model_calls": self.model_calls}
