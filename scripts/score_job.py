#!/usr/bin/env python3
"""Compute a weighted job-fit score from per-category subscores.

This script does ONLY arithmetic. Producing the subscores themselves (role_fit,
career_upside, design_maturity, ai_relevance, compensation, location,
personal_interest — each 0-100) requires reading the job description against the
user's profile and portfolio, which is a judgment call for the calling agent, not
this script. Keeping the math separate from the judgment means the rubric can be
audited and unit-tested independently of any single evaluation.

Usage:
    echo '{"role_fit": 85, "career_upside": 70, "design_maturity": 60,
           "ai_relevance": 90, "compensation": 50, "location": 100,
           "personal_interest": 75}' | python3 scripts/score_job.py

Reads weights and recommendation thresholds from profile/preferences.json unless
overridden with --weights/--thresholds (JSON strings), for use in tests.

Output: {"score": 0-100, "recommendation": "APPLY"|"CONSIDER"|"SKIP",
         "weights_used": {...}, "contributions": {category: points}}
"""
import json
import sys

DEFAULT_THRESHOLDS = {"apply_min_score": 80, "consider_min_score": 60}

def load_preferences():
    try:
        with open("profile/preferences.json") as f:
            return json.load(f)
    except FileNotFoundError:
        return {}

def main():
    args = sys.argv[1:]
    weights_override = None
    thresholds_override = None
    i = 0
    while i < len(args):
        if args[i] == "--weights":
            weights_override = json.loads(args[i + 1])
            i += 2
        elif args[i] == "--thresholds":
            thresholds_override = json.loads(args[i + 1])
            i += 2
        else:
            i += 1

    subscores = json.loads(sys.stdin.read())

    prefs = load_preferences()
    weights = weights_override or prefs.get("scoring_weights") or {
        "role_fit": 0.25, "career_upside": 0.20, "design_maturity": 0.15,
        "ai_relevance": 0.15, "compensation": 0.10, "location": 0.10,
        "personal_interest": 0.05,
    }
    thresholds = thresholds_override or prefs.get("recommendation_thresholds") or DEFAULT_THRESHOLDS

    weight_sum = round(sum(weights.values()), 4)
    if weight_sum != 1.0:
        print(json.dumps({
            "error": f"scoring_weights must sum to 1.0, got {weight_sum}. Fix profile/preferences.json."
        }), file=sys.stderr)
        sys.exit(1)

    missing = [k for k in weights if k not in subscores]
    if missing:
        print(json.dumps({
            "error": f"missing subscores for weighted categories: {missing}"
        }), file=sys.stderr)
        sys.exit(1)

    contributions = {}
    total = 0.0
    for category, weight in weights.items():
        val = float(subscores[category])
        if not (0 <= val <= 100):
            print(json.dumps({"error": f"subscore '{category}'={val} out of range 0-100"}), file=sys.stderr)
            sys.exit(1)
        points = val * weight
        contributions[category] = round(points, 2)
        total += points

    score = round(total)
    if score >= thresholds["apply_min_score"]:
        recommendation = "APPLY"
    elif score >= thresholds["consider_min_score"]:
        recommendation = "CONSIDER"
    else:
        recommendation = "SKIP"

    print(json.dumps({
        "score": score,
        "recommendation": recommendation,
        "weights_used": weights,
        "contributions": contributions,
        "thresholds_used": thresholds,
    }, indent=2))

if __name__ == "__main__":
    main()
