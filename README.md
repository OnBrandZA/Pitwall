# Pitwall · 2025 and 2026 teammate comparisons

Compare Formula 1 teammates across 47 Grands Prix with interactive lap charts, sector maps and Power BI reports.

[**Open the interactive dashboard**](https://onbrandza.github.io/Pitwall/) — explore both seasons in your browser. No download or sign-in required.

For offline use, [download Pitwall.html](https://github.com/OnBrandZA/Pitwall/raw/refs/heads/main/Pitwall.html) and open the saved file in your browser. The standalone file includes its data, circuit diagrams, team badges and flag images. It works without a server or network connection.

## Explore the season

**Season** next to the Pitwall logo defaults to 2026 on each fresh load. Changing it resets the selected team and race, replaces the flag banner and orders the grid by that year's final constructors' standings. CSV filenames include the year. The combined CSV tables include a Year column.

| Season | Grands Prix | Teams | Race comparisons | Shared laps | Paired qualifying sessions |
|---|---:|---:|---:|---:|---:|
| 2026 | 23 | 11 | 166 | 9,815 | 493 |
| 2025 | 24 | 10 | 185 | 11,044 | 439 |

1. Select a badge to see the qualifying, finishing and lap counts. Click the same badge again to clear it. The table below the grid opens each circuit. When a lineup changes, use the teammate selector to separate different lineups.
2. Select a flag for the actual drivers at that round. If no team is selected, a flag opens a reminder to select one first. The team selector in the header changes teams at the same circuit. **Teams** returns to the standings.
3. Use **Race pace** to switch between gap, lap time, position, gap to leader and lap delta. Click the plot or use the slider, playback and arrows to explore laps. The opening and pit windows appear when enough data exists. The pit window runs from the first pit entry to the last pit exit in the shared laps.
4. Use **Qualifying** for Q1–Q3 and sector times from the classified lap. The default is the last segment with a valid pair of times. Use **Lap log** for driver, phase and event filters. Full-race exports include additional laps completed by only one car. Exported time fields are in integer milliseconds.

## Performance

Use **Head to head** for the existing teammate scores and round table. **Performance summary** opens a separate team page with its own constructor selection. Click a circuit there or open the **Performance** tab in a teammate comparison. Changing flags keeps this tab open. Select Q1, Q2 or Q3 to compare the classified laps. The CSV button exports the selected session and the race stint points. The two additional Power BI pages and the root CSV files use the default paired session and matched stints. Power BI cards average the selected rows, so select one circuit and speed band or compound for a direct comparison.

### Driver rankings

Open **Driver rankings** without selecting a team. Choose Full season or a flag, then Q1, Q2, Q3 or Race. Select a category to rank the field. Select a driver for a track breakdown and use the circuit link to inspect the zones, individual stints and every timed lap. On smaller screens, the table focuses on the selected category. Export CSV saves the current ranking and Export all laps saves a driver’s race laps and available zone speeds.

- The general view starts from individual timing records. It keeps every entrant, including retired, disqualified, unclassified and non-starting drivers. A missing measurement gets a dash. Season rankings and leader cards require at least 10 Grand Prix starts across teams. Retirements and post-race disqualifications count. Non-starts do not. Other drivers remain in the unranked section, CSV exports, field medians and individual round rankings. The both-finish rule only affects teammate race comparisons.
- For each qualifying segment Pitwall uses that segment’s published lap when available. The race statistic is the median of a driver’s sampled minimum speeds at each zone over measurable race laps. These measurements describe observed speed, not official classifications or actual time through a corner.
- The ranking subtracts the session field median in each zone, then averages those differences within each speed band. This keeps missing slower or faster zones from driving the result solely through their baseline speeds. Each measured round contributes equally to the observed season average before weighting. Read the coverage alongside the result, especially for substitute drivers. Race timing coverage can exceed telemetry coverage. Some traces cannot be aligned, notably much of Hungary 2026. These laps remain in the lap detail and CSV without fabricated speeds.
- Tyre pace uses the median stint slope per track and median track value across the season. **All timed laps** includes pit and neutralised laps. **Green laps** removes the start, identified pit laps and interruptions from that trend only. Both options retain individual laps and short stints for inspection. A trend needs six samples. The driver chart initially selects the longest stint.
- The combined Power BI report includes a Driver rankings page with year, session, track, driver and team filters. The driver_rankings.csv file has one row per entrant, round and session. Absolute speeds and differences are km/h. AllMs10 and GreenMs10 are milliseconds per ten tyre laps.
- For a fresh telemetry cache, run `python collect_speeds.py`, `python collect_speeds.py --race`, `python corner_profiles.py --force`, `python corner_profiles.py --reference`, `python race_profiles.py --force` and `python build.py` in sequence. The offline build already includes reduced profiles. Race lap timing uses OpenF1 starts, with cumulative race timing anchored to observed start offsets where needed. Alignment uses the qualifying reference profile, scaled to race speed.

### Full-season eligibility and weighting

In addition to 10 GP starts, drivers need enough data for the selected metric. Pitwall checks each speed band and tyre metric independently after applying the session, compound and lap filters. A missing result never counts as zero.

| Selection | Minimum valid sample | Weight based on |
| --- | --- | --- |
| Q1 | 10 sessions | Sessions |
| Q2 | 7 sessions | Sessions |
| Q3 | 5 sessions | Sessions |
| Race corner speeds | 10 races | Races |
| All compounds | 5 races | Races |
| One compound | 5 valid stints across at least 3 races | Stints |

The leaderboard and winner cards use **baseline + (measured − baseline) × n / (n + 5)**. Five observations retain 50% of the difference from baseline, while 20 retain 80%. The baseline is zero for corner speed differences and relative tyre management. For raw and fuel-corrected trends, the baseline is the median of eligible drivers for the current selection. Lower trends rank higher for those two measures. Equal scores share a place. Single rounds and teammate results are unchanged.

Coverage describes the amount of data. High (green) means 15 or more observations, moderate (yellow) means 8–14, and limited (orange) means 5–7. Insufficient (grey) indicates a missed minimum. Open the unranked rows to see the reason and available measurements. These labels do not quantify statistical uncertainty. The weighting constant is a modelling choice. In the included seasons, replacing 5 with 3 or 10 preserved all 24 corner-speed leaders and the relative management leaders. The 2026 raw trend leader varied for green laps across all compounds and for all timed laps on mediums.

The combined Power BI report shows unweighted readings on pages 07 and 08 and season classifications on **09 Season rankings**. Choose a session and metric, plus sample and compound for tyres. Select **All** for the pooled compound result. The coverage filter displays a subset of existing ranks. The DAX measure **Weighted score** displays only eligible results. The offline build creates `season_rankings.csv` with sample counts, eligibility, baseline, weight, measured and adjusted results in km/h or seconds per ten laps. A blank place means the driver is unranked, even if an adjusted estimate is available.

### Tyre management

**Driver rankings → Race → Tyre management** opens on relative management and green laps. Select a compound or all compounds. A compound with no observations stays empty. Unknown compounds can contribute an observed trend but never a peer comparison. The 10-start rule applies across the entire season, including when filtering. Check the GP counts for sparse samples. Select a metric to change the ranking and a driver to inspect individual comparisons. Race corner speeds remain in a separate view. The teammate Performance tab has an independent compound filter, the three green-lap scores and the original matched-age chart.

All three metrics use seconds per ten tyre laps. Each eligible stint contributes once to a track median, then each track contributes once to the season median. Start, pit and interruption laps can be included using **All timed laps**. The detailed plots retain the observed lap times so unusual laps remain visible.

1. **Relative management** ranks higher values first. On the same race laps and compound, match stints whose tyre ages differ by no more than three laps. Require six shared observations per pair. Fit the median pairwise slope of the opponent's lap time minus the driver's time. Use the median across matches with each opponent and then across at least two distinct opponents. A positive score means the driver improved relative to the other cars. It can occur while running slower throughout the stint. Direct comparisons also show the median absolute pace advantage for those same laps, including pairs without a second opponent. Direct comparisons are summarised by stint.
2. **Raw pace change** ranks lower values first. It measures the median pairwise slope of observed time against tyre age over at least six samples.
3. **Fuel-corrected estimate** adds 10 × assumed kg burned × 0.030 seconds/kg divided by winner laps to the raw rate. Assumed race burn is 100 kg for 2025 and 70 kg for 2026. These are illustrative inputs, not measured fuel loads. A common correction cancels in the relative comparison. Fuel saving, different fuel loads, traffic, driver targets and weather remain sources of uncertainty. See [fuel correction assumptions](https://datafield.dev/formula-one-analytics/part-03/chapter-20/) and [F1's original 2026 fuel target](https://www.formula1.com/pt-BR/latest/article/more-efficient-less-fuel-and-carbon-net-zero-7-things-you-need-to-know-about.ZhtzvU3cPCv8QO7jtFxQR).

The **Tyre management** page in the combined Power BI report includes a compound slicer and green/all samples. The source table tyre_management.csv stores milliseconds per 10 laps for each driver, stint and sample mode. The HTML ranking export uses seconds, includes the active sample and compound, and retains unranked drivers. The raw timing CSVs remain available for auditing.

### Cornering

- OpenF1 [car data](https://openf1.org/docs/#car-data) samples speed about 3.7 times per second. Each qualifying lap uses its classified time and lap start. Baku 2025 start estimates come from accumulating the [FIA qualifying lap times](https://www.fia.com/sites/default/files/2025_17_aze_f1_q0_timing_qualifyingsessionlaptimes_v01.pdf) from the first published time of day, rounded to the middle of that second.
- Integrate the speeds over time, normalise to the field's median lap distance and align the shapes within 300 m of the Q1 reference. Reject traces with gaps over 2.2 seconds, implausible speeds, length errors over 2.5% or mean absolute deviation over 19 km/h after alignment. Sampled minima can differ from true apex speeds.
- Z01 onward identifies speed dips and high-speed bends in lap order. A dip needs at least 12 km/h recovery on both sides within 200 m. Keep at least 100 m between zones. Each driver contributes the minimum within up to 75 m of the reference, excluding edge minima, sparse samples and values over 40 km/h away from the zone median. Linked bends can merge.
- To catch fast bends without a braking dip, Pitwall also measures heading changes between consecutive 70 m segments of the position trace. Local peaks of at least 15 degrees and at least 135 m from another zone are candidates. A bend needs a median sampled Q1 minimum of at least 200 km/h within 50 m either side of its centre, with readings from at least half of the reference field. Individual readings require at least three samples spanning both sides. This is an approximate speed through a fixed bend window, not a measured apex. For Baku 2025 the 2026 outline supplies geometry only. All speed readings come from the selected season.
- Q1 median speeds fix the bands for the weekend. Low is below 120 km/h, medium is 120 to below 200, and high is at least 200. A category without measurements stays blank. Pitwall compares average minimum speed, which does not measure total time through a corner.
- Each track defaults to the latest session with paired data. Season cards average the track values equally. Field best on the track page compares drivers with complete data in the displayed shared zones. Full-grid season rankings use the session you select. Different sample sets and conditions can affect the order.

### Tyre life

- Tyre age equals starting age plus laps completed on that stint. The graph shows time change from each driver's median of the first three usable laps in the selection. Positive means slower. Hover a point for the race lap, tyre age and lap time.
- Use shared laps for eligible finishers only. Exclude lap one, the driver's own pit entries and exits, flagged interruptions and the first lap after each. Individual stint rows use all remaining laps. The rate is ten times the median pairwise slope of time against age, requiring six points.
- For scoring, match same-compound stints overlapping at least six race laps. Select pairs greedily by number of shared ages, without reusing a stint. Use only ages available for both drivers, at least six per pair. Average the matched slopes at each circuit and use the median of those track results for the season. The lower change indicates better observed pace retention. Fuel, weather, track evolution, strategy and traffic can affect the outcome.
- The offline build uses compact speed files in profiles. Regenerating these is optional and requires requests and numpy. Run `python collect_speeds.py` to cache OpenF1 data beside the project, then `python corner_profiles.py --force` and `python build.py`. The matched slope columns in tyre_life.csv are milliseconds per ten tyre laps.

## Driver order and colours

The first driver is the consistent reference for each team's 2026 comparisons. This is a display choice and does not indicate seniority. The colour comes from OpenF1's team field, with the original Ferrari red preserved. Red Bull Racing, Racing Bulls, Alpine and Williams use red for the second driver. All other second drivers use the pilot's blue.

### 2026

| Constructor | Driver 1 | Driver 2 across the season | Races compared |
|---|---|---|---:|
| Mercedes | Russell | Antonelli | 19 |
| Ferrari | Leclerc | Hamilton | 19 |
| Red Bull Racing | Verstappen | Hadjar, Lawson | 17 |
| McLaren | Norris | Piastri | 17 |
| Racing Bulls | Lindblad | Lawson, Tsunoda | 17 |
| Alpine | Gasly | Colapinto | 19 |
| Haas F1 Team | Bearman | Ocon, Hirakawa, Camara | 17 |
| Audi | Hulkenberg | Bortoleto | 16 |
| Williams | Albon | Sainz | 12 |
| Aston Martin | Alonso | Stroll | 6 |
| Cadillac | Perez | Bottas | 7 |

### 2025

| Constructor | Driver 1 | Driver 2 across the season | Races compared |
|---|---|---|---:|
| McLaren | Norris | Piastri | 20 |
| Mercedes | Russell | Antonelli | 20 |
| Red Bull Racing | Verstappen | Lawson, Tsunoda | 21 |
| Ferrari | Leclerc | Hamilton | 21 |
| Williams | Albon | Sainz | 16 |
| Racing Bulls | Hadjar | Tsunoda, Lawson | 18 |
| Aston Martin | Alonso | Stroll | 16 |
| Haas F1 Team | Bearman | Ocon | 20 |
| Kick Sauber | Hulkenberg | Bortoleto | 15 |
| Alpine | Gasly | Doohan, Colapinto | 18 |

## Reading the numbers

- Both seasons cover 493 team weekends and 41,782 individual driver laps. Each weekend has all three qualifying slots.
- Race eligibility uses the official classification and OpenF1 retirement, non-start and disqualification flags. Qualifying is independent. Season wins require two numeric classifications. When a driver finishes without a classified position, the laps are retained and the race score is omitted. Williams in Barcelona is an example. Sprint sessions are excluded.
- A missing qualifying record has no invented time or rank. A disqualification does not earn a segment win. Where a published lap time is duplicated, the first occurrence within that segment supplies the sectors. Bearman repeated his Q1 time in Q2 in Mexico. Hamilton set the same Q2 time twice at Silverstone.
- The Python build compares cumulative milliseconds at the end of the same numbered lap for the entire field. The neighbours are the preceding and following positions at that timing line. These are not physical distances to lapped traffic. A leading driver has no front interval. An unavailable same-lap rear time is blank or expressed in laps where known. The charts retain running order. Official positions, including penalties, decide the finishing score.
- Positive gaps and lap deltas favour the first driver. The D2 gain measure reverses the sign. Equal lap times are excluded from both faster-lap counts. The timeline stops at the last shared lap. Extra laps appear separately in the log. The racing-lap mean excludes the start, pit entries and exits, safety car and interruption laps. Race control uses the leader's lap. Conditions, strategy, fuel, tyre age and traffic can still differ.
- Tyre compounds come from stints. Pit entry shows the outgoing tyre. Official pit summaries are supplemented by out-lap and stint records. Track outlines use Leclerc's sampled qualifying coordinates as a common circuit reference. Sector boundaries are approximate.

## Power BI

[Pitwall.pbip](Pitwall.pbip) is the combined project. Each page has its own season slicer, preset to 2026 where available. Kick Sauber opens on 2025. Select one team and one track for the timing-line chart. The combined report uses a fixed colour pair. Open the corresponding project under [TeamReports](TeamReports) for that constructor's theme. Each report has a season page, race charts, a lap log, qualifying analysis, corner speeds and matched tyre trends. D1 and D2 refer to the Driver1 and Driver2 columns for the selected round.

Keep each PBIP beside its own report and semantic model folders. Select **Refresh** in Power BI Desktop to import its embedded Power Query tables. The model includes the expressions listed in Measures.dax. The page tables are independent. File schemas, visual bindings and embedded data were tested. Power BI Desktop rendering, refresh and DAX execution remain unverified.

## Reproduce locally

Run in this directory with Python 3.10 or later. The build and tests need only the standard library. Rebuilding overwrites generated reports and data exports. Save manual report edits separately.

```powershell
python build.py
python -m unittest -v
```

The optional browser_test.py uses Playwright and Microsoft Edge. Source maintenance scripts use network access and Beautiful Soup. The supplied snapshot already contains the extracted fields for both years and all data required for the offline build. The dashboard makes no API calls on opening.

## Data sources

- [2025 races](https://www.formula1.com/en/results/2025/races) and [2025 constructors](https://www.formula1.com/en/results/2025/team). The 2025 cache is in archive2025/raw. Spain retains Stroll's qualifying record despite his withdrawal.
- [FIA Azerbaijan qualifying sector analysis](https://www.fia.com/sites/default/files/2025_17_aze_f1_q0_timing_qualifyingsessionsectoranalysis_v01.pdf) supplies the 41 classified 2025 times and splits in archive2025/raw/fia17.json where OpenF1 qualifying laps were unavailable. The Baku diagram uses the 2026 outline.

- [Formula 1 results](https://www.formula1.com/en/results/2026/races) and [constructors' standings](https://www.formula1.com/en/results/2026/team) for classifications, actual lineups, official pit summaries, team marks and standings. Each event links to its official pages under Timing method & sources.
- [Jolpica](https://api.jolpi.ca/data/dumps/download/) for field lap timing, schedule and standings. The 11 December 2026 CSV snapshot was filtered to 2025 and 2026 Grand Prix sessions.
- [OpenF1](https://openf1.org/) for qualifying laps and sectors, driver colours, race status, race control, tyre stints, out laps and track coordinates.
- [FlagCDN](https://flagcdn.com/) for national flags. Team marks belong to their owners. This is an independent local project.
