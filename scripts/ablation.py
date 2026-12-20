"""Ablation (T36): rule-based parser vs AI extraction on the T16 NL sample set.

Usage (from the repository root)::

    python scripts/ablation.py                    # rule parser; AI too if configured
    python scripts/ablation.py --output docs/ablation-results.md

AI runs only when ``AI_PROVIDER=gemini`` and ``GEMINI_API_KEY`` are set (env or
``.env``). Otherwise the report says so and shows the rule parser alone; no AI
numbers are ever simulated.

Three systems are compared on the same samples:

- ``rule``: M2's ``parse_preferences_text`` alone.
- ``ai``: ``extract_preference`` alone; a rejected/failed AI answer counts as an
  empty draft, so its errors are visible.
- ``ai+fallback``: what ``POST /api/preferences/text`` actually returns
  (``extract_text_preferences``: AI first, rule parser when AI gives ``None``; then
  ``apply_text_rules`` enforces what the text states explicitly).

Metrics: field accuracy (only fields each sample states, see ``tests/nl_samples.py``),
valid-Preference rate (draft has every required field, so M3 can run on it),
fallback rate, extra fields filled without any expectation, and latency.
"""

from __future__ import annotations

import argparse
import statistics
import sys
import time
from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from app.ai import get_provider, load_ai_settings  # noqa: E402
from app.ai.cache import ResponseCache  # noqa: E402
from app.ai.extraction import extract_preference  # noqa: E402
from app.preferences.rule_parser import apply_text_rules, parse_preferences_text  # noqa: E402
from app.schemas.preference import PreferenceDraft, TextExtractionResult  # noqa: E402
from tests.nl_samples import Report, evaluate, load_nl_samples  # noqa: E402


@dataclass
class Run:
    name: str
    report: Report
    drafts: dict[str, PreferenceDraft]
    latencies_ms: list[float] = field(default_factory=list)
    fallbacks: int = 0

    @property
    def valid_rate(self) -> float:
        drafts = list(self.drafts.values())
        return sum(not d.missing_required_fields() for d in drafts) / len(drafts)


def _timed_run(
    name: str,
    samples: list[dict],
    extract: Callable[[dict], tuple[PreferenceDraft, bool]],
    delay: float = 0.0,
) -> Run:
    """Call ``extract`` once per sample; it returns ``(draft, used_fallback)``."""
    drafts: dict[str, PreferenceDraft] = {}
    latencies, fallbacks = [], 0
    for i, sample in enumerate(samples):
        if delay and i:
            time.sleep(delay)
        start = time.perf_counter()
        draft, fell_back = extract(sample)
        latencies.append((time.perf_counter() - start) * 1000)
        fallbacks += fell_back
        drafts[sample["text"]] = draft
    report = evaluate(samples, lambda text: drafts[text])
    return Run(name, report, drafts, latencies, fallbacks)


def run_rule(samples: list[dict]) -> Run:
    return _timed_run(
        "rule", samples, lambda s: (parse_preferences_text(s["text"]).preference, False)
    )


def run_ai(samples: list[dict], delay: float) -> tuple[Run, Run]:
    """One AI call per sample, scored both alone and with the rule fallback."""
    provider = get_provider()
    ai_drafts: dict[str, PreferenceDraft | None] = {}

    def ai_only(sample: dict) -> tuple[PreferenceDraft, bool]:
        # Fresh cache: every sample really reaches the model.
        result = extract_preference(sample["text"], sample["language"], provider, ResponseCache())
        ai_drafts[sample["text"]] = result.preference if result else None
        if result is None:
            return PreferenceDraft(language=sample["language"]), True
        return result.preference, False

    ai = _timed_run("ai", samples, ai_only, delay)

    def with_fallback(sample: dict) -> tuple[PreferenceDraft, bool]:
        # Same steps as the endpoint, reusing the AI answer above instead of paying
        # for a second request.
        draft = ai_drafts[sample["text"]]
        fell_back = draft is None
        if draft is None:
            rule = parse_preferences_text(sample["text"]).preference
            draft = rule.model_copy(update={"language": sample["language"]})
        result = TextExtractionResult(
            preference=draft,
            missing_fields=draft.missing_required_fields(),
            method="rule" if fell_back else "ai",
        )
        return apply_text_rules(sample["text"], result).preference, fell_back

    combined = _timed_run("ai+fallback", samples, with_fallback)
    # Latency of the combined system is the AI latency (the rule parser adds ~0 ms).
    combined.latencies_ms = ai.latencies_ms
    return ai, combined


