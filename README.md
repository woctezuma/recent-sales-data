# Recent Sales: Data

This folder contains SteamSpy data downloaded with the tool provided in [my Recent-Sales repository](https://github.com/woctezuma/recent-sales).

## Files

Each `YYYYMMDD_steamspy.json` file is one snapshot keyed by Steam `appid`.

## Schema

| Field | Type | Description |
|---|---|---|
| `appid` | int | Steam application ID |
| `name` | string | Game title |
| `developer` | string | Developer |
| `publisher` | string or null | Publisher; `null` when unavailable |
| `score_rank` | int or string | SteamSpy score rank; empty string when unavailable |
| `positive` | int | Positive review count (snapshots from 2017-11-26 onward only) |
| `negative` | int | Negative review count (snapshots from 2017-11-26 onward only) |
| `userscore` | int | User score (0-100) (snapshots from 2017-11-26 onward only) |
| `owners` | int | Estimated owners |
| `owners_variance` | int | Variance of the owners estimate |
| `players_forever` | int | Estimated total players |
| `players_forever_variance` | int | Variance of the players estimate |
| `players_2weeks` | int | Players in the last 2 weeks |
| `players_2weeks_variance` | int | Variance of the 2-week players estimate |
| `average_forever` | int | Average playtime overall (minutes) |
| `average_2weeks` | int | Average playtime in the last 2 weeks (minutes) |
| `median_forever` | int | Median playtime overall (minutes) |
| `median_2weeks` | int | Median playtime in the last 2 weeks (minutes) |
| `price` | string or null | Price (e.g. `"0"` for free); `null` when unavailable |
| `ccu` | int | Concurrent users (snapshots through 2017-11-28 only) |
| `tags` | object or array | Tag -> vote count, or `[]` when no tags are available (snapshots through 2017-11-28 only) |

## Usage

`analyze.py` (stdlib only) explores the snapshots:

```sh
python3 analyze.py top -n 20     # top games by players_2weeks (latest snapshot)
python3 analyze.py movers -n 10  # biggest players_2weeks changes between the last two snapshots
python3 analyze.py movers --before 2018-01-01 --after 2018-01-05
python3 analyze.py track 570     # track one appid across all snapshots
```

`top` reads only the latest snapshot, and `movers` reads only the two selected snapshots;
`track` reads the full history. `movers` reports the elapsed days and warns when snapshots
are more than three days apart. Use `--before` and `--after` together to select an exact
pair; both `YYYYMMDD` and `YYYY-MM-DD` dates are accepted.

## Tests

```sh
python3 -m unittest discover -s tests -v
```

