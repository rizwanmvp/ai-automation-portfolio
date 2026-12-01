"""Command-line entry point: python -m cv_screener --demo"""

from __future__ import annotations

import argparse
import logging
import sys
from pathlib import Path

from .extract import load_cvs
from .fake_llm import FakeLLM
from .gemini_client import JSONLLM, LLMError, client_from_env, load_env_file
from .report import role_title, write_csv, write_markdown
from .screen import screen_all

ROOT = Path(__file__).resolve().parent.parent
log = logging.getLogger("cv_screener")


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    p = argparse.ArgumentParser(description="Rank a folder of CVs against a job description with Gemini.")
    p.add_argument("--jd", type=Path, default=ROOT / "samples" / "job_description.md", help=".txt or .md job description")
    p.add_argument("--cvs", type=Path, default=ROOT / "samples" / "cvs", help="Folder of .pdf/.docx/.txt CVs")
    p.add_argument("--top", type=int, default=3, help="Candidates detailed in the shortlist")
    p.add_argument("--out-dir", type=Path, default=ROOT / "output")
    p.add_argument("--demo", action="store_true", help="Offline demo: bundled samples + deterministic fake AI")
    p.add_argument("-v", "--verbose", action="store_true")
    return p.parse_args(argv)


def pick_llm(demo: bool) -> JSONLLM:
    if demo:
        log.info("Demo mode: using deterministic offline scorer")
        return FakeLLM()
    client = client_from_env()
    if client is None:
        log.warning("GEMINI_API_KEY not set - falling back to the offline demo scorer")
        return FakeLLM()
    log.info("Using Gemini model %s", client.model)
    return client


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    logging.basicConfig(level=logging.DEBUG if args.verbose else logging.INFO, format="%(levelname)s %(message)s")
    logging.getLogger("httpx").setLevel(logging.WARNING)  # request URLs are noise here
    load_env_file(ROOT / ".env")
    if args.demo:
        args.jd, args.cvs = ROOT / "samples" / "job_description.md", ROOT / "samples" / "cvs"
    try:
        job_description = args.jd.read_text(encoding="utf-8")
        cvs = load_cvs(args.cvs)
        if not cvs:
            log.error("No readable CVs found in %s", args.cvs)
            return 1
        results = screen_all(cvs, job_description, pick_llm(args.demo))
    except (OSError, LLMError) as exc:
        log.error("%s", exc)
        return 1
    csv_path = write_csv(results, args.out_dir / "ranked_candidates.csv")
    md_path = write_markdown(results, role_title(job_description), args.top, args.out_dir / "shortlist.md")
    failed = sum(r.error is not None for r in results)
    print(f"Ranked CSV : {csv_path}")
    print(f"Shortlist  : {md_path}")
    print(f"Screened {len(results)} CV(s); {failed} failed")
    return 0 if failed == 0 else 2


if __name__ == "__main__":
    sys.exit(main())
