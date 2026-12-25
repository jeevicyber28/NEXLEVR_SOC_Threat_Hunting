import json
import math
import os
import re
from typing import Any, Dict, List


def _as_number(value: Any, default: float = 0.0) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return default
    num = float(value)
    return num if math.isfinite(num) else default


def evaluate_alert_rules(telemetry_data: Dict[str, Any]) -> List[Dict[str, Any]]:
    metrics = telemetry_data.get("metrics") or {}
    fired_alerts = []

    # Rule 1: Traffic Collapse >= 30%
    curr_traffic = _as_number(metrics.get("traffic_sessions_current"))
    base_traffic = _as_number(metrics.get("traffic_sessions_baseline"))
    if base_traffic > 0:
        traffic_drop_pct = ((base_traffic - curr_traffic) / base_traffic) * 100
        if traffic_drop_pct >= 30.0:
            fired_alerts.append({
                "rule_id": "ALERT-RULE-001",
                "name": "Traffic Volume Collapse",
                "severity": "P1 - Critical",
                "evidence": f"Traffic dropped by {traffic_drop_pct:.1f}% below baseline ({curr_traffic} vs {base_traffic} expected)",
                "false_alarm_risk": "12% (Check holidays, maintenance window)"
            })

    # Rule 2: Escalated Negative Sentiment
    rev = metrics.get("social_review") or {}
    keywords = ["breach", "scam", "data leak", "down", "unauthorized"]
    raw_text = rev.get("text")
    rev_text = raw_text if isinstance(raw_text, str) else ""
    has_keyword = any(re.search(rf"\b{k}\b", rev_text, re.I) for k in keywords)
    rating = rev.get("rating", 5)
    followers = rev.get("author_followers", 0)
    valid_rating = not isinstance(rating, bool) and isinstance(rating, (int, float)) and math.isfinite(rating)
    valid_followers = not isinstance(followers, bool) and isinstance(followers, (int, float)) and math.isfinite(followers)
    if (
        valid_rating
        and valid_followers
        and rating <= 1
        and followers > 500
        and has_keyword
    ):
        fired_alerts.append({
            "rule_id": "ALERT-RULE-002",
            "name": "Negative Sentiment & Brand Crisis",
            "severity": "P2 - High",
            "evidence": f"1-star review by account with {followers} followers containing critical risk terms",
            "false_alarm_risk": "18% (Verify sarcasm, brand name collision)"
        })

    # Rule 3: Latency & Core Web Vitals Degradation
    p95 = _as_number(metrics.get("p95_latency_ms"))
    consec = int(_as_number(metrics.get("latency_consecutive_breaches")))
    if p95 > 2500 and consec >= 3:
        fired_alerts.append({
            "rule_id": "ALERT-RULE-003",
            "name": "Site Latency Degradation (p95)",
            "severity": "P2 - High",
            "evidence": f"p95 latency is {p95}ms exceeding 2500ms threshold for {consec} consecutive checks",
            "false_alarm_risk": "8% (Check single-probe network congestion)"
        })

    # Rule 4: HTTP 5xx Server Error Rate Spike
    total_req = int(_as_number(metrics.get("total_requests_5min")))
    errors_5xx = int(_as_number(metrics.get("http_5xx_count")))
    err_rate = (errors_5xx / total_req * 100) if total_req > 0 else 0
    if total_req >= 100 and err_rate >= 5.0:
        fired_alerts.append({
            "rule_id": "ALERT-RULE-004",
            "name": "HTTP 5xx Server Error Rate Spike",
            "severity": "P1 - Critical",
            "evidence": f"5xx error rate at {err_rate:.2f}% ({errors_5xx}/{total_req} requests)",
            "false_alarm_risk": "5% (Check rolling redeployments)"
        })

    # Rule 5: Threat Hunting Credential Stuffing
    failed_logins = _as_number(metrics.get("failed_logins_per_min"))
    target_users = int(_as_number(metrics.get("failed_login_target_usernames")))
    if failed_logins > 50 and target_users > 15:
        fired_alerts.append({
            "rule_id": "ALERT-RULE-005",
            "name": "Credential Stuffing & Brute Force",
            "severity": "P1 - Critical",
            "evidence": f"{failed_logins} failed auth/min targeting {target_users} unique accounts from IP {metrics.get('source_ip')}",
            "false_alarm_risk": "3% (Corporate proxy password sync issue)"
        })

    return fired_alerts


if __name__ == "__main__":
    sample_file = os.path.join(os.path.dirname(__file__), "sample_telemetry.json")
    with open(sample_file, "r", encoding="utf-8") as f:
        data = json.load(f)

    alerts = evaluate_alert_rules(data)
    print("=" * 70)
    print("         NEXLEVR SOC ALERT ENGINE EVALUATION SUMMARY")
    print("=" * 70)
    print(f"Timestamp: {data.get('timestamp')}")
    print(f"Total Rules Triggered: {len(alerts)}\n")

    for a in alerts:
        print(f"[{a['severity']}] {a['rule_id']}: {a['name']}")
        print(f"  -> Evidence: {a['evidence']}")
        print(f"  -> False Alarm Risk: {a['false_alarm_risk']}\n")
