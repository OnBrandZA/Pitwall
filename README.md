# Pitwall · 2025 and 2026 teammate comparisons

Compare Formula 1 teammates across 47 Grands Prix with interactive lap charts, sector maps and Power BI reports.

[Download Pitwall.html](https://github.com/OnBrandZA/Pitwall/raw/refs/heads/main/Pitwall.html) and open the saved file in your browser. The standalone file includes its data, circuit diagrams, team badges and flag images. It works without a server or network connection.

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

[Pitwall.pbip](Pitwall.pbip) is the combined project. Each page has its own season slicer, preset to 2026 where available. Kick Sauber opens on 2025. Select one team and one track for the timing-line chart. The combined report uses a fixed colour pair. Open the corresponding project under [TeamReports](TeamReports) for that constructor's theme. Each report has a season page, race charts, a lap log and qualifying analysis. D1 and D2 refer to the Driver1 and Driver2 columns for the selected round.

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
