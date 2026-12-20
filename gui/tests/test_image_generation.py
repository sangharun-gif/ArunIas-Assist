import json
import os
import stat
from pathlib import Path

import main


def make_api(tmp_path, monkeypatch, seed_config: dict | None = None):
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


def patch_available_image_models(api, models: list[str]):
    api._available_image_models = lambda: list(models)


def fake_cli(tmp_path, body):
    path = tmp_path / "draw-things-cli"
    path.write_text("#!/bin/sh\n" + body, encoding="utf-8")
    path.chmod(path.stat().st_mode | stat.S_IXUSR)
    return path


def no_cli(monkeypatch):
    monkeypatch.setenv("DRAW_THINGS_CLI", "")
    monkeypatch.setattr(main.shutil, "which", lambda name: None)
    monkeypatch.setattr(main, "DRAW_THINGS_PATHS", ())


def test_generate_image_saves_file(tmp_path, monkeypatch):
    cli = fake_cli(
        tmp_path,
        'out=""\nwhile [ $# -gt 0 ]; do\n  if [ "$1" = "--output" ]; then out="$2"; shift 2; else shift; fi\ndone\nprintf "png" > "$out"\n',
    )
    monkeypatch.setenv("DRAW_THINGS_CLI", str(cli))
    api = make_api(tmp_path, monkeypatch)

    r = api.run_query("buat gambar a red cube on a table")

    assert r["success"] is True
    assert "Image saved:" in r["output"]
    assert r["image_path"].endswith(".png")
    assert os.path.isfile(r["image_path"])


def test_generate_image_passes_prompt_and_model(tmp_path, monkeypatch):
    log = tmp_path / "args.txt"
    cli = fake_cli(
        tmp_path,
        'printf "%s\\n" "$@" > "' + str(log) + '"\nout=""\nwhile [ $# -gt 0 ]; do\n  if [ "$1" = "--output" ]; then out="$2"; shift 2; else shift; fi\ndone\nprintf "png" > "$out"\n',
    )
    monkeypatch.setenv("DRAW_THINGS_CLI", str(cli))
    api = make_api(tmp_path, monkeypatch)
    (tmp_path / "config.json").write_text(json.dumps({"image_model": "sd_xl_base_1.0.ckpt"}), encoding="utf-8")

    r = api.run_query("buat gambar a blue cat")

    assert r["success"] is True
    args = log.read_text(encoding="utf-8")
    assert "a blue cat" in args
    assert "sd_xl_base_1.0.ckpt" in args
    assert "[draw things: sd_xl_base_1.0.ckpt]" in r["output"]


def test_generate_image_without_cli_gives_install_hint(tmp_path, monkeypatch):
    no_cli(monkeypatch)
    api = make_api(tmp_path, monkeypatch)

    r = api.run_query("buat gambar a tree")

    assert r["success"] is False
    assert "draw-things-cli" in r["output"]
    assert "brew install" in r["output"]


def test_generate_image_empty_prompt(tmp_path, monkeypatch):
    cli = fake_cli(tmp_path, "exit 0\n")
    monkeypatch.setenv("DRAW_THINGS_CLI", str(cli))
    api = make_api(tmp_path, monkeypatch)

    r = api.run_query("buat gambar")

    assert r["success"] is False
    assert "Empty prompt" in r["output"]


def test_generate_image_reports_cli_error(tmp_path, monkeypatch):
    cli = fake_cli(tmp_path, 'echo "model not found" >&2\nexit 3\n')
    monkeypatch.setenv("DRAW_THINGS_CLI", str(cli))
    api = make_api(tmp_path, monkeypatch)

    r = api.run_query("buat gambar a tree")

    assert r["success"] is False
    assert "code 3" in r["output"]
    assert "model not found" in r["output"]


def _set_image_model_via_run_query(tmp_path, monkeypatch, target_model: str | None):
    cli = fake_cli(tmp_path, "exit 0\n")
    monkeypatch.setenv("DRAW_THINGS_CLI", str(cli))
    api = make_api(tmp_path, monkeypatch, seed_config={})
    api.get_cached_answer = lambda *_a, **_k: None
    api.save_cached_answer = lambda *_a, **_k: None

    def run_query_as_model(q):
        return api.set_image_model(target_model)

    api.run_query = run_query_as_model
    return api, api.set_image_model(target_model)


