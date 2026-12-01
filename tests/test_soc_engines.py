import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "beginner_level" / "task2_traffic_patterns"))
sys.path.insert(0, str(ROOT / "intermediate_level" / "task2_alert_rules"))

from traffic_analysis import analyze_traffic  # noqa: E402
from alert_engine import evaluate_alert_rules  # noqa: E402


class TestTrafficAnalysis(unittest.TestCase):
    def test_detects_critical_traffic_anomalies(self):
        csv_path = ROOT / "beginner_level" / "task2_traffic_patterns" / "sample_traffic_dataset.csv"
        anomalies, baseline = analyze_traffic(str(csv_path))
        self.assertGreater(baseline, 0)
        self.assertEqual(len(anomalies), 4)
        dates = {row["date"] for row, _z, _diff in anomalies}
        self.assertEqual(dates, {"2026-11-04", "2026-11-12", "2026-11-18", "2026-11-19"})
        for row, _z, diff_pct in anomalies:
            self.assertGreaterEqual(abs(diff_pct), 70.0)
            self.assertIn("date", row)


class TestAlertEngine(unittest.TestCase):
    def test_sample_telemetry_triggers_all_five_rules(self):
        sample_path = ROOT / "intermediate_level" / "task2_alert_rules" / "sample_telemetry.json"
        with open(sample_path, "r", encoding="utf-8") as f:
            payload = json.load(f)
        alerts = evaluate_alert_rules(payload)
        rule_ids = {a["rule_id"] for a in alerts}
        self.assertEqual(
            rule_ids,
            {
                "ALERT-RULE-001",
                "ALERT-RULE-002",
                "ALERT-RULE-003",
                "ALERT-RULE-004",
                "ALERT-RULE-005",
            },
        )

    def test_healthy_baseline_triggers_no_alerts(self):
        healthy = {
            "metrics": {
                "traffic_sessions_current": 1000,
                "traffic_sessions_baseline": 1000,
                "social_review": {"rating": 5, "author_followers": 1200, "text": "Great service"},
                "p95_latency_ms": 350,
                "latency_consecutive_breaches": 0,
                "total_requests_5min": 500,
                "http_5xx_count": 1,
                "failed_logins_per_min": 2,
                "failed_login_target_usernames": 1,
            }
        }
        self.assertEqual(evaluate_alert_rules(healthy), [])


if __name__ == "__main__":
    unittest.main()
