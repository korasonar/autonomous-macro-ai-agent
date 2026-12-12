import re
from typing import Any


class GroundingAuditError(Exception):
    pass


ALLOWED_ROLES = {"RISK_ON", "RISK_OFF", "DEFENSIVE_NEUTRAL"}
ALLOWED_DCA = {"STANDARD_ALLOCATION", "STAGGERED_LIMIT"}


def extract_allowed_numbers(state: dict[str, Any]) -> set[str]:
    allowed: set[str] = set()

    def walk(obj: Any) -> None:
        if isinstance(obj, dict):
            for v in obj.values():
                walk(v)
        elif isinstance(obj, list):
            for item in obj:
                walk(item)
        elif isinstance(obj, (int, float)):
            allowed.add(str(float(obj)))
            allowed.add(str(int(obj)) if float(obj).is_integer() else f"{obj:.2f}")
            allowed.add(f"{obj:.4f}".rstrip("0").rstrip("."))

    walk(state)
    return allowed


def verify_briefing(briefing: dict[str, Any], state: dict[str, Any]) -> None:
    required_keys = {
        "risk_regime",
        "dca_execution_stance",
        "executive_thesis",
        "cited_signals",
    }
    if not required_keys.issubset(set(briefing.keys())):
        raise GroundingAuditError(f"Missing required keys: {required_keys - set(briefing.keys())}")

    if briefing["risk_regime"] not in ALLOWED_ROLES:
        raise GroundingAuditError(f"Invalid risk_regime: {briefing['risk_regime']}")

    if briefing["dca_execution_stance"] not in ALLOWED_DCA:
        raise GroundingAuditError(f"Invalid dca_execution_stance: {briefing['dca_execution_stance']}")

    if not isinstance(briefing["cited_signals"], list) or len(briefing["cited_signals"]) < 2:
        raise GroundingAuditError("Briefing must include at least 2 cited_signals.")

    allowed_nums = extract_allowed_numbers(state)
    combined_text = briefing["executive_thesis"] + " " + " ".join(str(s) for s in briefing["cited_signals"])
    emitted_numbers = re.findall(r"\b\d+(?:\.\d+)?\b", combined_text)

    for num in emitted_numbers:
        normalized = str(float(num))
        if num not in allowed_nums and normalized not in allowed_nums:
            raise GroundingAuditError(f"Ungrounded numeric value detected in briefing: {num}")