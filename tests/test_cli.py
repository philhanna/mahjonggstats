from __future__ import annotations

from pathlib import Path
from shutil import copyfile

import pytest

from mahjonggstats.cli import main, validate_sort_option

from tests.conftest import TESTDATA


@pytest.mark.parametrize(
    "sort_opt,expect_error",
    [
        ("", False),
        ("GA", False),
        ("GD", False),
        ("NA", False),
        ("ND", False),
        ("AA", False),
        ("AD", False),
        ("G", False),
        ("N", False),
        ("A", False),
        ("nA", False),
        ("na", False),
        ("Y", True),
        ("XA", True),
        ("GU", True),
        ("ABC", True),
    ],
)
def test_validate_sort_option(sort_opt: str, expect_error: bool) -> None:
    if expect_error:
        with pytest.raises(ValueError):
            validate_sort_option(sort_opt)
    else:
        validate_sort_option(sort_opt)


@pytest.fixture
def history_file(tmp_path, monkeypatch) -> Path:
    """Run the CLI against a temporary home, even from an uninstalled checkout."""
    monkeypatch.setenv("HOME", str(tmp_path))
    monkeypatch.setenv("USERPROFILE", str(tmp_path))
    monkeypatch.setattr("importlib.metadata.version", lambda name: "1.0.0")
    path = tmp_path / ".local" / "share" / "gnome-mahjongg" / "history"
    path.parent.mkdir(parents=True)
    return path


def test_missing_history_produces_empty_summary(history_file, capsys) -> None:
    assert main([]) == 0
    captured = capsys.readouterr()
    assert captured.out == ""
    assert captured.err == ""


def test_level_names_take_priority_over_verbose(history_file, capsys) -> None:
    history_file.write_text(TESTDATA, encoding="utf-8")
    assert main(["--level-names", "--verbose"]) == 0
    captured = capsys.readouterr()
    assert captured.out.splitlines() == ["difficult", "easy", "ziggurat"]
    assert captured.err == ""


@pytest.mark.parametrize(
    "sort_option,expected",
    [
        ("gd", ["gamma", "beta", "alpha"]),
        ("N", ["alpha", "beta", "gamma"]),
        ("AD", ["beta", "alpha", "gamma"]),
        ("MA", ["beta", "gamma", "alpha"]),
    ],
)
def test_summary_sort_order(history_file, capsys, sort_option, expected) -> None:
    # Distinct counts, averages and minima give each sort a different order.
    history_file.write_text(
        "2022-08-01T12:00:00+0000 alpha 60\n"
        "2022-08-02T12:00:00+0000 beta 20\n"
        "2022-08-03T12:00:00+0000 beta 130\n"
        "2022-08-04T12:00:00+0000 gamma 50\n"
        "2022-08-05T12:00:00+0000 gamma 50\n"
        "2022-08-06T12:00:00+0000 gamma 50\n",
        encoding="utf-8",
    )
    assert main(["--sort", sort_option]) == 0
    lines = capsys.readouterr().out.splitlines()
    assert [line.split('"')[1] for line in lines] == expected


def test_verbose_partial_name_shows_five_fastest_games(history_file, capsys) -> None:
    # Regression for #23: the fastest games occur well after the first five.
    copyfile(Path(__file__).parent / "testdata" / "testdata23.txt", history_file)
    assert main(["-v", "-n", "DIFF"]) == 0
    output = capsys.readouterr().out
    assert output.strip().startswith('231 games at level "difficult"')
    scores = output.partition("top scores:")[2]
    assert [line.strip() for line in scores.splitlines() if line.strip()] == [
        "02:10 (2025-08-31)",
        "02:16 (2022-12-20)",
        "02:18 (2025-09-06)",
        "02:19 (2025-09-16)",
        "02:21 (2023-05-22)",
    ]


@pytest.mark.parametrize(
    "partial,message",
    [
        ("bogus", "No level found matching 'bogus'"),
        ("i", "'i' is ambiguous: difficult, ziggurat"),
    ],
)
def test_invalid_level_exits_with_error(history_file, capsys, partial, message) -> None:
    history_file.write_text(TESTDATA, encoding="utf-8")
    with pytest.raises(SystemExit) as exc:
        main(["--name", partial])
    assert exc.value.code == 1
    captured = capsys.readouterr()
    assert captured.out == ""
    assert captured.err.strip() == message
