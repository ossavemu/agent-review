"""All limits live here, and only here."""

import os

MAX_UPLOAD_BYTES = 10 * 1024 * 1024      # rejected before the body is read
ALLOWED_TYPES = ("application/pdf",)
MAX_INPUT_CHARS = 40_000                  # per-request cost cap: text sent to the model
MAX_OUTPUT_TOKENS = 800                   # per-request cost cap: model output
LLM_TIMEOUT_SECONDS = 30
LLM_RETRIES = 2
LLM_ENDPOINT = os.environ.get("LLM_ENDPOINT", "https://openrouter.ai/api/v1/chat/completions")
LLM_MODEL = os.environ.get("LLM_MODEL", "anthropic/claude-haiku-5.5")
IDEMPOTENCY_CACHE_SIZE = 256
