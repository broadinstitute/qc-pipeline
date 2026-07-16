import argparse
import json


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--input", required=True)
    ap.add_argument("--resources", required=True)
    ap.add_argument("--params", required=True)
    ap.add_argument("--log", required=True)
    args = ap.parse_args()

    print("Started script 1")
    print(f"input: {args.input}")
    print(f"resources: {args.resources}")
    print(f"params: {args.params}")
    print(f"log: {args.log}")
    print("Finished script 1")

    log = {
        "step": "script_1.py",
        "verdict": "pass",
        "metrics": {},
        "messages": ["Started script 1", "Finished script 1"],
        "artifacts": [],
    }
    with open(args.log, "w") as f:
        json.dump(log, f)


if __name__ == "__main__":
    main()
