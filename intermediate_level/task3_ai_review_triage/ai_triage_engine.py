import csv
import os
from collections import Counter


def evaluate_triage_accuracy(csv_path: str):
    total = 0
    matches = 0
    mismatches = []
    error_types = Counter()

    with open(csv_path, "r", encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f)
        for r in reader:
            total += 1
            status = (r.get("Agreement_Status") or "").strip()
            if status == "Match":
                matches += 1
            else:
                mismatches.append(r)
                raw_analysis = (r.get("AI_Error_Analysis") or "").strip()
                err_category = raw_analysis.split(":")[0].strip() if raw_analysis else "Uncategorized"
                error_types[err_category or "Uncategorized"] += 1

    accuracy_pct = (matches / total) * 100 if total > 0 else 0.0

    print("=" * 70)
    print("      AI-ASSISTED CUSTOMER REVIEW TRIAGE ACCURACY BENCHMARK")
    print("=" * 70)
    print(f"Total Customer Messages Evaluated: {total}")
    print(f"Correct Classifications:           {matches}")
    print(f"Misclassifications / Errors:       {len(mismatches)}")
    print(f"Overall AI Classification Accuracy: {accuracy_pct:.1f}%\n")

    print("Breakdown of AI Misclassification Patterns:")
    print("-" * 55)
    for err, count in error_types.items():
        print(f" - {err:<32}: {count} occurrences")
    print("-" * 55)

    print("\nDetailed Review of AI Mistakes:")
    for m in mismatches:
        msg_id = m.get("Message_ID") or "UNKNOWN"
        msg_text = (m.get("Customer_Message") or "")[:60]
        print(f"\n[{msg_id}] Text: \"{msg_text}...\"")
        print(f"   Human Ground Truth : Urgency: {m.get('Human_Urgency', '')} | Topic: {m.get('Human_Topic', '')}")
        print(f"   AI Model Prediction: Urgency: {m.get('AI_Urgency', '')} | Topic: {m.get('AI_Topic', '')}")
        print(f"   Analysis: {m.get('AI_Error_Analysis', '')}")

    return {
        "total": total,
        "matches": matches,
        "mismatches": len(mismatches),
        "accuracy_pct": accuracy_pct,
        "error_types": dict(error_types),
    }


if __name__ == "__main__":
    csv_file = os.path.join(os.path.dirname(__file__), "reviews_triage_comparison.csv")
    evaluate_triage_accuracy(csv_file)
