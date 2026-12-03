"""Guard against committing secrets: scans every file git tracks or would add."""
import re
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

# Key formats of the providers this project may use, plus generic private keys.
PATTERNS = [
    r"AIza[0-9A-Za-z_\-]{30,}",  # Google / Gemini
    r"gsk_[0-9A-Za-z]{20,}",  # Groq
    r"sk-[0-9A-Za-z_\-]{20,}",  # OpenAI-style
    r"gh[pousr]_[0-9A-Za-z]{30,}",  # GitHub
    r"AKIA[0-9A-Z]{16}",  # AWS
    r"-----BEGIN [A-Z ]*PRIVATE KEY-----",
    r"^[ \t]*[A-Z_]*(API_KEY|TOKEN|SECRET|PASSWORD)[ \t]*=[ \t]*\S+",  # filled-in .env-style line
]


def _files():
    out = subprocess.run(
        ["git", "ls-files", "--cached", "--others", "--exclude-standard"],
        cwd=ROOT, capture_output=True, text=True, check=True,
    ).stdout
    return [ROOT / f for f in out.splitlines() if (ROOT / f).is_file()]


def test_no_env_file_tracked():
    assert not any(f.name == ".env" for f in _files())


def test_no_secrets_in_repo():
    rx = re.compile("|".join(PATTERNS), re.MULTILINE)
    hits = []
    for f in _files():
        try:
            text = f.read_text(encoding="utf-8")
        except (UnicodeDecodeError, OSError):
            continue
        hits += [f"{f.relative_to(ROOT)}: {m.group(0)[:12]}..." for m in rx.finditer(text)]
    assert not hits, hits


def test_patterns_catch_a_fake_key():
    rx = re.compile("|".join(PATTERNS), re.MULTILINE)
    assert rx.search("GEMINI_API_KEY=abc123")
    assert not rx.search("GEMINI_API_KEY=")
