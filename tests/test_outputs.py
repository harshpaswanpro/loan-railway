import csv
import json
import re
from pathlib import Path

import pytest
import yaml
from conftest import START

from loanline import paperwork, site
from loanline.__main__ import study
from loanline.policy import PACK

ROOT = Path(__file__).parents[1]


@pytest.fixture
def ready(make):
    cfg = yaml.safe_load((ROOT / "config.yml").read_text(encoding="utf-8"))
    cfg |= {"trains": 4, "train_weeks": ["2016-01-04", "2016-01-05"]}
    c = make("clean", "loop", "skipped", "silent", "denied", ("silent", START.replace(month=9)))
    return c, cfg, study(c, cfg)


def test_papers_use_the_results(ready, tmp_path):
    _, _, found = ready
    backlog = paperwork.write(tmp_path / "requirements", found)
    text = (tmp_path / "requirements" / "BRD.md").read_text(encoding="utf-8")
    assert "1 of 2 loans that were sent back were paid with no new check recorded" in text
    assert all(s["code"] in text for s in backlog)
    with (tmp_path / "requirements" / "traceability.csv").open(encoding="utf-8") as f:
        tested = {r["test"] for r in csv.DictReader(f)}
    assert {c.code for c in PACK} <= tested


def test_a_test_without_a_requirement_is_an_error(ready):
    backlog = [s for s in paperwork.stories(ready[2]) if s["code"] != "US-06"]
    with pytest.raises(ValueError, match="UAT-11"):
        paperwork.trace(backlog)


def test_trains_carry_no_ids(ready):
    c, cfg, _ = ready
    got = site.trains(c, cfg["train_weeks"], 4, 1)
    assert len(got) == 4 and "App_" not in json.dumps(got)
    assert all(t["l"] and t["o"] in "PXS" for t in got)


def test_too_few_trains_is_an_error(ready):
    with pytest.raises(ValueError, match="only 5"):
        site.trains(ready[0], ready[1]["train_weeks"], 50, 1)


def test_page_is_one_safe_file(ready, tmp_path):
    c, cfg, found = ready
    backlog = paperwork.stories(found)
    backlog[0]["title"] = "</script><b>"
    site.write_page(tmp_path / "docs" / "index.html", site.page_data(c, cfg, found, backlog))
    page = (tmp_path / "docs" / "index.html").read_text(encoding="utf-8")
    assert page.count("</script>") == 1 and "/*DATA*/null" not in page
    assert not re.search(r"""(src|href)=["']https?://[^"']+\.(js|css)""", page)


def test_published_page_matches_the_published_results():
    page = (ROOT / "docs" / "index.html").read_text(encoding="utf-8")
    data = json.loads(re.search(r"^const D=(.*);$", page, re.M).group(1))
    found = json.loads((ROOT / "results" / "summary.json").read_text(encoding="utf-8"))
    for k in ("outcomes", "send_backs", "acceptance", "reminder"):
        assert data[k] == found[k]
