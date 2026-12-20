import main


class RecWindow:
    def create_confirmation_dialog(self, title, message):
        return True

    def evaluate_js(self, js):
        pass


def test_confirm_pending_matching_id():
    old = main.main_window
    main.main_window = RecWindow()
    try:
        api = main.Api()
        api._full_access_enabled = lambda: False
        r = api.run_command("echo hello")
        assert r["needs_confirmation"] is True
        pid = r["pending_id"]
        c = api.confirm_pending(pid)
        assert c["success"] is True
        assert "hello" in c["output"]
        assert api.pending_action is None
    finally:
        main.main_window = old


def test_confirm_pending_mismatched_id():
    old = main.main_window
    main.main_window = RecWindow()
    try:
        api = main.Api()
        api._full_access_enabled = lambda: False
        r = api.run_command("echo hello")
        pid = r["pending_id"]
        # overwrite pending with another action
        r2 = api.run_command("echo world")
        assert r2["pending_id"] != pid
        c = api.confirm_pending(pid)
        assert c["success"] is False
        assert "changed" in c["message"].lower() or "expired" in c["message"].lower()
        assert api.pending_action is not None
    finally:
        main.main_window = old


def test_cancel_pending_matching_id():
    old = main.main_window
    main.main_window = RecWindow()
    try:
        api = main.Api()
        api._full_access_enabled = lambda: False
        r = api.run_command("echo hello")
        pid = r["pending_id"]
        c = api.cancel_pending(pid)
        assert c["success"] is True
        assert api.pending_action is None
    finally:
        main.main_window = old


def test_cancel_pending_mismatched_id():
    old = main.main_window
    main.main_window = RecWindow()
    try:
        api = main.Api()
        api._full_access_enabled = lambda: False
        r = api.run_command("echo hello")
        pid = r["pending_id"]
        r2 = api.run_command("echo world")
        assert r2["pending_id"] != pid
        c = api.cancel_pending(pid)
        assert c["success"] is False
        assert api.pending_action is not None
    finally:
        main.main_window = old
