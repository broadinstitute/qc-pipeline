import argparse
import json
import os


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--input", required=True)
    ap.add_argument("--resources", required=True)
    ap.add_argument("--params", required=True)
    ap.add_argument("--log", required=True)
    args = ap.parse_args()

    print("Started script 2")
    print(f"input: {args.input}")
    print(f"resources: {args.resources}")
    print(f"params: {args.params}")
    print(f"log: {args.log}")

    ref_path = os.path.join(args.resources, "nick_test_ref.txt")
    ref_size = os.path.getsize(ref_path)
    print(f"nick_test_ref.txt size: {ref_size} bytes")

    print("Finished script 2")

    log = {
        "step": "script_2.py",
        "verdict": "pass",
        "metrics": {"nick_test_ref_bytes": ref_size},
        "messages": ["Started script 2", "Finished script 2"],
        "artifacts": [],
    }
    with open(args.log, "w") as f:
        json.dump(log, f)


if __name__ == "__main__":
    main()