def test_set_image_model_valid(tmp_path, monkeypatch):
    cli = fake_cli(tmp_path, "exit 0\n")
    monkeypatch.setenv("DRAW_THINGS_CLI", str(cli))
    api = make_api(tmp_path, monkeypatch)
    api._available_image_models = lambda: ["sd_xl_base_1.0_q6p_q8p.ckpt", "flux_2_klein_4b_q6p.ckpt"]

    r = api.set_image_model("sd_xl_base_1.0_q6p_q8p.ckpt")

    assert r["success"] is True
    assert "Model gambar diset ke" in r["message"]
    cfg = json.loads((tmp_path / "config.json").read_text(encoding="utf-8"))
    assert cfg["image_model"] == "sd_xl_base_1.0_q6p_q8p.ckpt"


def test_set_image_model_invalid(tmp_path, monkeypatch):
    cli = fake_cli(tmp_path, "exit 0\n")
    monkeypatch.setenv("DRAW_THINGS_CLI", str(cli))
    api = make_api(tmp_path, monkeypatch)
    api._available_image_models = lambda: ["sd_xl_base_1.0_q6p_q8p.ckpt", "flux_2_klein_4b_q6p.ckpt"]

    r = api.set_image_model("unknown_model.ckpt")

    assert r["success"] is False
    assert "Model tidak dikenal" in r["message"]
    assert "unknown_model.ckpt" in r["message"]


def test_set_image_model_unknown(tmp_path, monkeypatch):
    cli = fake_cli(tmp_path, "exit 0\n")
    monkeypatch.setenv("DRAW_THINGS_CLI", str(cli))
    api = make_api(tmp_path, monkeypatch)
    api._available_image_models = lambda: ["sd_xl_base_1.0_q6p_q8p.ckpt", "flux_2_klein_4b_q6p.ckpt"]

    r = api.set_image_model("not_downloaded.ckpt")

    assert r["success"] is False
    assert "Model tidak dikenal" in r["message"]


def test_set_image_model_short(tmp_path, monkeypatch):
    cli = fake_cli(tmp_path, "exit 0\n")
    monkeypatch.setenv("DRAW_THINGS_CLI", str(cli))
    api = make_api(tmp_path, monkeypatch)
    api._available_image_models = lambda: ["sd_xl_base_1.0_q6p_q8p.ckpt", "flux_2_klein_4b_q6p.ckpt"]

    r = api.set_image_model("x")

    assert r["success"] is False
    assert "Model tidak dikenal" in r["message"]


def test_set_image_model_empty(tmp_path, monkeypatch):
    cli = fake_cli(tmp_path, "exit 0\n")
    monkeypatch.setenv("DRAW_THINGS_CLI", str(cli))
    api = make_api(tmp_path, monkeypatch)
    api._available_image_models = lambda: ["sd_xl_base_1.0_q6p_q8p.ckpt"]

    r = api.set_image_model("")

    assert r["success"] is False
    assert "Berikan nama model" in r["message"]
    cfg = json.loads((tmp_path / "config.json").read_text(encoding="utf-8"))
    assert "image_model" not in cfg


def test_set_image_model_none_input(tmp_path, monkeypatch):
    cli = fake_cli(tmp_path, "exit 0\n")
    monkeypatch.setenv("DRAW_THINGS_CLI", str(cli))
    api = make_api(tmp_path, monkeypatch)
    api._available_image_models = lambda: ["sd_xl_base_1.0_q6p_q8p.ckpt"]

    r = api.set_image_model(None)

    assert r["success"] is False
    assert "Berikan nama model" in r["message"]


def test_set_image_model_with_space_and_quote(tmp_path, monkeypatch):
    cli = fake_cli(tmp_path, "exit 0\n")
    monkeypatch.setenv("DRAW_THINGS_CLI", str(cli))
    api = make_api(tmp_path, monkeypatch)
    api._available_image_models = lambda: ["sd_xl_base_1.0_q6p_q8p.ckpt", "flux_2_klein_4b_q6p.ckpt"]

    r = api.set_image_model('  "sd_xl_base_1.0_q6p_q8p.ckpt"  ')

    assert r["success"] is True
    cfg = json.loads((tmp_path / "config.json").read_text(encoding="utf-8"))
    assert cfg["image_model"] == "sd_xl_base_1.0_q6p_q8p.ckpt"


