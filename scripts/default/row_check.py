import argparse
import csv
import json


def in_unit_interval(x):
    try:
        return 0.0 <= float(x) <= 1.0
    except (TypeError, ValueError):
        return False


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--input", required=True)
    ap.add_argument("--resources", required=True)
    ap.add_argument("--params", required=True)
    ap.add_argument("--log", required=True)
    args = ap.parse_args()

    with open(args.params) as f:
        params = json.load(f)
    colmap = params["column_mapping"]
    p_col = colmap["pvalue"]
    eaf_col = colmap["effect_allele_freq"]

    with open(args.input, newline="") as f:
        reader = csv.DictReader(f, delimiter="\t")
        fieldnames = reader.fieldnames
        rows = list(reader)

    total = len(rows)
    kept = [
        r for r in rows
        if in_unit_interval(r.get(p_col)) and in_unit_interval(r.get(eaf_col))
    ]
    errors = total - len(kept)

    with open(args.input, "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames, delimiter="\t")
        writer.writeheader()
        writer.writerows(kept)

    log = {
        "step": "row_check.py",
        "verdict": "pass" if errors == 0 else "warn",
        "metrics": {"total_rows": total, "errors_found": errors, "rows_kept": len(kept)},
        "messages": [] if errors == 0 else [f"Dropped {errors} rows with out-of-range P or EAF"],
        "artifacts": [],
    }
    with open(args.log, "w") as f:
        json.dump(log, f)


if __name__ == "__main__":
    main()
