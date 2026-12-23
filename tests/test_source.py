import hashlib

import pytest
from conftest import START, write_log

from loanline import source


def test_reads_every_step(tmp_path):
    write_log(tmp_path / "a.gz", [("clean", START), ("silent", START)])
    events, apps = source.read(tmp_path / "a.gz")
    assert len(apps) == 2 and len(events) == 9 + 7
    assert events["amount"].dropna().tolist() == [5000, 5000]
    assert events["moment"].iloc[0] == START


def test_an_empty_log_is_an_error(tmp_path):
    write_log(tmp_path / "a.gz", [])
    with pytest.raises(ValueError, match="no applications"):
        source.read(tmp_path / "a.gz")


def test_a_changed_file_is_refused(tmp_path):
    f = tmp_path / "x.gz"
    f.write_bytes(b"not the log")
    with pytest.raises(ValueError, match="not the expected file"):
        source.fetch("https://example.invalid", "0" * 32, f)
    source.fetch("https://example.invalid", hashlib.md5(b"not the log").hexdigest(), f)


def test_an_offer_keeps_its_id_and_maker(make):
    got = make("clean").sql("select offer, maker, sent, returned, accepted, closed from offers").fetchall()
    assert got == [("Offer_0", "maker", True, True, True, False)]
