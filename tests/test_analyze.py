import io
import json
import sys
import tempfile
import unittest
from argparse import Namespace
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from unittest import mock

import analyze


class AnalyzerTestCase(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.directory = self.temp_dir.name

    def tearDown(self):
        self.temp_dir.cleanup()

    def write_snapshot(self, date, data):
        path = Path(self.directory, f"{date}_steamspy.json")
        path.write_text(json.dumps(data), encoding="utf-8")
        return str(path)

    def run_command(self, command, **kwargs):
        stdout = io.StringIO()
        stderr = io.StringIO()
        args = Namespace(directory=self.directory, **kwargs)
        with redirect_stdout(stdout), redirect_stderr(stderr):
            command(args)
        return stdout.getvalue(), stderr.getvalue()

    def assert_loaded_dates(self, load_mock, expected):
        actual = [Path(call.args[0]).name.split("_")[0] for call in load_mock.call_args_list]
        self.assertEqual(actual, expected)


class AnalyzerTests(AnalyzerTestCase):
    def test_top_reads_only_latest_snapshot_and_handles_missing_fields(self):
        self.write_snapshot(
            "20180101",
            {"1": {"appid": 1, "name": "Old", "players_2weeks": 999}},
        )
        latest_path = self.write_snapshot(
            "20180103",
            {
                "1": {"appid": 1, "name": "Alpha", "players_2weeks": 10},
                "2": {"appid": 2, "name": "Beta"},
                "3": {
                    "appid": 3,
                    "name": "Gamma",
                    "players_2weeks": 30,
                    "score_rank": "",
                    "price": None,
                    "publisher": None,
                    "tags": [],
                },
            },
        )

        with mock.patch("analyze.load_snapshot", wraps=analyze.load_snapshot) as load:
            stdout, stderr = self.run_command(analyze.cmd_top, n=3)

        self.assertEqual(stderr, "")
        load.assert_called_once_with(latest_path)
        self.assertIn("Top 3 games by players_2weeks on 20180103:", stdout)
        self.assertNotIn("Old", stdout)
        self.assertLess(stdout.index("Gamma"), stdout.index("Alpha"))
        self.assertLess(stdout.index("Alpha"), stdout.index("Beta"))

    def test_movers_reads_only_last_two_and_warns_about_gap(self):
        self.write_snapshot(
            "20180101",
            {"1": {"appid": 1, "name": "Alpha", "players_2weeks": 999}},
        )
        self.write_snapshot(
            "20180106",
            {
                "1": {"appid": 1, "name": "Alpha", "players_2weeks": 100},
                "2": {"appid": 2, "name": "Removed", "players_2weeks": 50},
                "4": {"appid": 4, "name": "Beta", "players_2weeks": 10},
            },
        )
        self.write_snapshot(
            "20180206",
            {
                "1": {"appid": 1, "name": "Alpha", "players_2weeks": 80},
                "3": {"appid": 3, "name": "New", "players_2weeks": 500},
                "4": {"appid": 4, "name": "Beta", "players_2weeks": 30},
            },
        )

        with mock.patch("analyze.load_snapshot", wraps=analyze.load_snapshot) as load:
            stdout, stderr = self.run_command(
                analyze.cmd_movers, n=1, before=None, after=None
            )

        self.assert_loaded_dates(load, ["20180106", "20180206"])
        self.assertEqual(stdout.count("(20180106 -> 20180206 (31 days))"), 2)
        self.assertIn("Alpha", stdout)
        self.assertIn("Beta", stdout)
        self.assertNotIn("New", stdout)
        self.assertNotIn("Removed", stdout)
        self.assertEqual(
            stderr,
            "Warning: snapshots are 31 days apart; changes cover the whole interval.\n",
        )

    def test_movers_cli_accepts_explicit_iso_date_pair(self):
        for date, players in (
            ("20180101", 0),
            ("20180102", 999),
            ("20180103", 10),
            ("20180104", 999),
        ):
            self.write_snapshot(
                date,
                {"1": {"appid": 1, "name": "Alpha", "players_2weeks": players}},
            )

        argv = [
            "analyze.py",
            "--directory",
            self.directory,
            "movers",
            "-n",
            "1",
            "--before",
            "2018-01-01",
            "--after",
            "2018-01-03",
        ]
        stdout = io.StringIO()
        stderr = io.StringIO()
        with mock.patch.object(sys, "argv", argv), mock.patch(
            "analyze.load_snapshot", wraps=analyze.load_snapshot
        ) as load, redirect_stdout(stdout), redirect_stderr(stderr):
            analyze.main()

        self.assert_loaded_dates(load, ["20180101", "20180103"])
        self.assertIn("(20180101 -> 20180103 (2 days))", stdout.getvalue())
        self.assertIn("+10", stdout.getvalue())
        self.assertNotIn("999", stdout.getvalue())
        self.assertEqual(stderr.getvalue(), "")

    def test_mover_date_validation(self):
        self.write_snapshot("20180101", {})
        self.write_snapshot("20180103", {})
        snapshots = analyze.snapshot_paths(self.directory)
        cases = (
            ({"before": "20180101"}, "Use --before and --after together."),
            (
                {"before": "20180103", "after": "20180101"},
                "--before must be earlier than --after.",
            ),
            (
                {"before": "20180102", "after": "20180103"},
                "No snapshot found for: 20180102.",
            ),
            (
                {"before": "01/01/2018", "after": "20180103"},
                "Invalid snapshot date '01/01/2018'",
            ),
        )

        for kwargs, message in cases:
            with self.subTest(kwargs=kwargs):
                with self.assertRaises(ValueError) as raised:
                    analyze.select_mover_snapshots(snapshots, **kwargs)
                self.assertIn(message, str(raised.exception))

    def test_track_reads_history_and_skips_missing_games(self):
        self.write_snapshot(
            "20180101",
            {
                "1": {
                    "appid": 1,
                    "name": "Alpha",
                    "owners": 100,
                    "players_2weeks": 10,
                    "price": None,
                }
            },
        )
        self.write_snapshot("20180102", {})
        self.write_snapshot(
            "20180103",
            {"1": {"appid": 1, "name": "Alpha", "score_rank": "", "tags": []}},
        )

        with mock.patch("analyze.load_snapshot", wraps=analyze.load_snapshot) as load:
            stdout, stderr = self.run_command(analyze.cmd_track, appid=1)

        self.assert_loaded_dates(load, ["20180101", "20180102", "20180103"])
        self.assertEqual(stderr, "")
        lines = stdout.splitlines()
        self.assertEqual(len(lines), 3)
        self.assertIn("20180101", lines[1])
        self.assertIn("20180103", lines[2])
        self.assertNotIn("20180102", stdout)
        self.assertTrue(lines[2].endswith(f"{0:>15,} {0:>15,}"))

    def test_movers_with_no_common_games_has_empty_results(self):
        self.write_snapshot(
            "20180101",
            {"1": {"appid": 1, "name": "Old", "players_2weeks": 1}},
        )
        self.write_snapshot(
            "20180102",
            {"2": {"appid": 2, "name": "New", "players_2weeks": 2}},
        )

        stdout, stderr = self.run_command(
            analyze.cmd_movers, n=5, before=None, after=None
        )

        self.assertEqual(stderr, "")
        self.assertEqual(len(stdout.splitlines()), 2)
        self.assertNotIn("Old", stdout)
        self.assertNotIn("New", stdout)

    def test_empty_and_single_snapshot_errors(self):
        with self.assertRaises(SystemExit) as raised:
            analyze.cmd_top(Namespace(directory=self.directory, n=10))
        self.assertEqual(raised.exception.code, "No snapshots found.")

        with self.assertRaises(SystemExit) as raised:
            analyze.cmd_track(Namespace(directory=self.directory, appid=1))
        self.assertEqual(raised.exception.code, "No snapshots found.")

        with self.assertRaises(SystemExit) as raised:
            analyze.cmd_movers(
                Namespace(directory=self.directory, n=10, before=None, after=None)
            )
        self.assertEqual(raised.exception.code, "Need at least two snapshots.")

        self.write_snapshot("20180101", {})
        with self.assertRaises(SystemExit) as raised:
            analyze.cmd_movers(
                Namespace(directory=self.directory, n=10, before=None, after=None)
            )
        self.assertEqual(raised.exception.code, "Need at least two snapshots.")


if __name__ == "__main__":
    unittest.main()
