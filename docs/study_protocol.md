# Do the patterns hold beyond MrBeast?

Written before any other channel's data was looked at. Change it only with a dated note saying what
changed and why.

## Question

The title patterns in the Field Guide come from one channel. Do they appear on other channels in the
same niche? MrBeast is the sample where they were found, so it is not counted as evidence for them.

## Predictions

Measured head to head: two uploads from the same channel, within 45 days, with at least 35%
difference in views, where only one title has the feature.

| Feature | Prediction | MrBeast result that suggested it |
| --- | --- | --- |
| "$X vs $Y" | wins more than half | 88% |
| "last to", "survive", "N days" | wins more than half | 79% |
| giveaway or donation | wins less than half | 31% |
| dollar figure | no prediction, reported only | 50% |

The feature definitions are the ones in `backend/psychology.py`. They do not change per channel.

## Choosing channels

1. List every channel you can name that fits all of these:
   - main format is challenge, stunt or giveaway videos
   - titles are in English
   - at least 1 million subscribers
   - at least 100 long videos uploaded since 2018
   - not owned or run by MrBeast
2. Include channels whatever their views did afterwards. A list of only today's winners would show
   survivors' habits.
3. Draw 10 at random from the list. Record the list, the random seed and the date in this file.
4. Do not swap a channel out after seeing its results.

## Rules for counting

- Videos under 3 minutes are left out when the length is known.
- Uploads from the last 60 days of the data are left out, since views are still arriving.
- A channel counts for a feature only if it has at least 20 pairs that differ on it.
- The channel is the unit of evidence, not the pair.
- A prediction **holds** if the number of channels agreeing would happen by chance less than 1.7% of
  the time (5% shared across three predictions). With 10 counting channels that means 9 or more.
  It **reverses** if the same is true in the other direction. Fewer than 6 counting channels is
  **too few to say**. Anything else is **not shown**.

## Where the data may come from

Checked in December 2026:

- YouTube's [Terms of Service](https://www.youtube.com/t/terms) bar automated access such as scrapers
  without YouTube's written permission. This applies to `scraper/youtube_ingest.py`.
- The official API's [developer policies](https://developers.google.com/youtube/terms/developer-policies)
  limit how long statistics of public videos may be stored (30 days) and restrict computing new
  metrics from API data without approval. Our score and win rates are such metrics.

So collect nothing for this study until one of these is settled: written permission, an approved API
analytics use, or a dataset whose licence allows this use. This is a reading of the published rules,
not legal advice.

## Running the comparison

Provide a CSV with the columns `channel,video_id,title,upload_date,views` and optionally
`duration_sec`:

```bash
.venv/bin/python analysis/replication.py videos.csv
```

These comparisons are still observational. Agreement across channels makes a pattern less likely to
be one creator's quirk. It does not show that a title causes views.