# --- Report ------------------------------------------------------------------


def _pct(value: float) -> str:
    return f"{value:.1%}"


def _latency(run: Run) -> str:
    values = sorted(run.latencies_ms)
    p95 = values[min(len(values) - 1, round(0.95 * (len(values) - 1)))]
    return f"{statistics.median(values):.0f} / {p95:.0f}"


def render_markdown(runs: list[Run], ai_note: str, sample_count: int) -> str:
    lines = [
        "# Ablation: rule parser vs AI extraction (T36)",
        "",
        f"Date: {date.today().isoformat()} · Samples: {sample_count} "
        "(`tests/fixtures/nl_samples.json`, T16) · Script: `scripts/ablation.py`",
        "",
        ai_note,
        "",
        f"Samples that state a budget (upper bound for *Valid Preference*): "
        f"{sum('budget_max_try' in s['expected'] for s in load_nl_samples())}/{sample_count}.",
        "",
        "| System | Field accuracy | TR | EN | Valid Preference | Fallback | "
        "Extra fields | Latency median / p95 (ms) |",
        "|---|---|---|---|---|---|---|---|",
    ]
    for run in runs:
        rows = run.report.results
        lines.append(
            f"| {run.name} | {sum(r.ok for r in rows)}/{len(rows)} "
            f"({_pct(run.report.accuracy())}) | {_pct(run.report.accuracy('tr'))} | "
            f"{_pct(run.report.accuracy('en'))} | {_pct(run.valid_rate)} | "
            f"{run.fallbacks}/{sample_count} | {len(run.report.unexpected)} | {_latency(run)} |"
        )

    lines += ["", "## Accuracy per field", ""]
    header = "| Field | " + " | ".join(run.name for run in runs) + " |"
    lines += [header, "|---" * (len(runs) + 1) + "|"]
    for name in runs[0].report.per_field():
        cells = []
        for run in runs:
            ok, total = run.report.per_field().get(name, (0, 0))
            cells.append(f"{ok}/{total}")
        lines.append(f"| {name} | " + " | ".join(cells) + " |")

    for run in runs:
        lines += ["", f"## Errors: {run.name}", ""]
        wrong = run.report.wrong()
        if not wrong:
            lines.append("None.")
        for r in wrong:
            lines.append(f"- `{r.sample_id}` {r.field}: expected `{r.expected}`, got `{r.actual}`")
    return "\n".join(lines) + "\n"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--output", type=Path, help="also write the Markdown report here")
    parser.add_argument(
        "--no-ai", action="store_true", help="run the rule parser only, even if AI is set up"
    )
    parser.add_argument(
        "--delay", type=float, default=0.0, help="seconds between AI requests (rate limits)"
    )
    args = parser.parse_args(argv)

    samples = load_nl_samples()
    runs = [run_rule(samples)]

    settings = load_ai_settings()
    provider = get_provider()
    if args.no_ai:
        ai_note = "AI was **not run** (`--no-ai`). Only the rule parser is measured."
    elif not provider.is_available:
        ai_note = (
            "AI was **not run**: no AI provider is configured "
            "(`AI_PROVIDER=gemini` and `GEMINI_API_KEY` are needed). "
            "Only the rule parser is measured."
        )
    else:
        ai, combined = run_ai(samples, args.delay)
        runs += [ai, combined]
        ai_note = (
            f"AI: provider `{provider.name}`, model `{settings.gemini_model}`, "
            "temperature 0, one request per sample, no cache."
        )

    report = render_markdown(runs, ai_note, len(samples))
    print(report)
    if args.output:
        args.output.write_text(report, encoding="utf-8")
        print(f"Written to {args.output}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
