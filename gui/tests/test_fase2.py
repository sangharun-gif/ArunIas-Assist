import shutil
import tempfile
from pathlib import Path

import main


def test_read_files_method():
    d = Path(tempfile.mkdtemp(prefix="ai-agent-f2-", dir="/tmp"))
    try:
        (d / "a.txt").write_text("alpha", encoding="utf-8")
        (d / "b.txt").write_text("beta", encoding="utf-8")
        api = main.Api()
        r = api.read_files([str(d / "a.txt"), str(d / "b.txt")])
        assert r["success"] is True
        assert r["files"][str(d / "a.txt")] == "alpha"
        assert r["files"][str(d / "b.txt")] == "beta"
    finally:
        shutil.rmtree(d, ignore_errors=True)


def test_read_files_command():
    d = Path(tempfile.mkdtemp(prefix="ai-agent-f2-", dir="/tmp"))
    try:
        (d / "a.txt").write_text("alpha", encoding="utf-8")
        (d / "b.txt").write_text("beta", encoding="utf-8")
        api = main.Api()
        api._full_access_enabled = lambda: False
        r = api.run_query(f"read files {d / 'a.txt'},{d / 'b.txt'}")
        assert r["success"] is True
        assert "alpha" in r["output"]
        assert "beta" in r["output"]
    finally:
        shutil.rmtree(d, ignore_errors=True)


def test_run_tests_pass():
    d = Path(tempfile.mkdtemp(prefix="ai-agent-f2-", dir="/tmp"))
    try:
        (d / "test_ok.py").write_text("def test_ok():\n    assert 1 + 1 == 2\n", encoding="utf-8")
        api = main.Api()
        r = api.run_tests(str(d))
        assert r["success"] is True
        assert "passed" in r["output"]
    finally:
        shutil.rmtree(d, ignore_errors=True)


def test_run_tests_fail():
    d = Path(tempfile.mkdtemp(prefix="ai-agent-f2-", dir="/tmp"))
    try:
        (d / "test_bad.py").write_text("def test_bad():\n    assert 1 == 2\n", encoding="utf-8")
        api = main.Api()
        r = api.run_tests(str(d))
        assert r["success"] is False
        assert "failed" in r["output"].lower() or "error" in r["output"].lower()
    finally:
        shutil.rmtree(d, ignore_errors=True)


def test_run_tests_no_tests():
    d = Path(tempfile.mkdtemp(prefix="ai-agent-f2-", dir="/tmp"))
    try:
        api = main.Api()
        r = api.run_tests(str(d))
        assert r["success"] is True
        assert r["message"] == "No tests found"
    finally:
        shutil.rmtree(d, ignore_errors=True)


def test_write_file_preview():
    d = Path(tempfile.mkdtemp(prefix="ai-agent-f2-", dir="/tmp"))
    try:
        path = d / "note.txt"
        path.write_text("old line\n", encoding="utf-8")
        api = main.Api()
        captured = {}

        def fake_confirm(message):
            captured["message"] = message
            return False

        api._agent_confirm = fake_confirm
        r = api._agent_execute_tool("write_file", {"path": str(path), "content": "new line\n"})
        assert r.get("error") == "Cancelled by user"
        assert "old line" in captured["message"] or "new line" in captured["message"]
        assert path.read_text(encoding="utf-8") == "old line\n"
    finally:
        shutil.rmtree(d, ignore_errors=True)


def test_apply_patch_success():
    import shutil, tempfile, pathlib
    d = pathlib.Path(tempfile.mkdtemp(prefix="ai-agent-patch-", dir="/tmp"))
    try:
        (d / "a.py").write_text("def value():\n    return 1\n", encoding="utf-8")
        (d / "test_a.py").write_text("from a import value\ndef test_value():\n    assert value() == 2\n", encoding="utf-8")
        api = main.Api()
        api._full_access_enabled = lambda: False
        patch = """--- a.py
+++ a.py
@@ -1,2 +1,2 @@
 def value():
-    return 1
+    return 2
"""
        r = api.apply_patch(str(d / "a.py"), patch, str(d))
        assert r["success"] is True
        assert (d / "a.py").read_text(encoding="utf-8").strip().endswith("return 2")
    finally:
        shutil.rmtree(d, ignore_errors=True)


