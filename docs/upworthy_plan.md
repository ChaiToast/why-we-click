# Testing the wording patterns on randomised headlines

A plan, written before opening any of the data. Nothing has been downloaded yet.

## Why this data

The [Upworthy Research Archive](https://osf.io/jd64p/wiki) records headline A/B tests from 2013 to
2015: readers were randomly shown one of several headlines for the same story, with impressions and
clicks for each. Our YouTube comparisons set different videos side by side. Here the story stays the
same and chance decides who sees which wording, so a gap in clicks is caused by what differs between
the two versions.

It is licensed CC BY 4.0. Cite Matias et al. (2021), *Scientific Data*,
[doi 10.1038/s41597-021-00934-7](https://www.nature.com/articles/s41597-021-00934-7).

## Files

| File | Size | Use |
| --- | --- | --- |
| `upworthy-archive-exploratory-packages-03.12.2020.csv` | 14.3 MB | 4,873 tests. Open to anyone. Start here. |
| `upworthy-archive-confirmatory-packages-03.12.2020.csv` | 66.5 MB | 22,743 tests. Shared with researchers whose analysis plan has been peer reviewed. Do not download without that. |

The maintainers [report](https://upworthy.natematias.com/about-the-archive) randomisation problems
in tests run from 25 June 2013 to 10 January 2014. Leave all of those out, and any test flagged
`problem`.

## Predictions

Each comes from the MrBeast results or from published research.

| Wording in a headline | Prediction | Where it comes from |
| --- | --- | --- |
| Withholds the ending ("what happens next", "this is why", "you won't believe") | more clicks | Open-ending titles won 79% |
| About helping someone | fewer clicks | Helping titles won 34% |
| States a count of 100 or more | fewer clicks | Big counts won 36% |
| Names one person ("a girl", "this man") against a group ("millions", "families") | more clicks | Identifiable victim research (Small, Loewenstein and Slovic, 2007), which studied donations |
| Mentions danger or death | more clicks | Danger titles won 64% |
| Mentions money | no clear difference | Money titles won 50% |

The fourth row is the closest test of "does helping more people get more clicks?".

## Method

1. Write the word lists for each row and commit them **before** looking at any click numbers.
2. Use only tests where some headlines have the wording and others do not.
3. For each such test, compare click-through rates (clicks divided by impressions) with and without it.
4. The test is the unit of evidence. Report the average relative difference with an interval from
   resampling tests, and the share of tests where the wording won.
5. Six predictions are checked, so count a result only if it passes at 0.8% (5% shared across six).
6. If fewer than 50 tests differ on a row, report it as too few to say.

## Limits

- Writers changed more than one thing between headlines. Averaging over many tests helps, but does
  not isolate one word.
- These are news-style headlines from 2013 to 2015, not video titles. A pattern that fails here may
  still hold on YouTube, and the reverse.
- Whatever the exploratory file shows is a lead. Calling it confirmed needs the confirmatory set,
  with this plan reviewed first.
