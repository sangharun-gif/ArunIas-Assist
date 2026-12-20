import main


def test_always_on_status():
    api = main.Api()
    r = api.get_always_on_status()
    assert r["success"] is True
    assert "enabled" in r
    assert "exists" in r
    assert r["exists"] is True


def test_set_always_on_skill():
    api = main.Api()
    r = api.set_always_on_skill(True)
    assert r["success"] is True
    assert r["enabled"] is True
    r2 = api.get_always_on_status()
    assert r2["enabled"] is True
    # restore
    api.set_always_on_skill(False)


def test_append_always_on_skill():
    api = main.Api()
    r = api.append_always_on_skill("Test note from headless test.")
    assert r["success"] is True
    text = api.get_always_on_text()
    assert "Test note from headless test." in text


def test_get_always_on_text_nonempty():
    api = main.Api()
    text = api.get_always_on_text()
    assert isinstance(text, str)
    assert len(text) > 0
