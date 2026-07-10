import html

_ORDER = {"pass": 0, "warn": 1, "fail": 2}


def aggregate_verdict(step_logs):
    worst = "pass"
    for log in step_logs:
        v = log.get("verdict", "pass")
        if _ORDER.get(v, 0) > _ORDER[worst]:
            worst = v
    return worst


def build_report(step_logs):
    rows = []
    for log in step_logs:
        metrics = ", ".join(f"{k}={v}" for k, v in log.get("metrics", {}).items())
        messages = "; ".join(log.get("messages", []))
        rows.append(
            "<tr><td>{step}</td><td>{verdict}</td><td>{metrics}</td><td>{messages}</td></tr>".format(
                step=html.escape(str(log.get("step", ""))),
                verdict=html.escape(str(log.get("verdict", ""))),
                metrics=html.escape(metrics),
                messages=html.escape(messages),
            )
        )
    overall = aggregate_verdict(step_logs)
    return (
        "<html><head><title>QC Report</title></head><body>"
        f"<h1>QC Report</h1><p>Overall verdict: <strong>{html.escape(overall)}</strong></p>"
        "<table border='1'><tr><th>Step</th><th>Verdict</th><th>Metrics</th><th>Messages</th></tr>"
        + "".join(rows)
        + "</table></body></html>"
    )
