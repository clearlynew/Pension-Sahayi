"""The hackathon rule: .env.example must list EVERY environment variable the app reads, and the app must start with none of them set."""
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
# names the platform, libraries or tests set, not the app's own settings
IGNORE = {"PATH", "HOME", "PYTHONUNBUFFERED", "PS_NO_DOTENV"}      # the last: set by tests/conftest.py only


def code_vars() -> set[str]:
    found: set[str] = set()
    for f in (ROOT / "backend").glob("*.py"):
        src = f.read_text(encoding="utf8")
        found |= set(re.findall(r"""environ(?:\.get)?\(?\[?\s*["']([A-Z][A-Z0-9_]{2,})["']""", src))
        found |= set(re.findall(r"""_env_int\(\s*["']([A-Z][A-Z0-9_]{2,})["']""", src))
        found |= set(re.findall(r"""getenv\(\s*["']([A-Z][A-Z0-9_]{2,})["']""", src))
    return found - IGNORE


def test_every_variable_the_code_reads_is_listed_in_env_example():
    example = (ROOT / ".env.example").read_text(encoding="utf8")
    listed = set(re.findall(r"^#?\s*([A-Z][A-Z0-9_]{2,})=", example, re.M))
    assert code_vars() - listed == set(), "add these to .env.example"


def test_env_example_holds_no_real_secret_and_every_key_is_blank():
    for line in (ROOT / ".env.example").read_text(encoding="utf8").splitlines():
        m = re.match(r"^([A-Z_]*(?:KEY|SECRET|TOKEN))=(.*)$", line)
        if m:
            assert m.group(2).strip() == "", line


def test_compose_passes_the_settings_through_and_needs_no_env_file():
    compose = (ROOT / "docker-compose.yml").read_text(encoding="utf8")
    for name in code_vars() - {"PS_DB", "PS_VOICES_DIR"}:           # these two are paths inside the container; the image sets them
        assert re.search(rf"^\s+{name}:", compose, re.M), name
    assert "env_file" not in compose                                # the app starts without a .env file
    assert not re.findall(r"\$\{[A-Z_]+\}", compose), "every ${VAR} needs a default so compose starts with nothing set"
