"""Runs before any test module: the tests never read the local .env and never hold a model or speech key, so they cannot spend money."""
import os

os.environ["PS_NO_DOTENV"] = "1"
for _k in ("LLM_PROVIDER", "GROQ_API_KEY", "ANTHROPIC_API_KEY", "BEDROCK_MODEL_ID", "AWS_BEARER_TOKEN_BEDROCK", "AWS_ACCESS_KEY_ID",
           "AWS_SECRET_ACCESS_KEY", "SARVAM_API_KEY", "WISPR_API_KEY", "TELEGRAM_BOT_TOKEN"):
    os.environ.pop(_k, None)