def test_apply_patch_rollback_on_test_failure():
    import shutil, tempfile, pathlib
    d = pathlib.Path(tempfile.mkdtemp(prefix="ai-agent-patch-", dir="/tmp"))
    try:
        (d / "a.py").write_text("def value():\n    return 2\n", encoding="utf-8")
        (d / "test_a.py").write_text("from a import value\ndef test_value():\n    assert value() == 2\n", encoding="utf-8")
        api = main.Api()
        api._full_access_enabled = lambda: False
        patch = """--- a.py
+++ a.py
@@ -1,2 +1,2 @@
 def value():
-    return 2
+    return 3
"""
        r = api.apply_patch(str(d / "a.py"), patch, str(d))
        assert r["success"] is False
        assert r.get("rolled_back") is True
        assert (d / "a.py").read_text(encoding="utf-8").strip().endswith("return 2")
    finally:
        shutil.rmtree(d, ignore_errors=True)


def test_apply_patch_protected_path():
    api = main.Api()
    api._full_access_enabled = lambda: False
    r = api.apply_patch("/bin/ls", "--- a\n+++ b\n", "/tmp")
    assert r["success"] is False
    assert "Protected" in r["message"]


def test_apply_multi_patch_protected_path():
    api = main.Api()
    api._full_access_enabled = lambda: False
    r = api.apply_multi_patch("--- a\n+++ b\n", "/bin", "/tmp")
    assert r["success"] is False
    assert "Protected" in r["message"]


def test_agent_apply_patch_requires_confirmation():
    api = main.Api()
    captured = {}

    def fake_confirm(message):
        captured["message"] = message
        return False

    api._agent_confirm = fake_confirm
    r = api._agent_execute_tool("apply_patch", {"path": "/tmp/a.py", "patch": "x", "test_path": "/tmp"})
    assert r.get("error") == "Cancelled by user"
    assert "Apply patch" in captured["message"]


def test_agent_apply_multi_patch_requires_confirmation():
    api = main.Api()
    captured = {}

    def fake_confirm(message):
        captured["message"] = message
        return False

    api._agent_confirm = fake_confirm
    r = api._agent_execute_tool("apply_multi_patch", {"patch": "x", "path": "/tmp", "test_path": "/tmp"})
    assert r.get("error") == "Cancelled by user"
    assert "multi-file" in captured["message"]


def test_apply_multi_patch_success():
    import shutil, tempfile, pathlib
    d = pathlib.Path(tempfile.mkdtemp(prefix="ai-agent-multipatch-", dir="/tmp"))
    try:
        (d / "a.py").write_text("def a():\n    return 1\n", encoding="utf-8")
        (d / "b.py").write_text("def b():\n    return 1\n", encoding="utf-8")
        (d / "test_ab.py").write_text("from a import a\nfrom b import b\ndef test_ab():\n    assert a() == 2\n    assert b() == 2\n", encoding="utf-8")
        api = main.Api()
        api._full_access_enabled = lambda: False
        patch = """diff --git a/a.py b/a.py
--- a/a.py
+++ b/a.py
@@ -1,2 +1,2 @@
 def a():
-    return 1
+    return 2
diff --git a/b.py b/b.py
--- a/b.py
+++ b/b.py
@@ -1,2 +1,2 @@
 def b():
-    return 1
+    return 2
"""
        r = api.apply_multi_patch(patch, str(d), str(d))
        assert r["success"] is True
        assert (d / "a.py").read_text(encoding="utf-8").strip().endswith("return 2")
        assert (d / "b.py").read_text(encoding="utf-8").strip().endswith("return 2")
    finally:
        shutil.rmtree(d, ignore_errors=True)


def test_apply_multi_patch_rollback_on_test_failure():
    import shutil, tempfile, pathlib
    d = pathlib.Path(tempfile.mkdtemp(prefix="ai-agent-multipatch-", dir="/tmp"))
    try:
        (d / "a.py").write_text("def a():\n    return 1\n", encoding="utf-8")
        (d / "b.py").write_text("def b():\n    return 1\n", encoding="utf-8")
        (d / "test_ab.py").write_text("from a import a\nfrom b import b\ndef test_ab():\n    assert a() == 2\n    assert b() == 2\n", encoding="utf-8")
        api = main.Api()
        api._full_access_enabled = lambda: False
        patch = """diff --git a/a.py b/a.py
--- a/a.py
+++ b/a.py
@@ -1,2 +1,2 @@
 def a():
-    return 1
+    return 2
diff --git a/b.py b/b.py
--- a/b.py
+++ b/b.py
@@ -1,2 +1,2 @@
 def b():
-    return 1
+    return 3
"""
        r = api.apply_multi_patch(patch, str(d), str(d))
        assert r["success"] is False
        assert r.get("rolled_back") is True
        assert (d / "a.py").read_text(encoding="utf-8").strip().endswith("return 1")
        assert (d / "b.py").read_text(encoding="utf-8").strip().endswith("return 1")
    finally:
        shutil.rmtree(d, ignore_errors=True)


