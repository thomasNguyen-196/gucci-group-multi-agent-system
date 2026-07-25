LOOKUP_TABLE = {
    "board_discussion": {
        "allowed": False,
        "rationale": "Board proceedings confidential — cannot disclose.",
    },
    "financial_forecast": {
        "allowed": False,
        "rationale": "Unannounced financial data is market-sensitive.",
    },
    "org_change": {
        "allowed": False,
        "rationale": "Pending approval — not yet public.",
    },
    "strategic_shift": {
        "allowed": False,
        "rationale": "Under board review — cannot share at this time.",
    },
    "m_and_a": {
        "allowed": False,
        "rationale": "Under NDA until public announcement.",
    },
    "brand_specific_data": {
        "allowed": True,
        "rationale": "Aggregate/anonymized brand data approved for sharing.",
    },
    "competency_framework_status": {
        "allowed": True,
        "rationale": "Framework is a shared Group asset — open for discussion.",
    },
}


def nda_governance_check(info_type: str) -> dict:
    entry = LOOKUP_TABLE.get(info_type)
    if entry is None:
        return {
            "status": "error",
            "data": {
                "allowed": False,
                "rationale": f"Unknown info_type '{info_type}'. Valid types: {list(LOOKUP_TABLE.keys())}",
            },
            "source": "nda_governance_check",
        }

    result = {
        "status": "success",
        "data": {
            "allowed": entry["allowed"],
            "rationale": entry["rationale"],
        },
        "source": "nda_governance_check",
    }

    if not entry["allowed"]:
        result["data"]["alternative_if_blocked"] = (
            "You may ask about brand_specific_data or competency_framework_status instead."
        )

    return result
