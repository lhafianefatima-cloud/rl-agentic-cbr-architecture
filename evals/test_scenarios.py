from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))

from prototype_router import (  # noqa: E402
    compare_centralized_bn_vs_msbn,
    load_historical_cases,
    route_return,
)


def run_tests() -> None:
    cases = load_historical_cases(ROOT / "data" / "historical_cases.json")

    scenarios = [
        (
            "remise_en_stock_simple",
            {
                "case_id": "RET-9001",
                "product_category": "electronique_grand_public",
                "declared_condition": "neuf_ouvert",
                "defect_code": None,
                "diagnostic_completed": True,
                "completeness_score": 0.96,
                "estimated_residual_value_cad": 400.0,
                "estimated_repair_cost_cad": 0.0,
                "estimated_processing_days": 2,
                "environmental_recovery_score": 0.95,
                "warranty_active": True,
                "bayesian_state_probs": {
                    "reutilisable": 0.90,
                    "reparable": 0.07,
                    "recyclable": 0.03,
                    "a_eliminer": 0.0,
                },
                "confidence_score": 0.92,
            },
            "remise_en_stock",
        ),
        (
            "reparation_rentable",
            {
                "case_id": "RET-9002",
                "product_category": "outillage_electrique",
                "declared_condition": "defectueux",
                "defect_code": "BAT-02",
                "diagnostic_completed": True,
                "completeness_score": 0.92,
                "estimated_residual_value_cad": 280.0,
                "estimated_repair_cost_cad": 50.0,
                "estimated_processing_days": 5,
                "environmental_recovery_score": 0.87,
                "warranty_active": True,
                "bayesian_state_probs": {
                    "reutilisable": 0.04,
                    "reparable": 0.84,
                    "recyclable": 0.10,
                    "a_eliminer": 0.02,
                },
                "confidence_score": 0.88,
            },
            "reparation",
        ),
        (
            "recyclage_cout_trop_eleve",
            {
                "case_id": "RET-9003",
                "product_category": "petit_electromenager",
                "declared_condition": "endommage",
                "defect_code": "MOT-09",
                "diagnostic_completed": True,
                "completeness_score": 0.91,
                "estimated_residual_value_cad": 90.0,
                "estimated_repair_cost_cad": 135.0,
                "estimated_processing_days": 11,
                "environmental_recovery_score": 0.75,
                "warranty_active": False,
                "bayesian_state_probs": {
                    "reutilisable": 0.0,
                    "reparable": 0.15,
                    "recyclable": 0.77,
                    "a_eliminer": 0.08,
                },
                "confidence_score": 0.86,
            },
            "recyclage",
        ),
        (
            "elimination_securitaire",
            {
                "case_id": "RET-9004",
                "product_category": "petit_electromenager",
                "declared_condition": "endommage",
                "defect_code": "THM-15",
                "diagnostic_completed": True,
                "completeness_score": 0.90,
                "estimated_residual_value_cad": 20.0,
                "estimated_repair_cost_cad": 120.0,
                "estimated_processing_days": 9,
                "environmental_recovery_score": 0.15,
                "warranty_active": False,
                "bayesian_state_probs": {
                    "reutilisable": 0.0,
                    "reparable": 0.02,
                    "recyclable": 0.16,
                    "a_eliminer": 0.82,
                },
                "confidence_score": 0.87,
            },
            "elimination",
        ),
        (
            "escalade_donnees_incompletes",
            {
                "case_id": "RET-9005",
                "product_category": "electronique_grand_public",
                "declared_condition": "inconnu",
                "defect_code": None,
                "diagnostic_completed": False,
                "completeness_score": 0.45,
                "estimated_residual_value_cad": 320.0,
                "estimated_repair_cost_cad": 95.0,
                "estimated_processing_days": 6,
                "environmental_recovery_score": 0.60,
                "warranty_active": True,
                "bayesian_state_probs": {
                    "reutilisable": 0.25,
                    "reparable": 0.35,
                    "recyclable": 0.25,
                    "a_eliminer": 0.15,
                },
                "confidence_score": 0.48,
            },
            "revue_humaine",
        ),
        (
            "escalade_contradiction_entree",
            {
                "case_id": "RET-9006",
                "product_category": "equipement_reseau",
                "declared_condition": "bon_etat",
                "defect_code": "ALM-01",
                "diagnostic_completed": False,
                "completeness_score": 0.82,
                "estimated_residual_value_cad": 450.0,
                "estimated_repair_cost_cad": 110.0,
                "estimated_processing_days": 6,
                "environmental_recovery_score": 0.65,
                "warranty_active": True,
                "bayesian_state_probs": {
                    "reutilisable": 0.45,
                    "reparable": 0.40,
                    "recyclable": 0.10,
                    "a_eliminer": 0.05,
                },
                "confidence_score": 0.74,
            },
            "revue_humaine",
        ),
    ]

    for name, payload, expected in scenarios:
        out = route_return(payload, cases)
        assert out["decision"] == expected, (
            f"Scenario {name} echoue : attendu={expected}, obtenu={out['decision']}"
        )
        print(f"[OK] {name} -> {out['decision']} (role={out['prometheus_role']})")

    check = compare_centralized_bn_vs_msbn(
        p_d={"d1": 0.45, "d2": 0.35, "d3": 0.20},
        p_c_given_d={
            "d1": {"reutilisable": 0.70, "reparable": 0.20, "recyclable": 0.08, "a_eliminer": 0.02},
            "d2": {"reutilisable": 0.10, "reparable": 0.65, "recyclable": 0.20, "a_eliminer": 0.05},
            "d3": {"reutilisable": 0.02, "reparable": 0.13, "recyclable": 0.55, "a_eliminer": 0.30},
        },
    )
    assert check["max_marginal_diff"] < 1e-12, f"Ecart marginal trop eleve : {check}"
    print(f"[OK] Decomposition sans perte BN vs MSBN : ecart max = {check['max_marginal_diff']:.2e}")


if __name__ == "__main__":
    run_tests()
