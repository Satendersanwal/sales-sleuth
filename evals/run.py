"""Run the evaluation against the real model:  python -m evals.run

The free Gemini tier is rate limited, so questions run one at a time with a pause
between them and results are saved after each one. If you hit the limit, run it again
later with --resume.
"""
import argparse
import json
import time
from pathlib import Path

from app import config
from app.agent import run_agent
from app.main import create_agent, friendly_error

from .questions import QUESTIONS
from .scoring import check

RESULTS = Path(__file__).parent / "results.json"


def evaluate(agent, item: dict) -> dict:
    started = time.time()
    events = list(run_agent(agent, item["question"]))
    answer = next((e["text"] for e in events if e["type"] == "answer"), "")
    outputs = [e["output"] for e in events if e["type"] == "tool_result"]
    sources = {m["source"] for o in outputs for m in o.get("matches", [])}
    return {
        "id": item["id"],
        "category": item["category"],
        "question": item["question"],
        "passed": check(item["expect"], answer),
        "retrieved_right_document": item["source"] in sources if "source" in item else None,
        "tool_calls": len(outputs),
        "failed_queries": sum("error" in o for o in outputs),
        "seconds": round(time.time() - started, 1),
        "answer": answer,
    }


def summary(results: list[dict]) -> str:
    lines = [""]
    for category in ("data", "documents", "why", "honesty"):
        group = [r for r in results if r["category"] == category]
        if group:
            lines.append(f"{category:10} {sum(r['passed'] for r in group)}/{len(group)}")
    lines.append(f"{'total':10} {sum(r['passed'] for r in results)}/{len(results)}")
    searched = [r for r in results if r["retrieved_right_document"] is not None]
    if searched:
        lines.append(f"Right document retrieved: {sum(r['retrieved_right_document'] for r in searched)}/{len(searched)}")
    return "\n".join(lines)


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--delay", type=float, default=20, help="seconds to wait between questions")
    parser.add_argument("--limit", type=int, help="run at most this many questions")
    parser.add_argument("--resume", action="store_true", help="skip questions already in results.json")
    args = parser.parse_args()

    missing = config.missing_settings()
    if missing:
        raise SystemExit(f"Set {', '.join(missing)} in .env first.")

    results = json.loads(RESULTS.read_text(encoding="utf-8")) if args.resume and RESULTS.exists() else []
    done = {r["id"] for r in results}
    pending = [q for q in QUESTIONS if q["id"] not in done][: args.limit]
    agent = create_agent()

    for position, item in enumerate(pending):
        if position:
            time.sleep(args.delay)
        try:
            result = evaluate(agent, item)
        except Exception as error:
            print(f"Stopped at {item['id']}. {friendly_error(error)}\nRun again with --resume to continue.")
            break
        results.append(result)
        RESULTS.write_text(json.dumps(results, indent=2, ensure_ascii=False), encoding="utf-8")
        print(f"{'PASS' if result['passed'] else 'FAIL'}  {item['id']:12} {item['question']}", flush=True)

    print(summary(results))


if __name__ == "__main__":
    main()
