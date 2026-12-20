import json
import os
import stat
import tempfile

import main


def make_api(tmp_path, monkeypatch, seed_config=None):
    cfg_path = tmp_path / "config.json"
    cfg_path.write_text(json.dumps(seed_config or {}), encoding="utf-8")
    monkeypatch.setattr(main, "CONFIG_PATH", cfg_path)
    monkeypatch.setattr(main, "MEMORY_PATH", tmp_path / "memory.json")
    monkeypatch.setattr(main, "CACHE_PATH", tmp_path / "cache.json")
    monkeypatch.setattr(main, "ALWAYS_ON_SKILL", tmp_path / "SKILL.md")
    monkeypatch.setattr(main, "IMAGE_OUTPUT_DIR", tmp_path / "images")
    api = main.Api()
    api._full_access_enabled = lambda: False
    api._proxy_status = lambda: {"on": False, "models": 0}
    return api


def fake_cli(tmp_path, body):
    path = tmp_path / "draw-things-cli"
    path.write_text("#!/bin/sh\n" + body, encoding="utf-8")
    path.chmod(path.stat().st_mode | stat.S_IXUSR)
    return path


def no_cli(monkeypatch):
    monkeypatch.setenv("DRAW_THINGS_CLI", "")
    monkeypatch.setattr(main.shutil, "which", lambda name: None)
    monkeypatch.setattr(main, "DRAW_THINGS_PATHS", ())


def test_get_image_models_no_cli(tmp_path, monkeypatch):
    no_cli(monkeypatch)
    api = make_api(tmp_path, monkeypatch)
    r = api.get_image_models()
    assert r["success"] is True
    assert r["models"] == []
    assert r["count"] == 0


def test_get_image_models_with_cli(tmp_path, monkeypatch):
    cli = fake_cli(tmp_path, "exit 0\n")
    monkeypatch.setenv("DRAW_THINGS_CLI", str(cli))
    api = make_api(tmp_path, monkeypatch)
    api._available_image_models = lambda: ["a.ckpt", "b.ckpt"]
    r = api.get_image_models()
    assert r["success"] is True
    assert r["models"] == ["a.ckpt", "b.ckpt"]
    assert r["count"] == 2


def test_list_loras_empty_when_missing(tmp_path, monkeypatch):
    api = make_api(tmp_path, monkeypatch)
    # point lora config to a non-existent file
    monkeypatch.setattr(main, "LORA_CONFIG_PATH", tmp_path / "nope.json")
    api._lora_config_path = lambda: tmp_path / "nope.json"
    r = api.list_loras()
    assert r["success"] is True
    assert r["loras"] == []
    assert r["count"] == 0


def test_list_loras_reads_file(tmp_path, monkeypatch):
    cfg_lora = tmp_path / "custom_lora.json"
    cfg_lora.write_text(json.dumps([
        {"name": "Yarn", "file": "yarn_lora_f16.ckpt", "version": "flux2_4b", "prefix": "Y4RN_ART"},
        {"file": "other.ckpt", "version": "sdxlBase"},
    ]), encoding="utf-8")
    api = make_api(tmp_path, monkeypatch)
    api._lora_config_path = lambda: cfg_lora
    r = api.list_loras()
    assert r["success"] is True
    assert r["count"] == 2
    assert r["loras"][0]["name"] == "Yarn"
    assert r["loras"][0]["file"] == "yarn_lora_f16.ckpt"
    assert r["loras"][0]["version"] == "flux2_4b"
    assert r["loras"][0]["prefix"] == "Y4RN_ART"
    assert r["loras"][1]["name"] == "other.ckpt"


def test_list_loras_configurable_via_config(tmp_path, monkeypatch):
    cfg_lora = tmp_path / "custom.json"
    cfg_lora.write_text(json.dumps([{"file": "x.ckpt", "version": "flux2_4b"}]), encoding="utf-8")
    api = make_api(tmp_path, monkeypatch, seed_config={"lora_config_path": str(cfg_lora)})
    r = api.list_loras()
    assert r["count"] == 1
    assert r["loras"][0]["file"] == "x.ckpt"


