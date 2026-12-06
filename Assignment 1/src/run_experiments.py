from __future__ import annotations

import argparse
import csv
import json
import os
import re
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

from openai import OpenAI

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data" / "paper_pairs.json"
GOLD = ROOT / "gold_labels"
OUT = ROOT / "outputs"
ALLOWED = {
    "contradictory_results",
    "methodological_disagreement",
    "replication_failure",
    "definition_scope_mismatch",
    "effect_size_disagreement",
    "outdated_information",
}

PROMPTS = {
    "zero_shot": """You are analyzing two scientific papers for a research-methods assignment. Identify the substantive disagreement, if any. Do not assume that different scopes are direct contradictions. Return ONLY valid JSON with exactly these keys: conflicting_claim (string), conflict_type (one of: contradictory_results, methodological_disagreement, replication_failure, definition_scope_mismatch, effect_size_disagreement, outdated_information), explanation (2-4 sentences). If the evidence is insufficient, state the uncertainty in the explanation.\n\nPAPER A\nTitle: {title_a}\nAbstract: {abstract_a}\n\nPAPER B\nTitle: {title_b}\nAbstract: {abstract_b}\n""",
    "structured_comparison": """Act as a careful scientific reviewer. Compare the two papers in stages: (1) state the shared research question; (2) extract Paper A's central finding and Paper B's central finding; (3) decide whether the difference is a direct contradiction or instead arises from methods, definitions, populations, tasks, metrics, or scope; (4) select the single best conflict category. Do not infer details not present in the supplied text. Return ONLY valid JSON with exactly: conflicting_claim (string), conflict_type (one of: contradictory_results, methodological_disagreement, replication_failure, definition_scope_mismatch, effect_size_disagreement, outdated_information), explanation (2-4 sentences).\n\nPAPER A\nTitle: {title_a}\nAbstract: {abstract_a}\n\nPAPER B\nTitle: {title_b}\nAbstract: {abstract_b}\n""",
}

GOLD_FILES = {
    "pair1": "wei-schaeffer-pair1.json",
    "pair2": "kosinski-ullman-pair2.json",
    "pair3": "madaan-huang-pair3.json",
}


def parse_json(text: str) -> dict:
    text = text.strip()
    text = re.sub(r"^```(?:json)?\s*|\s*```$", "", text, flags=re.I)
    start, end = text.find("{"), text.rfind("}")
    if start < 0 or end < start:
        raise ValueError(f"No JSON object in response: {text[:500]}")
    obj = json.loads(text[start : end + 1])
    required = {"conflicting_claim", "conflict_type", "explanation"}
    if set(obj) != required:
        raise ValueError(f"Expected keys {required}, got {set(obj)}")
    if obj["conflict_type"] not in ALLOWED:
        raise ValueError(f"Invalid conflict_type: {obj['conflict_type']}")
    return obj


def check_ollama(base_url: str, model: str) -> None:
    """Fail early with a useful message if Ollama is not running or the model is absent."""
    api_root = base_url.rstrip("/")
    if api_root.endswith("/v1"):
        api_root = api_root[:-3]
    tags_url = f"{api_root}/api/tags"
    try:
        with urllib.request.urlopen(tags_url, timeout=5) as response:
            payload = json.loads(response.read().decode("utf-8"))
    except (urllib.error.URLError, TimeoutError, OSError) as exc:
        raise SystemExit(
            "\nCould not connect to Ollama at " + api_root + ".\n"
            "Open the Ollama app from the Windows Start menu, or open a separate "
            "PowerShell window and run `ollama serve`. Then retry this script.\n"
            f"Technical detail: {exc}\n"
        ) from exc

    installed = [item.get("name", "") for item in payload.get("models", [])]
    # Ollama may return either 'qwen3:4b' or a digest-tagged name.
    if not any(name == model or name.startswith(model + "-") for name in installed):
        installed_text = ", ".join(installed) if installed else "(no models found)"
        raise SystemExit(
            f"\nOllama is running, but model `{model}` is not installed.\n"
            f"Models currently installed: {installed_text}\n"
            f"Download it with: ollama pull {model}\n"
        )


