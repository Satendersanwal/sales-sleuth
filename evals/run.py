"""Run the evaluation against the real model.

    python -m evals.run                                   # with your own keys in .env
    python -m evals.run --url https://your-app.vercel.app  # against a deployed copy

The free Gemini tier is rate limited, so questions run one at a time with a pause
between them and results are saved after each one. If you hit the limit, run it again
later with --resume.
"""
import argparse
import json
import time
import urllib.request
from pathlib import Path

from app import config
from app.agent import run_agent
from app.main import create_agent, friendly_error

from .questions import QUESTIONS
from .scoring import check

RESULTS = Path(__file__).parent / "results.json"


def local_asker():
    """Build the agent here, using the keys in .env."""
    missing = config.missing_settings()
    if missing:
        raise SystemExit(f"Set {', '.join(missing)} in .env first, or use --url.")
    agent = create_agent()
    return lambda question: list(run_agent(agent, question))


def live_asker(url: str):
    """Send questions to a deployed copy of the app."""

    def ask(question):
        request = urllib.request.Request(
            f"{url.rstrip('/')}/api/ask",
            data=json.dumps({"question": question}).encode(),
            headers={"Content-Type": "application/json"},
        )
        with urllib.request.urlopen(request, timeout=310) as response:
            lines = response.read().decode().splitlines()
        return [json.loads(line[5:]) for line in lines if line.startswith("data:")]

    return ask


def evaluate(ask, item: dict) -> dict:
    started = time.time()
    events = ask(item["question"])
    answer = next((e["text"] for e in events if e["type"] == "answer"), "")
    error = next((e["message"] for e in events if e["type"] == "error"), "")
    # A rate limit or outage says nothing about accuracy, so it must not count as a wrong answer.
    # Running out of steps does: that is the agent failing.
    if not answer and "too many steps" not in error:
        raise RuntimeError(error or "No answer came back.")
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
    parser.add_argument("--url", help="test a deployed copy instead of running the agent here")
    args = parser.parse_args()

    results = json.loads(RESULTS.read_text(encoding="utf-8")) if args.resume and RESULTS.exists() else []
    done = {r["id"] for r in results}
    pending = [q for q in QUESTIONS if q["id"] not in done][: args.limit]
    ask = live_asker(args.url) if args.url else local_asker()

    for position, item in enumerate(pending):
        if position:
            time.sleep(args.delay)
        try:
            result = evaluate(ask, item)
        except Exception as error:
            reason = str(error) if args.url else friendly_error(error)
            print(f"Stopped at {item['id']}. {reason}\nRun again with --resume to continue.")
            break
        results.append(result)
        RESULTS.write_text(json.dumps(results, indent=2, ensure_ascii=False), encoding="utf-8")
        print(f"{'PASS' if result['passed'] else 'FAIL'}  {item['id']:12} {item['question']}", flush=True)

    print(summary(results))


if __name__ == "__main__":
    main()