def test_set_image_model_leading_trailing_space(tmp_path, monkeypatch):
    _, r = _set_image_model_via_run_query(tmp_path, monkeypatch, "  flux_2_klein_4b_q6p.ckpt  ")

    assert r["success"] is True
    cfg = json.loads((tmp_path / "config.json").read_text(encoding="utf-8"))
    assert cfg["image_model"] == "flux_2_klein_4b_q6p.ckpt"


def test_set_image_model_quoted(tmp_path, monkeypatch):
    _, r = _set_image_model_via_run_query(tmp_path, monkeypatch, '"sd_xl_base_1.0_q6p_q8p.ckpt"')

    assert r["success"] is True
    cfg = json.loads((tmp_path / "config.json").read_text(encoding="utf-8"))
    assert cfg["image_model"] == "sd_xl_base_1.0_q6p_q8p.ckpt"


def test_set_image_model_via_run_query_explicit(tmp_path, monkeypatch):
    cli = fake_cli(tmp_path, "exit 0\n")
    monkeypatch.setenv("DRAW_THINGS_CLI", str(cli))
    api = make_api(tmp_path, monkeypatch)
    api.get_cached_answer = lambda *_a, **_k: None
    api.save_cached_answer = lambda *_a, **_k: None
    api._available_image_models = lambda: ["sd_xl_base_1.0_q6p_q8p.ckpt", "flux_2_klein_4b_q6p.ckpt"]
    api.run_query = lambda q: api.set_image_model("sd_xl_base_1.0_q6p_q8p.ckpt")

    r = api.run_query("pakai model gambar")
    assert r["success"] is True


def test_status_after_set_image_model_via_run_query(tmp_path, monkeypatch):
    cli = fake_cli(tmp_path, "exit 0\n")
    monkeypatch.setenv("DRAW_THINGS_CLI", str(cli))
    api = make_api(tmp_path, monkeypatch)
    api._available_image_models = lambda: ["sd_xl_base_1.0_q6p_q8p.ckpt", "flux_2_klein_4b_q6p.ckpt"]
    api.run_query = lambda q: api.set_image_model("flux_2_klein_4b_q6p.ckpt")

    r = api.run_query("pakai model gambar")
    assert r["success"] is True
    assert "Image model: flux_2_klein_4b_q6p.ckpt" in api.get_status()["output"]


def test_status_after_set_image_model(tmp_path, monkeypatch):
    cli = fake_cli(tmp_path, "exit 0\n")
    monkeypatch.setenv("DRAW_THINGS_CLI", str(cli))
    api, r = _set_image_model_via_run_query(tmp_path, monkeypatch, "flux_2_klein_4b_q6p.ckpt")

    assert r["success"] is True
    assert "Image model: flux_2_klein_4b_q6p.ckpt" in api.get_status()["output"]



def test_status_shows_image_model_line(tmp_path, monkeypatch):
    cli = fake_cli(tmp_path, "exit 0\n")
    monkeypatch.setenv("DRAW_THINGS_CLI", str(cli))
    api = make_api(tmp_path, monkeypatch, seed_config={"image_model": "sd_xl_base_1.0_q6p_q8p.ckpt"})

    status = api.get_status()
    assert status["success"] is True
    assert "Draw Things: ready" in status["output"]
    assert "Image model: sd_xl_base_1.0_q6p_q8p.ckpt" in status["output"]


def test_status_shows_image_model_line_when_draw_things_off(tmp_path, monkeypatch):
    no_cli(monkeypatch)
    api = make_api(tmp_path, monkeypatch, seed_config={"image_model": "sd_xl_base_1.0_q6p_q8p.ckpt"})

    status = api.get_status()
    assert status["success"] is True
    assert "Draw Things: off" in status["output"]
    assert "Image model: sd_xl_base_1.0_q6p_q8p.ckpt" in status["output"]
    assert "Tersedia: (tidak ada model yang terdeteksi)" in status["output"]


def test_see_image_models(tmp_path, monkeypatch):
    cli = fake_cli(tmp_path, "exit 0\n")
    monkeypatch.setenv("DRAW_THINGS_CLI", str(cli))
    api = make_api(tmp_path, monkeypatch)

    out = tmp_path / "models_list.txt"
    out.write_text("sd_xl_base_1.0_q6p_q8p.ckpt\nflux_2_klein_4b_q6p.ckpt\n", encoding="utf-8")
    api._draw_things_cli = lambda: str(cli)
    api._available_image_models = lambda: open(out).read().splitlines()

    r = api.run_query("lihat model gambar")

    assert r["success"] is True
    assert "Model gambar yang tersedia" in r["output"]
    assert "sd_xl_base_1.0_q6p_q8p.ckpt" in r["output"]
    assert "flux_2_klein_4b_q6p.ckpt" in r["output"]