def test_list_loras_configurable_via_env(tmp_path, monkeypatch):
    cfg_lora = tmp_path / "env_lora.json"
    cfg_lora.write_text(json.dumps([{"file": "y.ckpt", "version": "flux2_4b"}]), encoding="utf-8")
    monkeypatch.setenv("DRAW_THINGS_LORA_CONFIG", str(cfg_lora))
    api = make_api(tmp_path, monkeypatch)
    r = api.list_loras()
    assert r["count"] == 1
    assert r["loras"][0]["file"] == "y.ckpt"


def test_lora_config_path_default(tmp_path, monkeypatch):
    api = make_api(tmp_path, monkeypatch)
    p = api._lora_config_path()
    assert str(p).endswith("custom_lora.json")


def test_list_gallery_empty(tmp_path, monkeypatch):
    api = make_api(tmp_path, monkeypatch)
    r = api.list_gallery()
    assert r["success"] is True
    assert r["items"] == []
    assert r["count"] == 0


def test_list_gallery_lists_images(tmp_path, monkeypatch):
    api = make_api(tmp_path, monkeypatch)
    out = tmp_path / "images"
    out.mkdir(parents=True, exist_ok=True)
    (out / "a.png").write_bytes(b"x")
    (out / "b.txt").write_text("no", encoding="utf-8")
    r = api.list_gallery()
    assert r["success"] is True
    assert r["count"] == 1
    assert r["items"][0]["name"] == "a.png"


def test_gallery_thumbnail_sizing_is_css_only():
    html = main.HTML
    assert "grid-auto-rows:max-content" in html
    assert "aspect-ratio:1/1" in html
    assert "gridAutoRows" not in html


def test_get_gallery_image_ok(tmp_path, monkeypatch):
    api = make_api(tmp_path, monkeypatch)
    out = tmp_path / "images"
    out.mkdir(parents=True, exist_ok=True)
    img = out / "pic.png"
    img.write_bytes(b"\x89PNG\r\n\x1a\n")
    r = api.get_gallery_image(str(img))
    assert r["success"] is True
    assert r["data_url"].startswith("data:image/png;base64,")
    assert r["path"] == str(img.resolve())


def test_get_gallery_image_missing(tmp_path, monkeypatch):
    api = make_api(tmp_path, monkeypatch)
    r = api.get_gallery_image(str(tmp_path / "nope.png"))
    assert r["success"] is False


def test_delete_gallery_image_ok(tmp_path, monkeypatch):
    api = make_api(tmp_path, monkeypatch)
    out = tmp_path / "images"
    out.mkdir(parents=True, exist_ok=True)
    img = out / "del.png"
    img.write_bytes(b"x")
    r = api.delete_gallery_image(str(img))
    assert r["success"] is True
    assert not img.exists()


def test_delete_gallery_image_refuses_outside(tmp_path, monkeypatch):
    api = make_api(tmp_path, monkeypatch)
    outside = tmp_path / "outside.png"
    outside.write_bytes(b"x")
    r = api.delete_gallery_image(str(outside))
    assert r["success"] is False
    assert outside.exists()


def test_generate_image_advanced_empty_prompt(tmp_path, monkeypatch):
    cli = fake_cli(tmp_path, "exit 0\n")
    monkeypatch.setenv("DRAW_THINGS_CLI", str(cli))
    api = make_api(tmp_path, monkeypatch)
    r = api.generate_image_advanced({"prompt": ""})
    assert r["success"] is False
    assert "Empty prompt" in r["message"]


def test_generate_image_advanced_no_cli(tmp_path, monkeypatch):
    no_cli(monkeypatch)
    api = make_api(tmp_path, monkeypatch)
    r = api.generate_image_advanced({"prompt": "a tree"})
    assert r["success"] is False
    assert "not found" in r["message"].lower() or "CLI" in r["message"]