def test_apply_multi_patch_malformed():
    import shutil, tempfile, pathlib
    d = pathlib.Path(tempfile.mkdtemp(prefix="ai-agent-malformed-", dir="/tmp"))
    try:
        (d / "a.py").write_text("def a():\n    return 1\n", encoding="utf-8")
        api = main.Api()
        api._full_access_enabled = lambda: False
        r = api.apply_multi_patch("this is not a patch", str(d), str(d))
        assert r["success"] is False
        assert (d / "a.py").read_text(encoding="utf-8").strip().endswith("return 1")
    finally:
        shutil.rmtree(d, ignore_errors=True)


def test_apply_multi_patch_partial_rollback():
    import shutil, tempfile, pathlib
    d = pathlib.Path(tempfile.mkdtemp(prefix="ai-agent-partial-", dir="/tmp"))
    try:
        (d / "a.py").write_text("def a():\n    return 1\n", encoding="utf-8")
        (d / "b.py").write_text("def b():\n    return 1\n", encoding="utf-8")
        (d / "test_ab.py").write_text("from a import a\nfrom b import b\ndef test_ab():\n    assert a() == 2\n    assert b() == 2\n", encoding="utf-8")
        api = main.Api()
        api._full_access_enabled = lambda: False
        # second hunk context is wrong, so patch should fail and roll back both files
        patch = """diff --git a/a.py b/a.py
--- a/a.py
+++ b/a.py
@@ -1,2 +1,2 @@
 def a():
-    return 1
+    return 2
diff --git a/b.py b/b.py
--- a/b.py
+++ b/b.py
@@ -1,2 +1,2 @@
 def b():
-    return 999
+    return 2
"""
        r = api.apply_multi_patch(patch, str(d), str(d))
        assert r["success"] is False
        assert (d / "a.py").read_text(encoding="utf-8").strip().endswith("return 1")
        assert (d / "b.py").read_text(encoding="utf-8").strip().endswith("return 1")
    finally:
        shutil.rmtree(d, ignore_errors=True)


def test_apply_patch_dry_run_does_not_modify_file():
    import tempfile, pathlib
    d = pathlib.Path(tempfile.mkdtemp(prefix="ai-agent-dry-", dir="/tmp"))
    try:
        (d / "a.py").write_text("def value():\n    return 1\n", encoding="utf-8")
        api = main.Api()
        api._full_access_enabled = lambda: False
        patch = "--- a.py\n+++ a.py\n@@ -1,2 +1,2 @@\n def value():\n-    return 1\n+    return 2\n"
        r = api.apply_patch(str(d / "a.py"), patch, str(d), dry_run=True)
        assert r.get("dry_run") is True
        assert (d / "a.py").read_text(encoding="utf-8").strip().endswith("return 1")
    finally:
        import shutil
        shutil.rmtree(d, ignore_errors=True)


def test_apply_multi_patch_dry_run_does_not_modify_files():
    import tempfile, pathlib, shutil
    d = pathlib.Path(tempfile.mkdtemp(prefix="ai-agent-drymulti-", dir="/tmp"))
    try:
        (d / "a.py").write_text("def a():\n    return 1\n", encoding="utf-8")
        api = main.Api()
        api._full_access_enabled = lambda: False
        patch = "--- a/a.py\n+++ b/a.py\n@@ -1,2 +1,2 @@\n def a():\n-    return 1\n+    return 2\n"
        r = api.apply_multi_patch(patch, str(d), str(d), dry_run=True)
        assert r.get("dry_run") is True
        assert (d / "a.py").read_text(encoding="utf-8").strip().endswith("return 1")
    finally:
        shutil.rmtree(d, ignore_errors=True)


def test_test_fix_loop_applies_patch_until_green():
    import tempfile, pathlib, shutil
    d = pathlib.Path(tempfile.mkdtemp(prefix="ai-agent-fixloop-", dir="/tmp"))
    try:
        (d / "a.py").write_text("def value():\n    return 1\n", encoding="utf-8")
        (d / "test_a.py").write_text("from a import value\ndef test_value():\n    assert value() == 2\n", encoding="utf-8")
        api = main.Api()
        api._full_access_enabled = lambda: False

        def provider(output):
            return ("--- a/a.py\n+++ b/a.py\n@@ -1,2 +1,2 @@\n"
                    " def value():\n-    return 1\n+    return 2\n")

        r = api.test_fix_loop(str(d), max_iterations=3, patch_provider=provider)
        assert r["success"] is True
        assert r["iterations"] == 2
    finally:
        shutil.rmtree(d, ignore_errors=True)
