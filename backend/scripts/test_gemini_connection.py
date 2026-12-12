"""Opt-in live Gemini connectivity diagnostic.

This script is never imported by the application or the normal test suite. It
makes at most ONE live request, and only when explicitly enabled with ``--live``
or ``RUN_GEMINI_LIVE_TEST=true``. It never prints the API key or prompt content.

Usage (from the repository root):

    python backend/scripts/test_gemini_connection.py --live

Exit codes:
    0  request succeeded, or no request was made (opt-in disabled/no key)
    1  the live request failed or returned an unexpected payload
"""

from __future__ import annotations

import argparse
import asyncio
import os
import sys
from pathlib import Path

_BACKEND_ROOT = Path(__file__).resolve().parents[1]
if str(_BACKEND_ROOT) not in sys.path:
    sys.path.insert(0, str(_BACKEND_ROOT))

from app.core.config import settings  # noqa: E402

PROMPT = "Return exactly FILMGPT_API_OK as plain text."


def _present(value: str | None) -> str:
    return "yes" if bool(value) else "no"


async def _run(live: bool) -> int:
    opt_in = live or os.environ.get("RUN_GEMINI_LIVE_TEST", "").strip().lower() == "true"
    has_key = bool(settings.GEMINI_API_KEY or settings.LLM_API_KEY)

    print("FilmGPT Gemini connectivity diagnostic")
    print(f"  provider:        {settings.LLM_PROVIDER}")
    print(f"  primary_model:   {settings.LLM_MODEL or '(empty)'}")
    print(f"  fallback_model:  {settings.LLM_FALLBACK_MODEL or '(disabled)'}")
    print(f"  api_key_present: {_present(settings.GEMINI_API_KEY or settings.LLM_API_KEY)}")
    print(f"  demo_mode:       {settings.DEMO_MODE}")
    print(f"  live_opt_in:     {_present(opt_in)}")

    if not opt_in:
        print("status: skipped (pass --live or set RUN_GEMINI_LIVE_TEST=true)")
        return 0
    if settings.DEMO_MODE:
        print("status: skipped (DEMO_MODE=true prevents live calls)")
        return 0
    if not has_key:
        print("status: skipped (GEMINI_API_KEY / LLM_API_KEY is not set)")
        return 0

    from app.services.ai.errors import LLMError  # noqa: E402
    from app.services.ai.gemini_provider import GeminiLLMProvider  # noqa: E402

    provider = GeminiLLMProvider()
    # Guarantee exactly one live request: no transient retry, no model fallback.
    provider.max_attempts = 1
    provider.fallback_model = ""
    provider._demo_reason = None

    try:
        result = await provider.generate_text_result(
            PROMPT,
            system_prompt="Return only the requested token, with no extra words.",
            max_tokens=16,
            temperature=0.0,
        )
    except LLMError as err:
        print("status: failed")
        print(f"  error_category: {err.category}")
        print(f"  provider_status: {err.status_code}")
        print(f"  error: {provider._sanitize(str(err))[:400]}")
        if err.provider_detail:
            print(f"  detail: {provider._sanitize(err.provider_detail)[:400]}")
        return 1

    text = result.text.strip()
    ok = text == "FILMGPT_API_OK"
    print(f"status: {'ok' if ok else 'unexpected-response'}")
    print(f"  model_used: {result.model}")
    print(f"  used_fallback: {result.used_fallback}")
    print(f"  finish_reason: {result.finish_reason}")
    if not ok:
        print(f"  response: {text[:120]}")
    return 0 if ok else 1


def main() -> int:
    parser = argparse.ArgumentParser(description="One-shot live Gemini diagnostic.")
    parser.add_argument(
        "--live",
        action="store_true",
        help="Enable the single live request (also enabled by RUN_GEMINI_LIVE_TEST=true).",
    )
    args = parser.parse_args()
    return asyncio.run(_run(args.live))


if __name__ == "__main__":
    raise SystemExit(main())
