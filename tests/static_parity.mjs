// Checks that the static site answers like the API does, minus the transcripts.
//
//   .venv/bin/python scripts/build_static.py
//   .venv/bin/uvicorn backend.main:app --port 8000
//   node tests/static_parity.mjs            (Node 22.18+; API_URL overrides the address)
import assert from "node:assert/strict";
import { readdir, readFile } from "node:fs/promises";
import { staticFetch } from "../frontend/src/lib/staticApi.ts";

const API = process.env.API_URL || "http://127.0.0.1:8000";
const DATA = new URL("../dist/data/", import.meta.url);
const load = async (file) => JSON.parse(await readFile(new URL(file, DATA), "utf8"));
const api = async (path) => (await fetch(API + path)).json();
const local = (path) => staticFetch(path, load);

let checks = 0;
const same = (a, b, label) => {
  assert.deepEqual(a, b, label);
  checks++;
};

for (const path of ["/api/field-guide", "/api/ventures"])
  same(await local(path), await api(path), path);

// Nothing published may carry the creator's spoken words.
for (const file of await readdir(DATA, { recursive: true })) {
  if (!file.endsWith(".json")) continue;
  const text = await readFile(new URL(file, DATA), "utf8");
  assert.ok(!text.includes("Transcript ("), `${file}: transcript quote`);
  assert.ok(!/"(transcript|chapters)":\[[^\]]/.test(text), `${file}: transcript lines`);
}
checks++;

// The API also matches transcripts, so keep only its title and description matches.
const described = async (id) => (await load(`videos/${id}.json`)).description.toLowerCase();
const matchesText = async (video, q) =>
  video.title.toLowerCase().includes(q) || (await described(video.video_id)).includes(q);
const apiArchive = async (query) => {
  const params = new URLSearchParams(query);
  const q = (params.get("q") || "").toLowerCase();
  if (!q) return api(`/api/archive?limit=200&${query}`);
  const items = [];
  for (let offset = 0, total = 1; offset < total; offset += 200) {
    params.set("limit", "200");
    params.set("offset", String(offset));
    const page = await api(`/api/archive?${params}`);
    total = page.total;
    for (const v of page.items) if (await matchesText(v, q)) items.push(v);
  }
  return { total: items.length, items: items.slice(0, 200) };
};

const queries = [
  "",
  "q=chocolate",
  "q=Shopify&sort_by=view_count",
  "q=zzzznotfound",
  "venture=feastables&sort_by=rpi_views",
  "monetization_class=paid_sponsor&era=2017-2019",
  "placement_format=pre_roll_hook",
  "hook_arch=outperformer&sort_by=duration",
  "hook_arch=baseline&offset=50",
  "hook_arch=drag&order=asc&sort_by=view_count",
  "hook_arch=long_form",
  "hook_arch=sprint&era=2024-2026&q=money",
];
for (const query of queries) {
  const path = `/api/archive?limit=200&${query}`;
  const [a, b] = [await local(path), await apiArchive(query)];
  same(a.total, b.total, `${path}: total`);
  const sortBy = new URLSearchParams(query).get("sort_by") || "upload_date";
  // Ties may fall in a different order, so compare the sort column and the rows separately.
  same(a.items.map((v) => v[sortBy]), b.items.map((v) => v[sortBy]), `${path}: order`);
  if (b.total <= 200)
    same(a.items.map((v) => v.video_id).sort(), b.items.map((v) => v.video_id).sort(), path);
}

for (const q of ["golden ticket", "shopify", "chocolate", "subscribe"]) {
  const hits = await local(`/api/search?q=${encodeURIComponent(q)}&limit=12`);
  assert.ok(hits.length <= 12, `search ${q}: ${hits.length} hits`);
  assert.equal(new Set(hits.map((h) => h.video_id)).size, hits.length, `search ${q}: repeats`);
  for (const hit of hits) assert.ok(await matchesText(hit, q), `search ${q}: ${hit.video_id}`);
  const all = (await local(`/api/archive?limit=200&q=${encodeURIComponent(q)}`)).total;
  same(hits.length, Math.min(12, all), `search ${q}: count`);
}

const game = await api("/api/game?rounds=1");
for (let n = 0; n < 200; n++) {
  const deal = await local("/api/game?rounds=8");
  const ids = deal.rounds.flatMap((r) => r.options.map((o) => o.video_id));
  assert.equal(deal.rounds.length, 8);
  assert.equal(new Set(ids).size, 16, "a video appears twice in one game");
  for (const round of deal.rounds) {
    const [winner, loser] = [...round.options].sort((x, y) => y.views - x.views);
    assert.equal(winner.video_id, round.winner_id);
    assert.ok(winner.views / loser.views >= deal.min_ratio);
  }
  if (n === 0) {
    same(deal.pair_pool, game.pair_pool, "pair pool");
    same(deal.win_rates, game.win_rates, "win rates");
  }
}

console.log(`static and API agree (${checks} checks, 200 games dealt)`);
