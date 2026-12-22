GREEN_TIME = {"LOW": 15, "MEDIUM": 25, "HIGH": 40}
YELLOW_TIME = 3
DIRECTIONS = ["NORTH", "SOUTH", "EAST", "WEST"]

def new_state():
    return {"running": False, "queue": [], "active": None, "phase": "RED", "left": 0.0, "last": 0.0}

def next_direction(s, counts, levels):
    if not s["queue"]:  # new round: busiest first, everyone gets one turn
        s["queue"] = sorted(DIRECTIONS, key=lambda d: -counts[d])
    s["active"] = s["queue"].pop(0)
    s["phase"], s["left"] = "GREEN", GREEN_TIME[levels[s["active"]]]

def tick(s, now, counts, levels):
    if not s["running"]:
        return s
    s["left"] -= now - s["last"]
    s["last"] = now
    if s["active"] is None:
        next_direction(s, counts, levels)
    elif s["left"] <= 0:
        if s["phase"] == "GREEN":
            s["phase"], s["left"] = "YELLOW", YELLOW_TIME
        else:
            next_direction(s, counts, levels)
    return s
