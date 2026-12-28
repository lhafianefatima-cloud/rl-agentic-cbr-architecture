from __future__ import annotations

import json
import math
import time
from pathlib import Path
from typing import Any

STATES = ("reutilisable", "reparable", "recyclable", "a_eliminer")
DECISIONS = (
    "remise_en_stock",
    "reparation",
    "recyclage",
    "elimination",
    "revue_humaine",
)
ROLES = ("controle", "collecte", "tri", "traitement", "elimination")

STATE_TO_DECISION = {
    "reutilisable": "remise_en_stock",
    "reparable": "reparation",
    "recyclable": "recyclage",
    "a_eliminer": "elimination",
}

DECISION_TO_ROLE = {
    "remise_en_stock": "tri",
    "reparation": "traitement",
    "recyclage": "traitement",
    "elimination": "elimination",
    "revue_humaine": "controle",
}

REQUIRED_FIELDS = (
    "case_id",
    "product_category",
    "declared_condition",
    "diagnostic_completed",
    "completeness_score",
    "estimated_residual_value_cad",
    "estimated_repair_cost_cad",
    "warranty_active",
    "bayesian_state_probs",
    "confidence_score",
)


def validate_case(case: dict[str, Any]) -> list[str]:
    """Valide les contraintes essentielles du contrat ontologique data/schema.json."""
    errors: list[str] = []
    for field in REQUIRED_FIELDS:
        if field not in case:
            errors.append(f"Champ requis manquant : {field}")

    probs = case.get("bayesian_state_probs", {})
    if not isinstance(probs, dict) or set(probs.keys()) != set(STATES):
        errors.append("bayesian_state_probs doit contenir exactement les 4 etats.")
    else:
        total = sum(float(probs[s]) for s in STATES)
        if not math.isclose(total, 1.0, abs_tol=1e-3):
            errors.append(f"Somme des probabilites invalide : {total:.4f}")

    comp = case.get("completeness_score")
    if comp is not None and not (0.0 <= float(comp) <= 1.0):
        errors.append("completeness_score hors intervalle [0, 1].")

    conf = case.get("confidence_score")
    if conf is not None and not (0.0 <= float(conf) <= 1.0):
        errors.append("confidence_score hors intervalle [0, 1].")

    return errors


def load_historical_cases(path: Path) -> list[dict[str, Any]]:
    with path.open("r", encoding="utf-8") as handle:
        return json.load(handle)


def case_similarity(query: dict[str, Any], candidate: dict[str, Any]) -> float:
    """Similarite ponderee CBR entre un dossier entrant et un cas historique."""
    cat_match = 1.0 if query["product_category"] == candidate["product_category"] else 0.0
    cond_match = 1.0 if query["declared_condition"] == candidate["declared_condition"] else 0.0
    defect_match = 1.0 if query.get("defect_code") == candidate.get("defect_code") else 0.0
    warranty_match = 1.0 if query["warranty_active"] == candidate["warranty_active"] else 0.0

    q_val = max(float(query["estimated_residual_value_cad"]), 1.0)
    c_val = max(float(candidate["estimated_residual_value_cad"]), 1.0)
    val_sim = max(0.0, 1.0 - abs(q_val - c_val) / max(q_val, c_val))

    prob_l1 = sum(
        abs(float(query["bayesian_state_probs"][s]) - float(candidate["bayesian_state_probs"][s]))
        for s in STATES
    )
    prob_sim = max(0.0, 1.0 - 0.5 * prob_l1)

    return round(
        0.15 * cat_match
        + 0.15 * cond_match
        + 0.15 * defect_match
        + 0.05 * warranty_match
        + 0.15 * val_sim
        + 0.35 * prob_sim,
        4,
    )


def retrieve_top_k(
    query: dict[str, Any],
    cases: list[dict[str, Any]],
    k: int = 2,
) -> list[dict[str, Any]]:
    scored = []
    for item in cases:
        if item.get("case_id") == query.get("case_id"):
            continue
        scored.append(
            {
                "case_id": item["case_id"],
                "similarity": case_similarity(query, item),
                "decision": item["decision"],
                "rationale": item.get("rationale", ""),
            }
        )
    scored.sort(key=lambda row: row["similarity"], reverse=True)
    return scored[:k]


