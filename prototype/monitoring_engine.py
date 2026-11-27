import json
import sys
from pathlib import Path

# Ensure UTF-8 output on Windows consoles
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")


def evaluate_athlete(athlete: dict) -> dict:
    acwr = round(athlete["acute_load_7d"] / max(athlete["chronic_load_28d_avg"], 1), 2)
    drift = athlete["fatigue_drift_pct"]
    asym = athlete["asymmetry_pct"]
    readiness = athlete["readiness_score"]

    risk_points = 0
    reasons = []
    actions = []

    if acwr > 1.35:
        risk_points += 40
        reasons.append(f"Elevated ACWR ({acwr}) indicates rapid weekly load spike")
        actions.append("Reduce high-intensity volume by 20-25% for next 48 hours")
    elif acwr > 1.25:
        risk_points += 20
        reasons.append(f"Moderate ACWR ({acwr}) approaching upper load band")
        actions.append("Cap max-effort intervals and monitor next-day soreness")

    if drift > 10.0:
        risk_points += 30
        reasons.append(f"High late-session fatigue drift ({drift}%) in movement kinematics")
        actions.append("Cut sets early once velocity/form drops >8% and prioritize recovery")
    elif drift > 6.0:
        risk_points += 15
        reasons.append(f"Noticeable fatigue drift ({drift}%)")
        actions.append("Include structured active rest between high-output bouts")

    if asym > 10.0:
        risk_points += 20
        reasons.append(f"Bilateral asymmetry ({asym}%) above 10% threshold")
        actions.append("Add unilateral stability & balance drills; review movement video")
    elif asym > 7.0:
        risk_points += 10
        reasons.append(f"Mild asymmetry ({asym}%)")
        actions.append("Track left/right symmetry in warm-up and deceleration drills")

    if readiness < 65:
        risk_points += 15
        reasons.append(f"Low readiness score ({readiness}/100)")
        actions.append("Shift session focus to technical skill & mobility rather than peak load")

    if risk_points >= 55:
        status = "HIGH RISK"
    elif risk_points >= 25:
        status = "MONITOR"
    else:
        status = "OPTIMAL"

    if not actions:
        actions.append("Maintain planned periodization progression and log post-session RPE")

    return {
        "athlete_id": athlete["athlete_id"],
        "name": athlete["name"],
        "sport": athlete["sport"],
        "acwr": acwr,
        "risk_score": min(risk_points, 100),
        "status": status,
        "recent_benchmark_gain_pct": athlete.get("recent_benchmark_gain_pct", 0.0),
        "reasons": reasons,
        "recommended_actions": actions,
    }


def evaluate_coach(coach: dict, evaluated_athletes: list) -> dict:
    avg_gain = round(
        sum(a.get("recent_benchmark_gain_pct", 0.0) for a in evaluated_athletes) / max(len(evaluated_athletes), 1),
        1,
    )
    high_risk_count = sum(1 for a in evaluated_athletes if a.get("status") == "HIGH RISK")
    computed_high_risk_ratio = round(high_risk_count / max(len(evaluated_athletes), 1), 2)
    high_risk_ratio = coach.get("high_risk_athlete_ratio", computed_high_risk_ratio)

    load_fit_pts = coach["plan_vs_actual_load_alignment"] * 30
    safety_pts = max(0.0, (1.0 - high_risk_ratio)) * 25
    balance_pts = coach["roster_feedback_balance_score"] * 20
    responsiveness_pts = max(0.0, 15.0 - max(0.0, coach["feedback_turnaround_hrs"] - 4.0) * 1.5)
    progression_pts = min(10.0, avg_gain * 1.2)

    coach_score = round(load_fit_pts + safety_pts + balance_pts + responsiveness_pts + progression_pts, 1)

    coaching_tips = []
    if high_risk_count > 0:
        coaching_tips.append(
            f"{high_risk_count} athlete(s) in HIGH RISK status - review individual load caps before next session."
        )
    if coach["roster_feedback_balance_score"] < 0.80:
        coaching_tips.append(
            "Distribute technique cues and check-ins more evenly across lower-visibility squad members."
        )
    if coach["feedback_turnaround_hrs"] > 6.0:
        coaching_tips.append(
            "Share short tagged video clips and key takeaways within 4 hours of training for faster retention."
        )
    if not coaching_tips:
        coaching_tips.append("Strong load alignment, balanced squad attention, and steady athlete progression.")

    return {
        "coach_id": coach["coach_id"],
        "name": coach["name"],
        "coach_effectiveness_score": coach_score,
        "squad_avg_benchmark_gain_pct": avg_gain,
        "coaching_insights": coaching_tips,
    }


def main():
    data_path = Path(__file__).resolve().parent / "sample_telemetry.json"
    with open(data_path, "r", encoding="utf-8") as f:
        payload = json.load(f)

    print("=== ATHLETE PERFORMANCE & RISK REPORT ===")
    athlete_evals = []
    for ath in payload["athletes"]:
        res = evaluate_athlete(ath)
        athlete_evals.append(res)
        print(f"\n{res['name']} ({res['athlete_id']}) - {res['sport']}")
        print(f"  Status: {res['status']} | Risk Score: {res['risk_score']}/100 | ACWR: {res['acwr']}")
        for r in res["reasons"]:
            print(f"  - Signal: {r}")
        for act in res["recommended_actions"]:
            print(f"  - Action: {act}")

    print("\n=== COACH PERFORMANCE REPORT ===")
    for coach in payload["coaches"]:
        c_res = evaluate_coach(coach, athlete_evals)
        print(f"\n{c_res['name']} ({c_res['coach_id']})")
        print(f"  Effectiveness Score: {c_res['coach_effectiveness_score']}/100")
        print(f"  Avg Squad Benchmark Gain: +{c_res['squad_avg_benchmark_gain_pct']}%")
        for tip in c_res["coaching_insights"]:
            print(f"  - Insight: {tip}")


if __name__ == "__main__":
    main()
