"""Fallback Chain — pipeline dispatch with circuit breakers & cost tracking."""

from __future__ import annotations

import json
import os
import time
from dataclasses import dataclass
from datetime import datetime, timezone

from .circuit_breaker import BreakerRegistry, default_breakers
from .config import RUN_LOG_FILE
from .cost_tracker import CostTracker, estimate_cost
from .error_formatter import _fmt_err
from .providers import freellmpool_generate, perchance_generate, ollama_generate, openai_compatible
from .source_ranking import SOURCE_PRIORITY, get_fallback_options
from .sources import available_sources, keyless_names, source_key, source_model


def _ordered_free_sources() -> list[dict]:
    """Free-keyed sources in config order, built from fallback.yaml.

    A source is included when it is available (key set), configured with cost
    0.0, and not keyless. Order = (cost, -capability, -speed), so editing
    fallback.yaml changes both membership and priority without code changes.
    """
    keyless = keyless_names()
    sources = [
        s
        for s in available_sources()
        if s["name"] not in keyless
        and SOURCE_PRIORITY.get(s["name"], (0.001, 5, 5))[0] == 0.0
    ]

    def _prio(name: str) -> tuple[float, int, int]:
        cost, cap, speed = SOURCE_PRIORITY.get(name, (0.001, 5, 5))
        return (cost, -cap, -speed)

    return sorted(sources, key=lambda s: _prio(s["name"]))


def _step(source: str, started: float, ok: bool, error=None) -> dict:
    """One entry in a dispatch's step list."""
    entry = {
        "source": source,
        "duration": round(time.monotonic() - started, 3),
        "ok": ok,
    }
    if error is not None:
        entry["error"] = error
    return entry


def _append_run_log(record: dict) -> None:
    """Append one JSON line per dispatch. Failures are silent."""
    if not RUN_LOG_FILE:
        return
    try:
        with open(RUN_LOG_FILE, "a", encoding="utf-8") as f:
            f.write(json.dumps(record, ensure_ascii=False) + "\n")
    except OSError:
        pass


@dataclass
class DispatchResult:
    answer: str
    source: str
    fallback: bool = False
    note: str | None = None
    options: dict | None = None


