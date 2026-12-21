"""Is an answer complete and usable? Says nothing about whether it is true.

Each function returns what is wrong with the answer, or None if it is fine.
"""


def is_number(value):
    return isinstance(value, (int, float)) and not isinstance(value, bool)


def setting_problem(answer):
    if not isinstance(answer, dict):
        return "not a set of fields"
    if not is_number(answer.get("temperature")) or not 15 <= answer["temperature"] <= 25:
        return f"setting is {answer.get('temperature')!r}, not a number from 15 to 25"
    return None


def message_problem(answer):
    """For an agent that takes part in the discussion."""
    if not isinstance(answer, dict):
        return "not a set of fields"
    if not is_number(answer.get("could_accept")) or not 15 <= answer["could_accept"] <= 25:
        return f"could accept is {answer.get('could_accept')!r}, not a number from 15 to 25"
    if not isinstance(answer.get("message"), str) or not answer["message"].strip():
        return "no message"
    return None


def reply_problem(answer):
    """For an agent that accepts or objects to a suggestion."""
    if not isinstance(answer, dict) or not isinstance(answer.get("accept"), bool):
        return "does not accept or object"
    if not isinstance(answer.get("reason"), str) or not answer["reason"].strip():
        return "no reason"
    return None


def decision_problem(answer, reasons):
    """For the coordinator and the single model. `reasons` are the allowed ones."""
    problem = setting_problem(answer)
    if problem:
        return problem
    if not isinstance(answer.get("explanation"), str) or not answer["explanation"].strip():
        return "no explanation"
    facts = answer.get("facts")
    if not isinstance(facts, list) or not all(
            isinstance(f, dict) and isinstance(f.get("about"), str) and "value" in f for f in facts):
        return "facts are not a list of about and value"
    predictions = answer.get("predictions")
    if not isinstance(predictions, dict) or not all(
            is_number(predictions.get(k)) for k in ("in_1_hour", "in_4_hours")):
        return "a temperature prediction is missing"
    comfort = answer.get("comfort_in_4_hours")
    if not isinstance(comfort, dict) or not all(isinstance(comfort.get(n), bool) for n in "AB"):
        return "a comfort claim is missing"
    if "electricity_kwh" not in answer or not (
            answer["electricity_kwh"] is None or is_number(answer["electricity_kwh"])):
        return "the electricity claim is missing"
    if answer.get("main_reason") not in reasons:
        return f"unknown main reason {answer.get('main_reason')!r}"
    return None
