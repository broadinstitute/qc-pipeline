import argparse
import json
import subprocess


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--input", required=True)
    ap.add_argument("--resources", required=True)
    ap.add_argument("--params", required=True)
    ap.add_argument("--log", required=True)
    args = ap.parse_args()

    print("Started script 3")
    print(f"input: {args.input}")
    print(f"resources: {args.resources}")
    print(f"params: {args.params}")
    print(f"log: {args.log}")

    plink_version = subprocess.run(
        ["plink2", "--version"], capture_output=True, text=True, check=True
    ).stdout.strip()
    print(plink_version)

    print("Finished script 3")

    log = {
        "step": "script_3.py",
        "verdict": "pass",
        "metrics": {},
        "messages": ["Started script 3", plink_version, "Finished script 3"],
        "artifacts": [],
    }
    with open(args.log, "w") as f:
        json.dump(log, f)


if __name__ == "__main__":
    main()
