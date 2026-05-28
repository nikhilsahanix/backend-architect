#!/usr/bin/env python3
"""
score_architecture.py — weighted architecture scoring for the backend-architect skill.

Implements the weighted scoring model from references/decision-matrix.md, then runs a
Monte Carlo simulation (treating each dimension score as a draw from N(score, 1)) to
report a probability distribution over architecture bands. If the second-most-likely band
holds >30% of the mass, it prints a "talk to a human" flag — that is the signal to ask the
user a clarifying question instead of committing to an architecture.

No third-party dependencies — standard library only. Run with --help for usage.

NOTE ON THE THREE NEGATIVE-WEIGHT (penalty) DIMENSIONS:
  data_consistency, latency, and budget all *penalize* the microservices score, because
  strong consistency, tight latency, and a lean budget each make distribution harder. So
  the high-penalty end maps to the high score (multiplied by the negative weight). In
  particular, a LEAN budget scores 5 (penalty), a GENEROUS budget scores 0 (no penalty) —
  this is the economically sensible direction and is documented in the ADR template.
"""

import argparse
import json
import random
from collections import Counter

# (label, weight). Negative weights are penalties against the microservices score.
WEIGHTS = {
    "team_size": 3,
    "peak_rps": 2,
    "deploy_pressure": 3,
    "domain_count": 2,
    "tech_heterogeneity": 2,
    "compliance": 2,
    "ops_maturity": 2,
    "data_consistency": -2,   # penalty: strong ACID -> high score -> lowers S
    "latency": -1,            # penalty: strict p95 -> high score -> lowers S
    "budget": -2,             # penalty: lean budget -> high score -> lowers S
}

BANDS = [
    (25, "MODULAR_MONOLITH", "Modular Monolith"),
    (50, "MONOLITH_PLUS_EXTRACTION", "Modular Monolith + selective extraction (1-3 services)"),
    (75, "SELECTIVE_MICROSERVICES", "Selective microservices (5-10) on a shared platform"),
    (float("inf"), "FULL_MICROSERVICES", "Full microservices on a managed platform"),
]


def band_for(score):
    for threshold, key, label in BANDS:
        if score < threshold:
            return key, label
    return BANDS[-1][1], BANDS[-1][2]


# ---- per-dimension 0..5 scoring (0 = monolith-leaning, 5 = microservices-leaning) ----

def score_team_size(n):
    for limit, s in [(5, 0), (10, 1), (20, 2), (30, 3), (50, 4)]:
        if n <= limit:
            return s
    return 5


def score_peak_rps(rps):
    for limit, s in [(100, 0), (500, 1), (1000, 2), (10000, 3), (50000, 4)]:
        if rps < limit:
            return s
    return 5


def score_deploy_pressure(v):
    return {"low": 0, "medium": 2.5, "high": 5}[v]


def score_domain_count(n):
    return min(max(n - 1, 0), 5)


def score_tech_heterogeneity(v):
    return {"uniform": 0, "mixed": 5}[v]


def score_compliance(v):
    return {"none": 0, "gdpr": 2, "soc2": 2, "pci": 4, "hipaa": 4, "multi": 5}[v]


def score_ops_maturity(v):
    return {"none": 0, "basic": 2, "k8s": 4, "mesh": 5}[v]


def score_data_consistency(v):
    # penalty dimension: strong consistency penalizes microservices
    return {"eventual": 0, "strong": 5}[v]


def score_latency(ms):
    # penalty dimension: lower (stricter) latency budget penalizes microservices
    if ms > 500:
        return 0
    if ms > 200:
        return 2
    if ms >= 50:
        return 4
    return 5


def score_budget(v):
    # penalty dimension: a leaner budget penalizes microservices more
    return {"generous": 0, "standard": 2.5, "lean": 5}[v]


def build_scores(a):
    return {
        "team_size": score_team_size(a.team_size),
        "peak_rps": score_peak_rps(a.peak_rps),
        "deploy_pressure": score_deploy_pressure(a.deploy_pressure),
        "domain_count": score_domain_count(a.domain_count),
        "tech_heterogeneity": score_tech_heterogeneity(a.tech_heterogeneity),
        "compliance": score_compliance(a.compliance),
        "ops_maturity": score_ops_maturity(a.ops_maturity),
        "data_consistency": score_data_consistency(a.data_consistency),
        "latency": score_latency(a.latency_p95_ms),
        "budget": score_budget(a.budget),
    }