class FallbackChain:
    """Fallback pipeline: freellmpool -> free providers (fallback.yaml) -> keyless -> cloud -> lokal."""

    def __init__(
        self,
        cost_tracker: CostTracker | None = None,
        breakers: BreakerRegistry | None = None,
    ):
        self.tracker = cost_tracker or CostTracker()
        self.breakers = breakers or default_breakers

    def dispatch(
        self,
        prompt: str,
        local_model: str,
        interactive: bool = False,
        chosen_source: str | None = None,
    ) -> DispatchResult:
        """Execute fallback chain. Return DispatchResult."""
        # If user explicitly chose a source, use it directly
        if chosen_source:
            return self._dispatch_chosen(prompt, local_model, chosen_source)

        # ORDER: freellmpool -> free providers from fallback.yaml -> keyless -> cloud -> lokal
        started = time.monotonic()
        steps: list[dict] = []

        def _done(source, answer, note=None, fallback=False, options=None):
            _append_run_log(
                {
                    "time": datetime.now(timezone.utc).isoformat(timespec="seconds"),
                    "source": source,
                    "duration": round(time.monotonic() - started, 3),
                    "steps": steps,
                }
            )
            return DispatchResult(
                answer=answer, source=source, fallback=fallback, note=note, options=options
            )

        note = ""

        # 0. perchance (internet AI via perchance-python) — gated behind env flag,
        #    disabled by default because perchance.org is Cloudflare-protected
        #    and would otherwise stall the chain for up to 45 seconds.
        if os.environ.get("PERCHANCE_ENABLED", "").lower() in ("1", "true", "yes", "on"):
            t0 = time.monotonic()
            try:
                ans = self.breakers.get("perchance").call(perchance_generate, prompt)
                steps.append(_step("perchance", t0, True))
                self.tracker.record("perchance", estimate_cost("perchance", prompt, ans), True)
                return _done("perchance", ans)
            except Exception as e:
                steps.append(_step("perchance", t0, False, str(e)))
                note = f"[fallback] perchance gagal ({_fmt_err(e)})"
        else:
            steps.append(_step("perchance", time.monotonic(), False, "perchance dinonaktifkan (PERCHANCE_ENABLED tidak diset)"))
            note = "[fallback] perchance dinonaktifkan (PERCHANCE_ENABLED tidak diset)"

        # 0.5. Preferred OpenAI-compatible proxy (opt-in via sources.json
        #     "preferred": true or env PREFERRED_SOURCE=<name>). Tried before
        #     freellmpool so a local proxy can take priority without code edits.
        _pref_name = os.environ.get("PREFERRED_SOURCE", "").strip()
        _proxy_src = None
        try:
            for s in available_sources():
                if _pref_name and s.get("name") == _pref_name:
                    _proxy_src = s
                    break
                if not _pref_name and s.get("preferred"):
                    _proxy_src = s
                    break
        except Exception:
            _proxy_src = None
        if _proxy_src is not None:
            _pname = _proxy_src["name"]
            t0 = time.monotonic()
            try:

                def _call_proxy(s=_proxy_src):
                    return openai_compatible(
                        s["base_url"], source_key(s), source_model(s), prompt
                    )

                ans = self.breakers.get(_pname).call(_call_proxy)
                steps.append(_step(_pname, t0, True))
                self.tracker.record(_pname, estimate_cost(_pname, prompt, ans), True)
                return _done(_pname, ans)
            except Exception as e:
                steps.append(_step(_pname, t0, False, str(e)))
                note += f"\n[fallback] {_pname} gagal ({_fmt_err(e)})"

        # 1. freellmpool (gratis, 40+ model)
        t0 = time.monotonic()
        try:
            ans = self.breakers.get("freellmpool").call(freellmpool_generate, prompt)
            steps.append(_step("freellmpool", t0, True))
            self.tracker.record("freellmpool", estimate_cost("freellmpool", prompt, ans), True)
            return _done("freellmpool", ans)
        except Exception as e:
            steps.append(_step("freellmpool", t0, False, str(e)))
            note += f"\n[fallback] freellmpool gagal ({_fmt_err(e)})"

        # 2. Free keyed providers — membership & order from fallback.yaml
        for src in _ordered_free_sources():
            t0 = time.monotonic()
            try:

                def _call_free(s=src):
                    return openai_compatible(
                        s["base_url"], source_key(s), source_model(s), prompt
                    )

                ans = self.breakers.get(src["name"]).call(_call_free)
                steps.append(_step(src["name"], t0, True))
                self.tracker.record(
                    src["name"], estimate_cost(src["name"], prompt, ans), True
                )
                return _done(src["name"], ans)
            except Exception as e:
                steps.append(_step(src["name"], t0, False, str(e)))
                note += f"\n[fallback] {src['name']} gagal ({_fmt_err(e)})"

        # 3. Keyless sources (key_env null, sources.json order) - one breaker each
        keyless = keyless_names()
        keyless_sources = [s for s in available_sources() if s["name"] in keyless]
        for s in keyless_sources:
            t0 = time.monotonic()
            try:

                def _call_keyless(src=s):
                    return openai_compatible(
                        src["base_url"], source_key(src), source_model(src), prompt
                    )

                ans = self.breakers.get(s["name"]).call(_call_keyless)
                steps.append(_step(s["name"], t0, True))
                self.tracker.record(s["name"], estimate_cost(s["name"], prompt, ans), True)
                return _done(s["name"], ans)
            except Exception as e:
                steps.append(_step(s["name"], t0, False, str(e)))
                note += f"\n[fallback] {s['name']} gagal ({_fmt_err(e)})"

        # 4. Cloud (OpenAI compatible) — skipped when no key is configured
        cloud_key = os.environ.get("OPENAI_API_KEY", "")
        if cloud_key:
            t0 = time.monotonic()
            try:

                def _call_cloud():
                    return openai_compatible(
                        "https://api.openai.com/v1",  # fixed endpoint (see adapters)
                        cloud_key,
                        "gpt-4o-mini",
                        prompt,
                    )

                ans = self.breakers.get("cloud").call(_call_cloud)
                steps.append(_step("cloud", t0, True))
                self.tracker.record("cloud", estimate_cost("cloud", prompt, ans), True)
                return _done("cloud", ans)
            except Exception as e:
                steps.append(_step("cloud", t0, False, str(e)))
                note += f"\n[fallback] cloud gagal ({_fmt_err(e)})"
        else:
            steps.append(_step("cloud", time.monotonic(), False, "cloud dilewati (OPENAI_API_KEY tidak diset)"))
            note += "\n[fallback] cloud dilewati (OPENAI_API_KEY tidak diset)"

        # 5. Lokal (Ollama) - LAST RESORT
        t0 = time.monotonic()
        try:
            ans = self.breakers.get("lokal").call(ollama_generate, local_model, prompt)
            steps.append(_step("lokal", t0, True))
            return _done("lokal", ans)
        except Exception as e:
            steps.append(_step("lokal", t0, False, str(e)))
            note += f"\n[fallback] lokal gagal ({_fmt_err(e)})"
            if interactive:
                options = get_fallback_options(prompt)
                return _done(
                    "gagal", note, note=note, fallback=True, options=options
                )
            return _done("gagal", note, note=note)

    def _dispatch_chosen(
        self, prompt: str, local_model: str, chosen_source: str
    ) -> DispatchResult:
        """Dispatch to explicitly chosen source."""
        started = time.monotonic()
        steps: list[dict] = []

        def _done(source, answer, note=None, fallback=False, options=None):
            _append_run_log(
                {
                    "time": datetime.now(timezone.utc).isoformat(timespec="seconds"),
                    "source": source,
                    "duration": round(time.monotonic() - started, 3),
                    "steps": steps,
                }
            )
            return DispatchResult(
                answer=answer, source=source, fallback=fallback, note=note, options=options
            )

        if chosen_source == "perchance":
            if os.environ.get("PERCHANCE_ENABLED", "").lower() not in ("1", "true", "yes", "on"):
                steps.append(_step("perchance", time.monotonic(), False, "perchance dinonaktifkan (PERCHANCE_ENABLED tidak diset)"))
                return _done("gagal", "[chosen] perchance dinonaktifkan (PERCHANCE_ENABLED tidak diset)")
            t0 = time.monotonic()
            try:
                ans = perchance_generate(prompt)
                steps.append(_step("perchance", t0, True))
                self.tracker.record("perchance", estimate_cost("perchance", prompt, ans), True)
                return _done("perchance", ans)
            except Exception as e:
                steps.append(_step("perchance", t0, False, str(e)))
                return _done("gagal", f"[chosen] perchance gagal: {_fmt_err(e)}")

        if chosen_source == "freellmpool":
            t0 = time.monotonic()
            try:
                ans = freellmpool_generate(prompt)
                steps.append(_step("freellmpool", t0, True))
                self.tracker.record(
                    "freellmpool", estimate_cost("freellmpool", prompt, ans), True
                )
                return _done("freellmpool", ans)
            except Exception as e:
                steps.append(_step("freellmpool", t0, False, str(e)))
                return _done(
                    "gagal", f"[chosen] freellmpool gagal: {_fmt_err(e)}"
                )

        # Keyed sources (excluding keyless group)
        keyless = keyless_names()
        sources = [s for s in available_sources() if s["name"] not in keyless]
        for s in sources:
            if s["name"] == chosen_source:
                t0 = time.monotonic()
                try:
                    ans = openai_compatible(
                        s["base_url"], source_key(s), source_model(s), prompt
                    )
                    steps.append(_step(s["name"], t0, True))
                    self.tracker.record(s["name"], estimate_cost(s["name"], prompt, ans), True)
                    return _done(s["name"], ans)
                except Exception as e:
                    steps.append(_step(s["name"], t0, False, str(e)))
                    return _done(
                        "gagal", f"[chosen] {s['name']} gagal: {_fmt_err(e)}"
                    )

        # Keyless sources
        keyless_srcs = [s for s in available_sources() if s["name"] in keyless]
        for s in keyless_srcs:
            if s["name"] == chosen_source:
                t0 = time.monotonic()
                try:
                    ans = openai_compatible(
                        s["base_url"], source_key(s), source_model(s), prompt
                    )
                    steps.append(_step(s["name"], t0, True))
                    self.tracker.record(s["name"], estimate_cost(s["name"], prompt, ans), True)
                    return _done(s["name"], ans)
                except Exception as e:
                    steps.append(_step(s["name"], t0, False, str(e)))
                    return _done(
                        "gagal", f"[chosen] {s['name']} gagal: {_fmt_err(e)}"
                    )

        # Cloud
        if chosen_source == "cloud":
            key = os.environ.get("OPENAI_API_KEY", "")
            if not key:
                steps.append(_step("cloud", time.monotonic(), False, "[chosen] cloud tidak tersedia (OPENAI_API_KEY tidak diset)"))
                return _done(
                    "gagal",
                    "[chosen] cloud tidak tersedia (OPENAI_API_KEY tidak diset)",
                )
            t0 = time.monotonic()
            try:
                ans = openai_compatible(
                    "https://api.openai.com/v1", key, "gpt-4o-mini", prompt
                )
                steps.append(_step("cloud", t0, True))
                self.tracker.record("cloud", estimate_cost("cloud", prompt, ans), True)
                return _done("cloud", ans)
            except Exception as e:
                steps.append(_step("cloud", t0, False, str(e)))
                return _done("gagal", f"[chosen] cloud gagal: {_fmt_err(e)}")

        steps.append(_step(chosen_source, started, False, f"[chosen] sumber '{chosen_source}' tidak ditemukan"))
        return _done(
            "gagal", f"[chosen] sumber '{chosen_source}' tidak ditemukan"
        )


# Backward-compatible function
def dispatch_with_fallback(
    model: str,
    prompt: str,
    interactive: bool = False,
    chosen_source: str | None = None,
    cost_tracker: CostTracker | None = None,
) -> tuple[str, str]:
    """Legacy function signature for backward compatibility."""
    chain = FallbackChain(cost_tracker=cost_tracker)
    result = chain.dispatch(prompt, model, interactive, chosen_source)
    if result.fallback:
        return {"fallback": True, "note": result.note, "options": result.options}, "interactive"
    return result.answer, result.source