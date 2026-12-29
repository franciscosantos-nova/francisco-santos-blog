from my_site_kiko.utils import posts


def test_drafts_are_not_published(tmp_path, monkeypatch):
    for name, draft in (("ready", "false"), ("secret", "true")):
        (tmp_path / f"{name}.md").write_text(
            f"---\ntitle: {name}\ndate: 2027-01-01\ndraft: {draft}\n---\nText\n", encoding="utf-8"
        )
    monkeypatch.setattr(posts, "POSTS_DIR", tmp_path)
    assert [post.title for post in posts._load_all_posts()] == ["ready"]
