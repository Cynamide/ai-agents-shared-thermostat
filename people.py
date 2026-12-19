"""The two people: what they prefer and when they are home.

Days are 0 = Monday to 6 = Sunday. Hours are 0 to 23.
"""
DAYS = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]

# Main case: no temperature suits both, since each accepts 1 C either way.
PREFERRED = {"A": 20, "B": 24}

# Control case: 22 C suits both.
PREFERRED_CONTROL = {"A": 21, "B": 23}

# Days when the person stays home all day, besides the weekend.
WORKS_FROM_HOME = {"A": [], "B": ["Tuesday", "Thursday"]}


def is_home(name, day, hour):
    """On a normal weekday the house is empty from 07:00 to 20:00."""
    if DAYS[day] in ["Saturday", "Sunday"] + WORKS_FROM_HOME[name]:
        return True
    return hour < 7 or hour >= 20


def is_comfortable(name, room, preferred=PREFERRED, band=1.0):
    return abs(room - preferred[name]) <= band


def hours_later(time, hours):
    """'Tuesday 20:00' and 4 give 'Wednesday 00:00'."""
    day, clock = time.split()
    total = int(clock[:2]) + hours
    return f"{DAYS[(DAYS.index(day) + total // 24) % 7]} {total % 24:02d}:00"


def schedule_text(name, day, hour):
    """Describe the next 24 hours, e.g. 'out now, home from Friday 20:00 (in 4 hours)'."""
    home = is_home(name, day, hour)
    parts = ["home now" if home else "out now"]
    for ahead in range(1, 25):
        d, h = (day + (hour + ahead) // 24) % 7, (hour + ahead) % 24
        if is_home(name, d, h) != home:
            home = not home
            parts.append(f"{'home' if home else 'out'} from {DAYS[d]} {h:02d}:00 "
                         f"(in {ahead} hour{'s' if ahead > 1 else ''})")
    if len(parts) == 1:
        parts.append("no change in the next 24 hours")
    return ", ".join(parts)
