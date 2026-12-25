import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "beginner_level" / "task2_traffic_patterns"))
sys.path.insert(0, str(ROOT / "intermediate_level" / "task2_alert_rules"))
sys.path.insert(0, str(ROOT / "intermediate_level" / "task3_ai_review_triage"))
sys.path.insert(0, str(ROOT / "advanced_level" / "task2_ai_monitoring_assistant"))

from traffic_analysis import analyze_traffic  # noqa: E402
from alert_engine import evaluate_alert_rules  # noqa: E402
from ai_triage_engine import evaluate_triage_accuracy  # noqa: E402
from ai_monitoring_assistant import AIMonitoringAssistant  # noqa: E402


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

    def test_handles_small_and_empty_datasets(self):
        with tempfile.TemporaryDirectory() as tmp:
            empty_csv = Path(tmp) / "empty.csv"
            empty_csv.write_text(
                "Date,Sessions,Users,Pageviews,Bounce_Rate_Pct,Avg_Duration_Sec,Error_5xx_Pct,Bot_Probability_Score\n",
                encoding="utf-8",
            )
            self.assertEqual(analyze_traffic(str(empty_csv)), ([], 0.0))

            small_csv = Path(tmp) / "small.csv"
            small_csv.write_text(
                "\n".join([
                    "Date,Sessions,Users,Pageviews,Bounce_Rate_Pct,Avg_Duration_Sec,Error_5xx_Pct,Bot_Probability_Score",
                    "2026-12-01,100,80,200,40.0,60.0,0.1,0.05",
                    "2026-12-02,100,80,200,40.0,60.0,0.1,0.05",
                ]),
                encoding="utf-8",
            )
            anomalies, baseline = analyze_traffic(str(small_csv))
            self.assertEqual(anomalies, [])
            self.assertAlmostEqual(baseline, 100.0)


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

    def test_zero_baseline_and_missing_review_fields_do_not_crash(self):
        sparse = {
            "metrics": {
                "traffic_sessions_current": None,
                "traffic_sessions_baseline": 0,
                "p95_latency_ms": None,
                "latency_consecutive_breaches": None,
                "total_requests_5min": None,
                "http_5xx_count": None,
                "failed_logins_per_min": None,
                "failed_login_target_usernames": None,
                "social_review": {"rating": None, "author_followers": None, "text": None},
            }
        }
        self.assertEqual(evaluate_alert_rules(sparse), [])

    def test_rejects_bool_nan_inf_and_non_string_review_text(self):
        malformed = {
            "metrics": {
                "traffic_sessions_current": float("nan"),
                "traffic_sessions_baseline": float("inf"),
                "p95_latency_ms": float("inf"),
                "latency_consecutive_breaches": 5,
                "social_review": {"rating": False, "author_followers": 999, "text": ["breach"]},
            }
        }
        self.assertEqual(evaluate_alert_rules(malformed), [])


class TestTriageAndAssistant(unittest.TestCase):
    def test_triage_accuracy_benchmark_and_empty_csv(self):
        csv_path = ROOT / "intermediate_level" / "task3_ai_review_triage" / "reviews_triage_comparison.csv"
        stats = evaluate_triage_accuracy(str(csv_path))
        self.assertGreater(stats["total"], 0)
        self.assertGreaterEqual(stats["accuracy_pct"], 0.0)

        with tempfile.TemporaryDirectory() as tmp:
            empty_csv = Path(tmp) / "empty.csv"
            empty_csv.write_text(
                "Message_ID,Customer_Message,Human_Urgency,Human_Topic,AI_Urgency,AI_Topic,Agreement_Status,AI_Error_Analysis\n",
                encoding="utf-8",
            )
            empty_stats = evaluate_triage_accuracy(str(empty_csv))
            self.assertEqual(empty_stats["total"], 0)
            self.assertEqual(empty_stats["accuracy_pct"], 0.0)

    def test_triage_handles_utf8_bom_and_missing_status(self):
        with tempfile.TemporaryDirectory() as tmp:
            bom_csv = Path(tmp) / "bom.csv"
            bom_csv.write_text(
                "\n".join([
                    "Message_ID,Customer_Message,Human_Urgency,Human_Topic,AI_Urgency,AI_Topic,Agreement_Status,AI_Error_Analysis",
                    "M1,“Alert delayed” — urgent,High,Alerts,High,Alerts,Match,",
                    "M2,Missing status row,Low,UI,High,Billing,,",
                ]),
                encoding="utf-8-sig",
            )
            stats = evaluate_triage_accuracy(str(bom_csv))
            self.assertEqual(stats["total"], 2)
            self.assertEqual(stats["matches"], 1)
            self.assertEqual(stats["mismatches"], 1)
            self.assertEqual(stats["error_types"], {"Uncategorized": 1})

    def test_monitoring_assistant_handles_sparse_signals(self):
        with tempfile.TemporaryDirectory() as tmp:
            sparse_json = Path(tmp) / "sparse.json"
            sparse_json.write_text(
                json.dumps({
                    "date": "2026-12-08",
                    "signals": {
                        "customer_feedback": [{"rating": 1}],
                        "social_mentions": [{"text": "webhook timeout observed"}],
                        "threat_and_security": {},
                    },
                }),
                encoding="utf-8",
            )
            assistant = AIMonitoringAssistant(str(sparse_json))
            summary = assistant.generate_executive_summary()
            self.assertEqual(summary["date"], "2026-12-08")
            self.assertEqual(len(summary["action_items"]), 2)
            self.assertEqual([a["id"] for a in summary["action_items"]], ["ACT-01", "ACT-02"])
            self.assertIn("N/A", summary["key_highlights"][1])
            self.assertIn("ATTENTION REQUIRED", summary["health_score"])

    def test_monitoring_assistant_handles_none_fields_bool_rating_and_degraded_uptime(self):
        with tempfile.TemporaryDirectory() as tmp:
            sparse_json = Path(tmp) / "nulls.json"
            sparse_json.write_text(
                json.dumps({
                    "date": "2026-12-25",
                    "signals": {
                        "uptime_and_health": {"uptime_24h_pct": 97.5},
                        "customer_feedback": [{"rating": False}, {"rating": None}, {"rating": 1}, {"rating": 2}],
                        "social_mentions": [{"text": None}, {"text": "API timeout"}],
                        "threat_and_security": {"waf_threats_blocked": True},
                    },
                }),
                encoding="utf-8",
            )
            assistant = AIMonitoringAssistant(str(sparse_json))
            summary = assistant.generate_executive_summary()
            self.assertEqual([a["id"] for a in summary["action_items"]], ["ACT-01", "ACT-02", "ACT-03"])
            self.assertTrue(summary["health_score"].startswith("DEGRADED"))
            self.assertIn("0 malicious probes", summary["key_highlights"][2])


if __name__ == "__main__":
    unittest.main()
