from __future__ import annotations

from mahjonggstats.adapters.file_history_loader import FileHistoryLoader


def test_load_skips_bad_records_and_preserves_file_order(tmp_path) -> None:
    path = tmp_path / "history"
    path.write_text(
        "2022-07-31T01:51:05-0400 easy 308\n"
        "  \n"
        "invalid-date broken 123\n"
        "2022-08-04T22:27:39-0400 incomplete\n"
        "2022-08-05T23:50:36-0400 invalid seconds\n"
        "2022-08-06T22:57:13-0400 difficult 218\n",
        encoding="utf-8",
    )

    records = FileHistoryLoader(filename=path).load()
    assert [(record.level_name, record.seconds) for record in records] == [
        ("easy", 308),
        ("difficult", 218),
    ]