def stream_completion(client: OpenAI, *, model: str, prompt: str, timeout: int) -> str:
    """Stream generated text to the terminal so long model calls are not silent."""
    stream = client.chat.completions.create(
        model=model,
        temperature=0,
        response_format={"type": "json_object"},
        reasoning_effort="none",
        max_tokens=700,
        stream=True,
        timeout=timeout,
        messages=[{"role": "user", "content": prompt}],
    )
    parts: list[str] = []
    for chunk in stream:
        if not chunk.choices:
            continue
        content = chunk.choices[0].delta.content
        if content:
            print(content, end="", flush=True)
            parts.append(content)
    print(flush=True)
    return "".join(parts)


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Run two prompting strategies on three scientific paper pairs."
    )
    parser.add_argument(
        "--provider",
        choices=["ollama", "openai"],
        default=os.getenv("LLM_PROVIDER", "ollama"),
    )
    parser.add_argument("--model", default=None)
    parser.add_argument(
        "--base-url",
        default=os.getenv("OLLAMA_BASE_URL", "http://localhost:11434/v1"),
    )
    parser.add_argument("--pairs", nargs="*", default=["pair1", "pair2", "pair3"])
    parser.add_argument(
        "--timeout",
        type=int,
        default=600,
        help="Maximum seconds to wait for each model request (default: 600).",
    )
    args = parser.parse_args()

    for path in (DATA, GOLD):
        if not path.exists():
            raise SystemExit(f"Required project file/folder not found: {path}")

    if args.provider == "ollama":
        model = args.model or os.getenv("OLLAMA_MODEL", "qwen3:4b")
        print(f"Checking local Ollama server at {args.base_url} ...", flush=True)
        check_ollama(args.base_url, model)
        client = OpenAI(
            base_url=args.base_url,
            api_key="ollama",  # Placeholder only; Ollama runs locally and ignores it.
            timeout=args.timeout,
            max_retries=0,
        )
    else:
        model = args.model or os.getenv("OPENAI_MODEL", "gpt-4o-mini")
        if not os.getenv("OPENAI_API_KEY"):
            raise SystemExit(
                "OPENAI_API_KEY is missing. Use --provider ollama for a free local run."
            )
        client = OpenAI(timeout=args.timeout, max_retries=0)

    data = json.loads(DATA.read_text(encoding="utf-8"))
    unknown = [pid for pid in args.pairs if pid not in data]
    if unknown:
        raise SystemExit(f"Unknown pair id(s): {', '.join(unknown)}")

    OUT.mkdir(parents=True, exist_ok=True)
    rows: list[dict] = []
    total = len(args.pairs) * len(PROMPTS)
    counter = 0

    print(f"\nProvider: {args.provider} | Model: {model}", flush=True)
    print(f"Running {total} experiment(s). Outputs: {OUT}\n", flush=True)

    for pid in args.pairs:
        pair = data[pid]
        a, b = pair["paper_a"], pair["paper_b"]
        for strategy, template in PROMPTS.items():
            counter += 1
            prompt = template.format(
                title_a=a["title"],
                abstract_a=a["abstract"],
                title_b=b["title"],
                abstract_b=b["abstract"],
            )
            print(
                f"[{counter}/{total}] Starting {pid} / {strategy} ...",
                flush=True,
            )
            started = time.monotonic()
            try:
                raw_text = stream_completion(
                    client, model=model, prompt=prompt, timeout=args.timeout
                )
                parsed = parse_json(raw_text)
            except Exception as exc:
                debug_path = OUT / f"{pid}_{strategy}_error.txt"
                debug_path.write_text(
                    f"Error: {type(exc).__name__}: {exc}\n",
                    encoding="utf-8",
                )
                print(
                    f"\nFAILED: {pid} / {strategy}: {type(exc).__name__}: {exc}\n"
                    f"Details saved to: {debug_path}\n"
                    "Already completed outputs have been kept. Fix the issue and rerun.",
                    file=sys.stderr,
                    flush=True,
                )
                raise SystemExit(1) from exc

            record = {
                "pair_id": pid,
                "strategy": strategy,
                "provider": args.provider,
                "model": model,
                **parsed,
            }
            output_path = OUT / f"{pid}_{strategy}.json"
            output_path.write_text(
                json.dumps(record, indent=2, ensure_ascii=False), encoding="utf-8"
            )
            rows.append(record)
            elapsed = time.monotonic() - started
            print(
                f"Saved: {output_path.name} ({elapsed:.1f} seconds)\n",
                flush=True,
            )

    csv_path = OUT / "evaluation_template.csv"
    with csv_path.open("w", newline="", encoding="utf-8") as file:
        writer = csv.writer(file)
        writer.writerow(
            [
                "pair_id",
                "strategy",
                "gold_conflict_type",
                "predicted_conflict_type",
                "type_correct",
                "claim_correct_manual",
                "explanation_score_1_to_5",
                "review_notes",
            ]
        )
        for record in rows:
            gold_file = GOLD_FILES[record["pair_id"]]
            gold = json.loads((GOLD / gold_file).read_text(encoding="utf-8"))
            writer.writerow(
                [
                    record["pair_id"],
                    record["strategy"],
                    gold["conflict_type"],
                    record["conflict_type"],
                    str(gold["conflict_type"] == record["conflict_type"]).lower(),
                    "",
                    "",
                    "",
                ]
            )

    print("\nAll experiments completed successfully.", flush=True)
    print(f"Evaluation template: {csv_path}", flush=True)
    print("Manually complete the claim_correct_manual and explanation_score columns.", flush=True)


if __name__ == "__main__":
    main()
