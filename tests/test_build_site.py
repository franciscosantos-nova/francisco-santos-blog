import pytest

from scripts import build_site


@pytest.fixture
def folders(tmp_path, monkeypatch):
    """A build folder in a temporary place, and no real export."""
    build = tmp_path / "client"
    build.mkdir()
    (build / "index.html").write_text("shell", encoding="utf-8")
    monkeypatch.setattr(build_site, "BUILD_DIR", build)
    monkeypatch.setattr(build_site, "FAILED_DIR", tmp_path / "failed")
    for step in ("make_post_images", "make_profile_images", "make_web_images"):
        monkeypatch.setattr(build_site, step, lambda *args: None)
    monkeypatch.setattr(build_site, "export", lambda: None)
    return tmp_path


def test_pages_that_were_not_prerendered_explain_why_and_cannot_be_deployed(folders, capsys):
    assert build_site.main() == 1
    assert "reflex run" in capsys.readouterr().err
    assert not (folders / "client").exists()
    assert (folders / "failed" / "index.html").exists()


def test_the_reason_is_shown_even_if_the_folder_is_locked(folders, monkeypatch, capsys):
    """On Windows, an open dev server doesn't let the build folder be renamed."""

    def locked(self, target):
        raise PermissionError("in use")

    monkeypatch.setattr(build_site.Path, "rename", locked)
    assert build_site.main() == 1
    assert "reflex run" in capsys.readouterr().err
    assert not (folders / "client" / "index.html").exists()