def weighted_sum(scores):
    return sum(WEIGHTS[k] * v for k, v in scores.items())


def monte_carlo(scores, samples=1000, seed=42):
    """Each dimension score ~ N(score, 1), clamped to [0, 5]. Returns band-mass dict."""
    rng = random.Random(seed)
    counts = Counter()
    for _ in range(samples):
        s = 0.0
        for k, base in scores.items():
            drawn = min(5.0, max(0.0, rng.gauss(base, 1.0)))
            s += WEIGHTS[k] * drawn
        counts[band_for(s)[1]] += 1
    return {label: counts.get(label, 0) / samples for _, _, label in BANDS}


def main():
    p = argparse.ArgumentParser(
        description="Weighted architecture scoring with Monte Carlo (backend-architect).")
    p.add_argument("--team-size", type=int, required=True, dest="team_size")
    p.add_argument("--peak-rps", type=int, required=True, dest="peak_rps")
    p.add_argument("--avg-rps", type=int, default=0, dest="avg_rps",
                   help="recorded for the ADR; does not affect the weighted score")
    p.add_argument("--latency-p95-ms", type=int, required=True, dest="latency_p95_ms")
    p.add_argument("--domain-count", type=int, required=True, dest="domain_count")
    p.add_argument("--tech-heterogeneity", choices=["uniform", "mixed"], default="uniform")
    p.add_argument("--compliance",
                   choices=["none", "pci", "hipaa", "gdpr", "soc2", "multi"], default="none")
    p.add_argument("--ops-maturity",
                   choices=["none", "basic", "k8s", "mesh"], default="basic")
    p.add_argument("--data-consistency",
                   choices=["strong", "eventual"], default="strong")
    p.add_argument("--deploy-pressure",
                   choices=["low", "medium", "high"], default="low", dest="deploy_pressure")
    p.add_argument("--budget",
                   choices=["lean", "standard", "generous"], default="standard")
    p.add_argument("--samples", type=int, default=1000)
    p.add_argument("--json", action="store_true", help="emit machine-readable JSON only")
    a = p.parse_args()

    scores = build_scores(a)
    S = weighted_sum(scores)
    point_key, point_label = band_for(S)
    dist = monte_carlo(scores, samples=a.samples)

    ranked = sorted(dist.items(), key=lambda kv: kv[1], reverse=True)
    modal_label, modal_mass = ranked[0]
    second_mass = ranked[1][1] if len(ranked) > 1 else 0.0
    talk_to_human = second_mass > 0.30

    result = {
        "weighted_score": round(S, 2),
        "point_estimate_band": point_label,
        "dimension_scores": scores,
        "distribution": {k: round(v, 3) for k, v in dist.items()},
        "modal_band": modal_label,
        "modal_mass": round(modal_mass, 3),
        "second_band_mass": round(second_mass, 3),
        "talk_to_human": talk_to_human,
    }

    if a.json:
        print(json.dumps(result, indent=2))
        return

    print("\n=== Backend Architecture Score ===")
    print(f"Weighted score S = {S:.1f}")
    print(f"Point-estimate band: {point_label}\n")
    print("Per-dimension scores (0=monolith .. 5=microservices), weight in []:")
    for k, v in scores.items():
        print(f"  {k:<20} {v:>4}   [w={WEIGHTS[k]:+d}]  -> {WEIGHTS[k]*v:+.1f}")
    print("\nMonte Carlo distribution over bands "
          f"({a.samples} samples, score ~ N(s, 1)):")
    for label, mass in ranked:
        bar = "#" * int(round(mass * 40))
        print(f"  {mass*100:5.1f}%  {bar:<40} {label}")
    print()
    if talk_to_human:
        print("⚠  TALK TO A HUMAN: the second-most-likely band holds "
              f"{second_mass*100:.0f}% of the mass (>30%). The decision is genuinely "
              "close — ask the user a clarifying question before committing.")
    else:
        print(f"Recommendation: {modal_label} "
              f"(modal mass {modal_mass*100:.0f}%).")
    print()


if __name__ == "__main__":
    main()