def test_generate_image_advanced_success(tmp_path, monkeypatch):
    log = tmp_path / "args.txt"
    cli = fake_cli(tmp_path, 'printf "%s\\n" "$@" > "' + str(log) + '"\nout=""\nwhile [ $# -gt 0 ]; do\n  if [ "$1" = "--output" ]; then out="$2"; shift 2; else shift; fi\ndone\nprintf "png" > "$out"\n')
    monkeypatch.setenv("DRAW_THINGS_CLI", str(cli))
    api = make_api(tmp_path, monkeypatch)
    api._available_image_models = lambda: ["m.ckpt"]
    r = api.generate_image_advanced({"prompt": "a cat", "model": "m.ckpt", "width": 256, "height": 256, "steps": 4, "seed": 7})
    assert r["success"] is True
    assert r["path"].endswith(".png")
    assert os.path.isfile(r["path"])
    args = log.read_text()
    assert "a cat" in args
    assert "m.ckpt" in args
    assert "--width" in args
    assert "--seed" in args


def test_generate_image_advanced_img2img_and_lora(tmp_path, monkeypatch):
    log = tmp_path / "args.txt"
    cli = fake_cli(tmp_path, 'printf "%s\\n" "$@" > "' + str(log) + '"\nout=""\nwhile [ $# -gt 0 ]; do\n  if [ "$1" = "--output" ]; then out="$2"; shift 2; else shift; fi\ndone\nprintf "png" > "$out"\n')
    monkeypatch.setenv("DRAW_THINGS_CLI", str(cli))
    api = make_api(tmp_path, monkeypatch)
    inp = tmp_path / "in.png"
    inp.write_bytes(b"x")
    r = api.generate_image_advanced({
        "prompt": "a cat",
        "image": str(inp),
        "strength": 0.4,
        "lora_file": "l.ckpt",
        "lora_weight": 0.9,
        "lora_version": "flux2_4b",
        "negative_prompt": "blurry",
    })
    assert r["success"] is True
    args = log.read_text()
    assert "--image" in args
    assert str(inp) in args
    assert "--strength" in args
    assert "0.4" in args
    assert "--config-json" in args
    assert "l.ckpt" in args
    assert "--negative-prompt" in args
    assert "blurry" in args


def test_generate_image_advanced_cli_error(tmp_path, monkeypatch):
    cli = fake_cli(tmp_path, 'echo "boom" >&2\nexit 3\n')
    monkeypatch.setenv("DRAW_THINGS_CLI", str(cli))
    api = make_api(tmp_path, monkeypatch)
    r = api.generate_image_advanced({"prompt": "a tree"})
    assert r["success"] is False
    assert "code 3" in r["message"]


def test_enqueue_and_job_lifecycle(tmp_path, monkeypatch):
    cli = fake_cli(tmp_path, 'out=""\nwhile [ $# -gt 0 ]; do\n  if [ "$1" = "--output" ]; then out="$2"; shift 2; else shift; fi\ndone\nprintf "png" > "$out"\n')
    monkeypatch.setenv("DRAW_THINGS_CLI", str(cli))
    api = make_api(tmp_path, monkeypatch)
    api._available_image_models = lambda: ["m.ckpt"]

    r = api.enqueue_image_job({"prompt": "a dog", "model": "m.ckpt"})
    assert r["success"] is True
    job_id = r["job_id"]
    assert r["status"] == "queued"

    import time
    for _ in range(50):
        jr = api.get_image_job(job_id)
        if jr["job"]["status"] in ("done", "error"):
            break
        time.sleep(0.1)
    jr = api.get_image_job(job_id)
    assert jr["success"] is True
    assert jr["job"]["status"] == "done"
    assert jr["job"]["result"]["success"] is True

    jl = api.list_image_jobs()
    assert jl["success"] is True
    assert any(j["id"] == job_id for j in jl["jobs"])

    missing = api.get_image_job("nope")
    assert missing["success"] is False


