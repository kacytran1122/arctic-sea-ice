# Keeping the project current

[Observatory update](https://github.com/kacytran1122/arctic-sea-ice/actions/workflows/weekly.yml)
checks the satellite feed at 03:17, 09:17, 15:17 and 21:17 UTC. It saves
one daily pair and settles any new final observations. The original issue
is stored under data/observatory/issues and the second under data/observatory/trend.
Keep both immutable. The same final observation under data/observatory/scores
scores both predictions. See [the paired rules](live-comparison.md).
If the second issue fails, rerun that UTC day. Never recreate a previous day. The 03:17 run and
manual runs also refresh PortWatch and FRED in data/observatory/. These
feeds are separate from the annual price test. A failed feed retains its last
observations and emits a workflow warning. Check the visible source dates.
The seasonal June and July forecasts retain their original input windows.
[Live site check](https://github.com/kacytran1122/arctic-sea-ice/actions/workflows/monitor.yml)
runs daily at 21:43 UTC with read-only access. Its summary reports observed
first opening and days so far once the season begins. These observations can
change when the five-day filter gets more data.

## GasPulse and the Arctic map

[GasPulse update](https://github.com/kacytran1122/arctic-sea-ice/actions/workflows/gaspulse.yml) owns the two GasPulse data files. It can run without downloading ice data, contacting ports or building maps. Price checks run at 03:17, 06:17, 08:17, 09:17, 10:17, 15:17 and 21:17 UTC. The four morning attempts use the existing 06:00–12:00 UTC window. The actual run time and price availability determine eligibility. No duplicate entries or late backfills. The ledger commits before deployment. If a price check fails, rerun GasPulse update while the window is open. Recheck the clock and the last successful price pull separately. A delayed schedule or missing required quote can still cost a date.

The Arctic job uses a single satellite listing and validates observation, map and site dates before committing data/published. The browser gets all three from /data/arctic.json. Both jobs publish from the latest main through one serialized upload queue. A GasPulse deployment stages the last validated Arctic release without running the Arctic pipeline. Each job monitors its own output. The daily monitor checks both. During a rollout the monitor retries mismatches for up to 135 seconds of backoff and still fails on persistent discrepancies.

To republish the latest committed site without fetching feeds, select publish_only on Observatory update. To stage it locally, run `python scripts/stage_site.py` before the web build. Manual Arctic data changes require regenerating the snapshot with `uv run seaice site` and including the resulting arctic.json and lab.json from web/public/data in data/published.

## If a check fails

1. Open the failing step. Both checks allow five calendar days of satellite lag. These operational limits do not affect the research definition.
2. Compare the last line of data/daily.csv with the public
   [site data](https://arctic-sea-ice.career-kitchen.workers.dev/data/site.json)
   and the latest map date. If the source is delayed, wait for actual data.
   For a failed upload, check the two Cloudflare Actions secrets. Keep token
   access limited to the arctic-sea-ice Worker.
3. Run Observatory update on main, then Live site check. Never edit saved forecasts,
   fill missing days manually or backdate a missed run.
4. GitHub reports failures in Actions. Personal delivery depends on
   [notification settings](https://github.com/settings/notifications).
   The daily job cannot warn if GitHub stops running both workflows.

## Calendar

- June 1 and July 1, starting in 2027. Check the JSON in forecasts/ against
  the live saved table, including saved_on and inputs_final. Retry a missed
  run immediately. July 31 is the last permitted recovery date.
  The separate [planning record](transit-test.md) is June 1 only.
- August through October. Check the first opening and accumulated open days
  in the daily summary. Do not turn an unfinished season into a final error.
- November 15 onward. Provisional scores appear once data reach that day.
  In December check final status after November 30 becomes final. The monitor
  fails if still provisional on December 15. Compare absolute errors with
  trend errors. Keep the historical and live records distinct.
- December, after final ice and October prices. Follow the review below.
- By March 31 of the following year. Record CHNL availability and outcome per
  the transit protocol, including any reason a year cannot be scored.

## December review on a working branch

1. Obtain CHNL's annual report. Verify full crossings and cargo in million
   tonnes. Count voyages even if a ship appears twice. Append one year to
   data/voyages.csv, preserving the source URL and retrieval date in review notes.
2. Check May, June and August through October coverage for all relevant FRED
   series. Wait for missing months. Run `uv run python scripts/price_test.py`
   once under the existing rules. Inspect data/prices.csv for revisions and
   data/price_test.json for the year, all four outcomes and uncertainty.
3. Run `uv run seaice site` and `npm --prefix web run dev`. Read the headline,
   subline, ship share, source links, forecast scores and price explanations.
   Review the static fallback in web/index.html as well as dynamic web/src/words.ts.
   Check the world cargo denominator and its year before updating the share.
4. Run `uv run pytest`, `npm --prefix web test` and `npm --prefix web run build`.
   Review the diff before merging. The six-hour job publishes from main.
   Run Observatory update manually after review if immediate publication is needed.
