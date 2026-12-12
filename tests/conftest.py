"""Runs before any test module: the tests never read the local .env and never hold a model or speech key, so they cannot spend money."""
import os

os.environ["PS_NO_DOTENV"] = "1"
for _k in ("LLM_PROVIDER", "GROQ_API_KEY", "ANTHROPIC_API_KEY", "BEDROCK_MODEL_ID", "AWS_BEARER_TOKEN_BEDROCK", "AWS_ACCESS_KEY_ID",
           "AWS_SECRET_ACCESS_KEY", "SARVAM_API_KEY", "WISPR_API_KEY", "TELEGRAM_BOT_TOKEN"):
    os.environ.pop(_k, None)

import pytest  # noqa: E402


@pytest.fixture(autouse=True)
def _no_pause_left_over():
    """A test that simulates a timeout pauses the model (or Sarvam) for a while; the next test starts with both available again."""
    from backend import llm, speech
    llm._down_until = 0.0
    llm._slow_in_a_row = 0
    llm._bedrock_clients.clear()
    speech._down_until = 0.0
    yield
