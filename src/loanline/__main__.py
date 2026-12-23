"""loanline fetch: download the public loan log. loanline run: analyse it, test the rules, write the papers and the page."""

import argparse
import json
import logging
import sys
from pathlib import Path

import yaml

from . import acceptance, charts, findings, paperwork, site, source
from .policy import FIRST_DRAFT, PACK, Policy, caught, decide

log = logging.getLogger("loanline")


def study(c, cfg: dict) -> dict:
    policy = Policy(**cfg["policy"])
    wrong = [t.code for t in PACK if decide(t.loan, policy) != t.expect]
    if wrong:
        raise ValueError(f"the test pack disagrees with the policy in config.yml: {wrong}")
    full, draft = caught(PACK, policy), caught(PACK[:FIRST_DRAFT], policy)
    return {
        "outcomes": findings.outcomes(c), "time_split": findings.time_split(c), "send_backs": findings.send_backs(c),
        "what_if": findings.what_if(c, cfg["seed"]), "timer": findings.timer(c),
        "reminder": findings.reminder(c, cfg["reminder_days"], cfg["reminder_share"], str(cfg["split"])),
        "acceptance": acceptance.run(c),
        "pack": {"bugs": len(full), "cases": len(PACK), "found": sum(map(bool, full.values())), "draft_cases": FIRST_DRAFT,
                 "draft_found": sum(map(bool, draft.values())), "by": full},
    }


def run(root: Path) -> dict:
    cfg = yaml.safe_load((root / "config.yml").read_text(encoding="utf-8"))
    path = root / cfg["log"]["file"]
    if not path.exists():
        raise ValueError("the loan log is not here yet: run 'loanline fetch' first")
    events, apps = source.read(path)
    c = source.connect(events, apps)
    log.info("%s steps in %s applications", f"{len(events):,}", f"{len(apps):,}")
    found = study(c, cfg)
    (root / "results").mkdir(exist_ok=True)
    (root / "results" / "summary.json").write_text(json.dumps(found, indent=1, default=str) + "\n", encoding="utf-8", newline="\n")
    backlog = paperwork.write(root / "requirements", found)
    charts.draw(found, root / "assets")
    site.write_page(root / "docs" / "index.html", site.page_data(c, cfg, found, backlog))
    for r in found["acceptance"]:
        log.info("%s %s: %s of %s break it", r["code"], "pass" if r["passed"] else "FAIL", f"{r['broken']:,}", f"{r['tested']:,}")
    pack = found["pack"]
    log.info("the test pack finds %d of %d planted bugs; its first %d cases find %d", pack["found"], pack["bugs"], FIRST_DRAFT, pack["draft_found"])
    return found


def main() -> None:
    p = argparse.ArgumentParser(prog="loanline", description=__doc__)
    p.add_argument("command", choices=["fetch", "run"])
    p.add_argument("--root", type=Path, default=Path.cwd(), help="folder with config.yml")
    a = p.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s", stream=sys.stdout)
    logging.getLogger("matplotlib").setLevel(logging.WARNING)
    try:
        if a.command == "fetch":
            cfg = yaml.safe_load((a.root / "config.yml").read_text(encoding="utf-8"))["log"]
            source.fetch(cfg["url"], cfg["md5"], a.root / cfg["file"])
            log.info("the loan log is ready")
        else:
            run(a.root)
    except (OSError, ValueError) as e:
        log.error("%s", e)
        sys.exit(1)


if __name__ == "__main__":
    main()