def test_cancel_running_job(tmp_path, monkeypatch):
    # CLI that sleeps long enough to be cancelled.
    cli = fake_cli(tmp_path, 'sleep 5\nout=""\nwhile [ $# -gt 0 ]; do\n  if [ "$1" = "--output" ]; then out="$2"; shift 2; else shift; fi\ndone\nprintf "png" > "$out"\n')
    monkeypatch.setenv("DRAW_THINGS_CLI", str(cli))
    api = make_api(tmp_path, monkeypatch)
    api._available_image_models = lambda: ["m.ckpt"]

    r = api.enqueue_image_job({"prompt": "a dog", "model": "m.ckpt"})
    assert r["success"] is True
    job_id = r["job_id"]

    import time
    # wait until running
    for _ in range(50):
        jr = api.get_image_job(job_id)
        if jr["job"]["status"] == "running":
            break
        time.sleep(0.1)
    jr = api.get_image_job(job_id)
    assert jr["job"]["status"] == "running", jr["job"]["status"]

    cr = api.cancel_image_job(job_id)
    assert cr["success"] is True

    for _ in range(50):
        jr = api.get_image_job(job_id)
        if jr["job"]["status"] in ("cancelled", "done", "error"):
            break
        time.sleep(0.1)
    jr = api.get_image_job(job_id)
    assert jr["job"]["status"] == "cancelled", jr["job"]["status"]


def test_job_state_is_per_instance(tmp_path, monkeypatch):
    cli = fake_cli(tmp_path, 'out=""\nwhile [ $# -gt 0 ]; do\n  if [ "$1" = "--output" ]; then out="$2"; shift 2; else shift; fi\ndone\nprintf "png" > "$out"\n')
    monkeypatch.setenv("DRAW_THINGS_CLI", str(cli))
    api1 = make_api(tmp_path, monkeypatch)
    api2 = make_api(tmp_path, monkeypatch)
    api1._available_image_models = lambda: ["m.ckpt"]
    api2._available_image_models = lambda: ["m.ckpt"]
    r = api1.enqueue_image_job({"prompt": "hi", "model": "m.ckpt"})
    assert api1.get_image_job(r["job_id"])["success"] is True

    # Wait for the worker so it finishes inside this test, not after it.
    import time
    for _ in range(50):
        jr = api1.get_image_job(r["job_id"])
        if jr["job"]["status"] in ("done", "error"):
            break
        time.sleep(0.1)
    assert jr["job"]["status"] == "done"
    assert api2.get_image_job(r["job_id"])["success"] is False
    assert api2.list_image_jobs()["jobs"] == []


def test_list_gallery_skips_appledouble_files(tmp_path, monkeypatch):
    api = make_api(tmp_path, monkeypatch)
    out = tmp_path / "images"
    out.mkdir(parents=True, exist_ok=True)
    (out / "a.png").write_bytes(b"x")
    (out / "._a.png").write_bytes(b"x")
    (out / "._a.json").write_text("{}", encoding="utf-8")
    r = api.list_gallery()
    assert r["success"] is True
    assert r["count"] == 1
    assert [i["name"] for i in r["items"]] == ["a.png"]


def test_preview_button_row_wraps():
    html = main.HTML
    assert "flex-wrap:wrap" in html
    assert "btn-preview-settings" in html


def test_gallery_path_safety_refuses_outside(tmp_path, monkeypatch):
    api = make_api(tmp_path, monkeypatch)
    outside = tmp_path / "secret.png"
    outside.write_bytes(b"x")

    assert api.get_gallery_image(str(outside))["success"] is False
    assert api.get_image_params(str(outside))["success"] is False
    assert api.delete_gallery_image(str(outside))["success"] is False
    assert outside.exists()


def test_gallery_path_safety_allows_inside(tmp_path, monkeypatch):
    api = make_api(tmp_path, monkeypatch)
    out = tmp_path / "images"
    out.mkdir(parents=True, exist_ok=True)
    inside = out / "a.png"
    inside.write_bytes(b"x")
    inside.with_suffix(".json").write_text(json.dumps({"seed": 7}), encoding="utf-8")

    assert api.get_gallery_image(str(inside))["success"] is True
    assert api.get_image_params(str(inside))["params"]["seed"] == 7
    assert api.delete_gallery_image(str(inside))["success"] is True
    assert not inside.exists()