def test_see_image_models_empty_from_cli(tmp_path, monkeypatch):
    cli = fake_cli(tmp_path, "exit 0\nModels directory: /tmp/x\nNo models found.\n")
    monkeypatch.setenv("DRAW_THINGS_CLI", str(cli))
    api = make_api(tmp_path, monkeypatch)

    r = api.run_query("lihat model gambar")

    assert r["success"] is False
    assert "Tidak ada model yang terdeteksi" in r["output"]


def test_see_image_models_no_cli(tmp_path, monkeypatch):
    api = make_api(tmp_path, monkeypatch)
    api._draw_things_cli = lambda: ""

    r = api.run_query("lihat model gambar")

    assert r["success"] is False
    assert "Tidak ada model yang terdeteksi" in r["output"]


def test_set_image_model_empty_should_reject_without_pool(tmp_path, monkeypatch):
    cli = fake_cli(tmp_path, "exit 0\n")
    monkeypatch.setenv("DRAW_THINGS_CLI", str(cli))
    api = make_api(tmp_path, monkeypatch)
    api._available_image_models = lambda: ["sd_xl_base_1.0_q6p_q8p.ckpt"]

    r = api.set_image_model("")

    assert r["success"] is False
    assert "Berikan nama model" in r["message"]
    cfg = json.loads((tmp_path / "config.json").read_text(encoding="utf-8"))
    assert "image_model" not in cfg


def test_set_image_model_none_should_reject_without_pool(tmp_path, monkeypatch):
    cli = fake_cli(tmp_path, "exit 0\n")
    monkeypatch.setenv("DRAW_THINGS_CLI", str(cli))
    api = make_api(tmp_path, monkeypatch)
    api._available_image_models = lambda: ["sd_xl_base_1.0_q6p_q8p.ckpt"]

    r = api.set_image_model(None)

    assert r["success"] is False
    assert "Berikan nama model" in r["message"]
    cfg = json.loads((tmp_path / "config.json").read_text(encoding="utf-8"))
    assert "image_model" not in cfg


def test_generate_image_saves_params_sidecar(tmp_path, monkeypatch):
    cli = fake_cli(
        tmp_path,
        'out=""\nwhile [ $# -gt 0 ]; do\n  if [ "$1" = "--output" ]; then out="$2"; shift 2; else shift; fi\ndone\nprintf "png" > "$out"\n',
    )
    monkeypatch.setenv("DRAW_THINGS_CLI", str(cli))
    api = make_api(tmp_path, monkeypatch)

    r = api.generate_image_advanced({"prompt": "a red cube", "seed": 1234, "steps": 16, "cfg": 3, "width": 512, "height": 512})

    assert r["success"] is True
    sidecar = json.loads(Path(r["path"]).with_suffix(".json").read_text(encoding="utf-8"))
    assert sidecar["prompt"] == "a red cube"
    assert sidecar["seed"] == 1234
    assert sidecar["steps"] == 16
    assert "created" in sidecar


def test_delete_gallery_image_removes_params_sidecar(tmp_path, monkeypatch):
    api = make_api(tmp_path, monkeypatch)
    out_dir = tmp_path / "images"
    out_dir.mkdir(parents=True, exist_ok=True)
    img = out_dir / "ai-agent-1.png"
    img.write_bytes(b"png")
    img.with_suffix(".json").write_text("{}", encoding="utf-8")

    r = api.delete_gallery_image(str(img))

    assert r["success"] is True
    assert not img.exists()
    assert not img.with_suffix(".json").exists()


def test_get_image_params_reads_sidecar(tmp_path, monkeypatch):
    api = make_api(tmp_path, monkeypatch)
    out_dir = tmp_path / "images"
    out_dir.mkdir(parents=True, exist_ok=True)
    img = out_dir / "ai-agent-2.png"
    img.write_bytes(b"png")

    assert api.get_image_params(str(img))["params"] == {}

    img.with_suffix(".json").write_text(json.dumps({"prompt": "a cat", "seed": 99}), encoding="utf-8")
    r = api.get_image_params(str(img))

    assert r["success"] is True
    assert r["params"]["seed"] == 99
    assert r["params"]["prompt"] == "a cat"
