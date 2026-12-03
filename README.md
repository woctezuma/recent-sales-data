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
| `publisher` | string | Publisher |
| `score_rank` | int | SteamSpy score rank |
| `positive` | int | Positive review count |
| `negative` | int | Negative review count |
| `userscore` | int | User score (0-100) |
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
| `price` | string | Price (e.g. `"0"` for free) |
| `ccu` | int | Concurrent users (snapshots before 2017-11-29 only) |
| `tags` | object | Tag -> vote count (snapshots before 2017-11-29 only) |

## Usage

`analyze.py` (stdlib only) explores the snapshots:

```sh
python3 analyze.py top -n 20     # top games by players_2weeks (latest snapshot)
python3 analyze.py movers -n 10  # biggest players_2weeks changes between the last two snapshots
python3 analyze.py track 570     # track one appid across all snapshots
```

