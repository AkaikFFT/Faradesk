"""One session language, selected locally before requesting any screen access."""
import argparse
import os
import sys

LANGUAGES = ("en", "ru")
language = "en"


def set_language(value):
    global language
    if value not in LANGUAGES:
        raise ValueError(f"Unsupported language: {value}")
    language = value
    return value


def tr(en, ru):
    return ru if language == "ru" else en


def configure_language(argv, *, interactive=True):
    """CLI flag overrides environment; noninteractive invocation never waits."""
    probe = argparse.ArgumentParser(add_help=False)
    probe.add_argument("--lang", choices=LANGUAGES)
    args, _ = probe.parse_known_args(argv)
    chosen = args.lang or os.environ.get("FARADESK_LANG")
    if chosen not in LANGUAGES:
        chosen = None
    if chosen is None and interactive and not any(a in ("-h", "--help", "--version") for a in argv):
        if sys.stdin.isatty() and sys.stdout.isatty():
            while True:
                print("Language / Язык: [1] English / [2] Русский (Enter = English): ", end="", flush=True)
                answer = sys.stdin.readline()
                if not answer or not answer.strip() or answer.strip().lower() in ("1", "en"):
                    chosen = "en"
                    break
                if answer.strip().lower() in ("2", "ru"):
                    chosen = "ru"
                    break
                print("Choose 1 or 2 / Выберите 1 или 2.", flush=True)
    return set_language(chosen or "en")
