"""Grade answers by hand, then see how often the LLM judge agrees."""

import argparse
import json

from evals.common import EVALS, save_result


def agreement(mine: dict[str, bool], judge: dict[str, bool]) -> dict[str, object]:
    same = [id for id in mine if mine[id] == judge[id]]
    return {
        "graded": len(mine),
        "agreed": len(same),
        "judge_too_soft": [id for id in mine if judge[id] and not mine[id]],
        "judge_too_strict": [id for id in mine if mine[id] and not judge[id]],
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--answers", default="answers", help="name of the file in evals/results")
    parser.add_argument("--limit", type=int, default=20)
    args = parser.parse_args()

    file = EVALS / "results" / f"{args.answers}.json"
    rows = [row for row in json.loads(file.read_text())["rows"] if "supported" in row]
    mine: dict[str, bool] = {}
    for row in rows[: args.limit]:
        # the judge's opinion is not shown, so it cannot influence the grade
        print("\n" + "=" * 80)
        for document in row["documents"]:
            print(document, "\n" + "-" * 40)
        print(f"\nQuestion: {row['question']}\nAnswer: {row['answer']}")
        reply = ""
        while reply not in ("y", "n"):
            reply = input("Is every claim supported by the documents? [y/n] ").strip().lower()
        mine[row["id"]] = reply == "y"

    result = agreement(mine, {row["id"]: row["supported"] for row in rows})
    print()
    for name, value in result.items():
        print(f"{name}: {value}")
    print("Saved to", save_result(f"{args.answers}_grades", {**result, "grades": mine}))


if __name__ == "__main__":
    main()