def mcdm_expected_utility(case: dict[str, Any]) -> dict[str, float]:
    """Score multicritere (valeur nette, delai, impact circulaire) pondere par P(etat)."""
    probs = case["bayesian_state_probs"]
    residual = float(case["estimated_residual_value_cad"])
    repair = float(case["estimated_repair_cost_cad"])
    days = float(case.get("estimated_processing_days", 7))
    env = float(case.get("environmental_recovery_score", 0.5))

    delay_score = max(0.0, 1.0 - days / 20.0)
    net_repair_ratio = max(0.0, min(1.0, (residual - repair) / max(residual, 1.0)))

    raw = {
        "remise_en_stock": float(probs["reutilisable"]) * (0.55 + 0.25 * env + 0.20 * delay_score),
        "reparation": float(probs["reparable"]) * (0.50 * net_repair_ratio + 0.30 * env + 0.20 * delay_score),
        "recyclage": float(probs["recyclable"]) * (0.35 + 0.45 * env + 0.20 * delay_score),
        "elimination": float(probs["a_eliminer"]) * (0.60 + 0.40 * (1.0 - env)),
    }
    return {k: round(v, 4) for k, v in raw.items()}


def has_input_contradiction(case: dict[str, Any]) -> bool:
    return (
        case.get("declared_condition") in ("neuf_ouvert", "bon_etat")
        and case.get("defect_code") is not None
        and not bool(case.get("diagnostic_completed"))
    )


def route_return(
    case: dict[str, Any],
    historical_cases: list[dict[str, Any]],
    completeness_threshold: float = 0.70,
    confidence_threshold: float = 0.65,
) -> dict[str, Any]:
    errors = validate_case(case)
    if errors:
        return {
            "case_id": case.get("case_id", "INCONNU"),
            "prometheus_role": "controle",
            "decision": "revue_humaine",
            "rationale": " ; ".join(errors),
            "top_similar_cases": [],
            "mcdm_scores": {},
        }

    top_cases = retrieve_top_k(case, historical_cases, k=2)
    scores = mcdm_expected_utility(case)

    if (
        float(case["completeness_score"]) < completeness_threshold
        or float(case["confidence_score"]) < confidence_threshold
        or has_input_contradiction(case)
    ):
        return {
            "case_id": case["case_id"],
            "prometheus_role": "controle",
            "decision": "revue_humaine",
            "rationale": (
                "Escalade humaine : completude, confiance bayesienne ou coherence "
                "des donnees d'entree insuffisante."
            ),
            "top_similar_cases": top_cases,
            "mcdm_scores": scores,
        }

    best_decision = max(scores, key=lambda key: scores[key])
    role = DECISION_TO_ROLE[best_decision]
    return {
        "case_id": case["case_id"],
        "prometheus_role": role,
        "decision": best_decision,
        "rationale": (
            f"Decision {best_decision} retenue par utilite multicritere ({scores[best_decision]:.4f}) "
            f"et appuyee par le cas CBR {top_cases[0]['case_id']} (similarite {top_cases[0]['similarity']:.4f})."
        ),
        "top_similar_cases": top_cases,
        "mcdm_scores": scores,
    }


def compare_centralized_bn_vs_msbn(
    p_d: dict[str, float],
    p_c_given_d: dict[str, dict[str, float]],
) -> dict[str, Any]:
    """Verifie la decomposition sans perte : P(C) centralise vs SubBNs + separateur d."""
    states_d = tuple(p_d.keys())
    states_c = tuple(next(iter(p_c_given_d.values())).keys())

    t0 = time.perf_counter()
    joint = {(d, c): p_d[d] * p_c_given_d[d][c] for d in states_d for c in states_c}
    central_marginal = {
        c: sum(joint[(d, c)] for d in states_d)
        for c in states_c
    }
    central_ms = (time.perf_counter() - t0) * 1000.0

    t1 = time.perf_counter()
    separator_msg = dict(p_d)
    msbn_marginal = {
        c: sum(separator_msg[d] * p_c_given_d[d][c] for d in states_d)
        for c in states_c
    }
    msbn_ms = (time.perf_counter() - t1) * 1000.0

    max_diff = max(abs(central_marginal[c] - msbn_marginal[c]) for c in states_c)
    return {
        "central_marginal": {k: round(v, 8) for k, v in central_marginal.items()},
        "msbn_marginal": {k: round(v, 8) for k, v in msbn_marginal.items()},
        "max_marginal_diff": max_diff,
        "separator_messages_sent": len(separator_msg),
        "private_local_entries_kept": len(states_d) * len(states_c),
        "central_ms": round(central_ms, 5),
        "msbn_ms": round(msbn_ms, 5),
    }


if __name__ == "__main__":
    data_path = Path(__file__).resolve().parent.parent / "data" / "historical_cases.json"
    cases = load_historical_cases(data_path)
    sample = cases[3]
    result = route_return(sample, cases)
    print(json.dumps(result, indent=2, ensure_ascii=False))
