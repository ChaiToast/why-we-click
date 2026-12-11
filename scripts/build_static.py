"""Build the public site as plain files in dist/. No API or database needed to host it.

Run from anywhere:  .venv/bin/python scripts/build_static.py [--base-path /why-we-click]

The JSON comes from the FastAPI app itself, so the static site and the local API
agree. Transcripts are left out: they are the creator's words, so the public site
gets neither the transcript lines, nor quotes from them, nor auto-chapter titles. The Next.js build runs in a copy (.static-build/), so it never touches
frontend/.next and is safe while a local server is running.
"""

from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from fastapi.testclient import TestClient  # noqa: E402

from backend.main import ERA_RANGES, app  # noqa: E402
from backend.psychology import (  # noqa: E402
    PAIR_MIN_RATIO,
    PAIR_WINDOW_DAYS,
    build_pairs,
    feature_win_rates,
    load_population,
)
from backend.redact import strip_spoken_quotes  # noqa: E402
from scraper.db import DB_PATH, get_connection  # noqa: E402

# YouTube's auto-chapter titles are often whole spoken sentences, and no page shows them.
SPOKEN_FIELDS = ("transcript", "chapters")

FRONTEND = ROOT / "frontend"
STAGE = ROOT / ".static-build"
DIST = ROOT / "dist"


def publishable(value: Any) -> Any:
    """Copy of a response with transcript lines and quotes removed, however deeply nested."""
    if isinstance(value, str):
        return strip_spoken_quotes(value)
    if isinstance(value, list):
        return [publishable(item) for item in value]
    if isinstance(value, dict):
        return {k: [] if k in SPOKEN_FIELDS else publishable(v) for k, v in value.items()}
    return value


def write_json(path: Path, value: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    text = json.dumps(publishable(value), ensure_ascii=False, separators=(",", ":"))
    path.write_text(text, encoding="utf-8")


def export_data(out: Path) -> None:
    client = TestClient(app)

    def get(url: str) -> Any:
        response = client.get(url)
        response.raise_for_status()
        return response.json()

    for name in ("overview", "lab", "field-guide", "ventures", "playbooks"):
        write_json(out / f"{name}.json", get(f"/api/{name}"))

    conn = get_connection()
    try:
        video_ids = [r[0] for r in conn.execute("SELECT video_id FROM videos ORDER BY video_id")]
        slugs = [r[0] for r in conn.execute("SELECT slug FROM ventures ORDER BY slug")]
        descriptions = dict(conn.execute("SELECT video_id, description FROM videos"))
        pairs = build_pairs(load_population(conn))
    finally:
        conn.close()

    for slug in slugs:
        write_json(out / "ventures" / f"{slug}.json", get(f"/api/ventures/{slug}"))
    for vid in video_ids:
        write_json(out / "videos" / f"{vid}.json", get(f"/api/videos/{vid}"))
    write_json(out / "video-ids.json", video_ids)
    write_json(out / "meta.json", {"eras": {k: v[:2] for k, v in ERA_RANGES.items()}})

    # Loaded only when someone searches, so it stays out of the first page view.
    write_json(out / "descriptions.json", {vid: descriptions.get(vid) or "" for vid in video_ids})

    # The browser deals its own hands from the full pool of fair pairs.
    pool: dict[str, dict[str, Any]] = {}
    for winner, loser in pairs:
        pool[winner["video_id"]] = winner
        pool[loser["video_id"]] = loser
    index = {vid: i for i, vid in enumerate(pool)}
    write_json(
        out / "game.json",
        {
            "pool": list(pool.values()),
            "pairs": [[index[w["video_id"]], index[l["video_id"]]] for w, l in pairs],
            "win_rates": feature_win_rates(pairs),
            "window_days": PAIR_WINDOW_DAYS,
            "min_ratio": PAIR_MIN_RATIO,
        },
    )


def stage_frontend() -> None:
    shutil.rmtree(STAGE, ignore_errors=True)
    shutil.copytree(
        FRONTEND,
        STAGE,
        ignore=shutil.ignore_patterns("node_modules", ".next", "out", ".env*"),
    )
    (STAGE / "node_modules").symlink_to(FRONTEND / "node_modules", target_is_directory=True)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument(
        "--base-path",
        default="",
        help="path the site is served under, e.g. /why-we-click (default: domain root)",
    )
    args = parser.parse_args()
    base_path = args.base_path.strip("/")
    base_path = f"/{base_path}" if base_path else ""

    if not DB_PATH.exists():
        sys.exit(f"No database at {DB_PATH}. Collect the data first (see README).")
    if not (FRONTEND / "node_modules").exists():
        sys.exit("Run `npm install` in frontend/ first.")

    stage_frontend()
    export_data(STAGE / "public" / "data")
    subprocess.run(
        ["npm", "run", "build"],
        cwd=STAGE,
        check=True,
        env={**os.environ, "NEXT_PUBLIC_STATIC": "1", "NEXT_PUBLIC_BASE_PATH": base_path},
    )

    # `vercel deploy dist` remembers its project in dist/.vercel. Carry it over.
    if (DIST / ".vercel").is_dir():
        shutil.copytree(DIST / ".vercel", STAGE / "out" / ".vercel")
    shutil.rmtree(DIST, ignore_errors=True)
    shutil.move(str(STAGE / "out"), str(DIST))
    shutil.rmtree(STAGE)
    # GitHub Pages skips folders starting with "_" (such as _next) without this.
    (DIST / ".nojekyll").touch()

    files = [p for p in DIST.rglob("*") if p.is_file()]
    size = sum(p.stat().st_size for p in files)
    print(f"\nBuilt {len(files)} files, {size / 1e6:.0f} MB, in {DIST}")


if __name__ == "__main__":
    main()
