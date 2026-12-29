from pathlib import Path

import yaml

FILE = Path(__file__).resolve().parents[1] / ".github" / "workflows" / "site.yml"
JOB = yaml.safe_load(FILE.read_text(encoding="utf-8"))["jobs"]["site"]


def position(text):
    found = [i for i, step in enumerate(JOB["steps"]) if text in str(step)]
    assert len(found) == 1, (text, found)
    return found[0]


def test_bets_are_announced_after_the_deploy():
    assert position("notify_bets.py") > position("pages deploy")


def test_a_failed_data_update_is_reported_even_if_a_later_step_fails():
    step = JOB["steps"][position("Data update failed")]
    assert "!cancelled()" in step["if"]


def test_only_main_is_deployed():
    assert JOB["if"] == "github.ref == 'refs/heads/main'"
