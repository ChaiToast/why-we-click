# Why We Click

What makes you pick one video over another? An unofficial case study of 808 uploads from the
@MrBeast channel, built to teach consumer psychology, behavioural economics and careful reading
of data. Useful to founders, marketers and investors, and to anyone who clicks on things.

## What is inside

| Page | What you do there |
| --- | --- |
| **Play** (`/`) | Guess which of two real uploads got more views, then see what your guesses leaned on. |
| **Field guide** (`/field-guide`) | Nine ideas, from anchoring to confounding. Guess each result before you see it. |
| **Data lab** (`/data`) | Every upload plotted against its neighbours, brand mentions by position, a break-even simulator. |
| **Ventures** (`/ventures`) | The brands the channel owns or promotes, with publicly reported milestones. |
| **All videos** (`/archive`) | Searchable list of every upload. The local version includes transcripts. |
| **Briefs** (`/playbooks`) | Seven printable PDFs. |

## How to read the numbers

- **Score.** A video's views divided by the median views of the 10 uploads around it. 1.0 is typical
  for its time.
- **Measured** means counted from the archive. **Pattern** means a gap that chance or something else
  could explain. **Hypothesis** means a psychological explanation this project has not tested.

### Limits

- Nothing here is an experiment. Titles, budgets and ad placements were chosen, not randomly assigned.
- The 10 neighbouring uploads include later ones, and view counts are a snapshot, so recent videos
  are still collecting views.
- Titles and thumbnails are as they appear today. Creators change them after upload.
- Brand mentions are found by text rules, which miss some and can match the wrong thing.
- The archive has no retention, click-through, sales or conversion data.
- Several title features were compared, so a gap or two could appear by luck.

### A correction

An earlier version said ads in the first 45 seconds halve a video's performance. That rested on 7
videos, several of them 2017 giveaways funded by the sponsor, so ad timing, format and era were
mixed together. The data does not support the claim. The Field Guide now uses it as its example of
confounding.

## Run it

You need Python 3.11+ and Node 18.18+. The database and vector index are not committed, so a fresh
clone has to collect the data first.

```bash
python3 -m venv .venv
.venv/bin/pip install -e .
```

```bash
.venv/bin/python scraper/youtube_ingest.py --channel @MrBeast --limit 30   # --limit 0 for everything
.venv/bin/python scraper/ventures_ingest.py
.venv/bin/python analysis/detect_placements.py
.venv/bin/python analysis/velocity_metrics.py
.venv/bin/python analysis/gtm_playbooks.py
```

Start the API:

```bash
.venv/bin/uvicorn backend.main:app --host 127.0.0.1 --port 8000
```

Start the site in a second terminal, then open http://localhost:3000. Stop it before running
`npm run build` again, because both use `frontend/.next`:

```bash
cd frontend && npm install && npm run build && npm run start
```

Set `NEXT_PUBLIC_API_URL` before building if the API lives somewhere else.

Tests:

```bash
.venv/bin/python -m unittest discover tests
```

## Publish it

The public version is a folder of plain files: no API, no database, no server to pay for. After
collecting the data and running `npm install` in `frontend/`:

```bash
.venv/bin/python scripts/build_static.py
```

This writes `dist/` (about 20 MB, 2,500 files, one page per video). It builds in a temporary copy,
so it is safe to run while the local site is up. Preview it, then open http://localhost:8080:

```bash
python3 -m http.server 8080 -d dist
```

If the site will live in a subfolder, such as `example.com/why-we-click` or a GitHub project page,
say so when building (and preview it from a parent folder that mirrors that path):

```bash
.venv/bin/python scripts/build_static.py --base-path /why-we-click
```

Upload `dist/` to any static host, using one of these:

```bash
npx gh-pages -d dist --dotfiles                # GitHub Pages (build with --base-path /<repo name>)
npx wrangler pages deploy dist                 # Cloudflare Pages
npx vercel deploy dist --prod                  # Vercel
```

Or copy the folder into your own website at the path you built it for.

Because the database is not in git, a host cannot build the site from the repository: build on a
machine that has the data and upload the result. Everything in `dist/` is public once uploaded. To refresh the numbers, collect again, rebuild and re-upload.

### What differs from the local version

- **No transcripts.** They are the creator's words, so the build leaves out the transcript lines,
  quotes from them, and YouTube's auto-chapter titles. Video pages show where a brand was mentioned, with the time.
- Search matches exact words and phrases in titles and descriptions. The local version also
  searches what was said, and suggests passages with a similar meaning (through ChromaDB).

Hosting the API instead would keep transcript search, but it would publish the transcripts and needs an always-on Python process
with the database and vector index. The API used about 440 MB of memory locally, which is close to
the 512 MB of small plans such as Render's free tier, and that tier also sleeps when idle.

Filtering and the game run in the browser in the static version (`frontend/src/lib/staticApi.ts`).
If you change that logic in `backend/`, change it there too and check that they agree (Node 22.18+,
with the API running and `dist/` freshly built at any base path):

```bash
node tests/static_parity.mjs
```

## How it is built

SQLite and ChromaDB for storage, Python for collection and analysis (`scraper/`, `analysis/`),
FastAPI (`backend/`), and Next.js with Tailwind (`frontend/`). See `docs/architecture.md` and
`docs/schema.md`.

## Disclaimer

This is an independent research and education project. It is not affiliated with, sponsored by or
endorsed by MrBeast or Beast Industries. Names, titles, thumbnails and videos belong to their owners.

## License

The code is under the [MIT License](LICENSE). That license does not cover third-party material:
video titles, thumbnails and descriptions belong to their owners, and the page excerpts in `data/`
belong to the sources linked beside them (Wikipedia text is CC BY-SA 4.0).
