"""Display role of a vehicle (console, batch disturbance targeting). Pure labelling, no decisions."""

ROLE = {"relay": "RLY", "sweep": "SCT", "confirm": "CNF", "return": "RTN", "hold": "RSV"}


def role_of(agent, veh) -> str:
    if veh.status != "ok":
        return "FAIL"
    st = agent.state
    if st in ("PAD_READY", "CHARGING"):
        return "PAD"
    if st in ("RETURNING", "HOLDING", "LANDING"):
        return "RTN"
    if st == "MULE":
        return "MUL"
    if st == "EXCURSION":                # B12 (07 D212): searching the area the line never reaches, on its own
        return "EXC"
    if st == "CONFIRM":
        return "CNF"
    if agent.task is None:
        return "IDL"
    return ROLE.get(agent.task.kind, "IDL")
