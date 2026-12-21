"""Check what the two language model controllers are told, without asking them."""
from pilot import coordinator
from pilot import single_model

seen = []
for module in (coordinator, single_model):
    module.ask = lambda instructions, situation, problem: (seen.append(situation), 0)

AGENT = {"temperature": 20, "reason": "x"}
PEOPLE = {"A": (20, "home now"), "B": (24, "home now")}


def told(remove=(), room_before=21.3, outdoors=(4, 5.6, 7.8)):
    seen.clear()
    coordinator.decide("Tuesday 08:00", 22.2, 22, AGENT, AGENT, AGENT, outdoors, remove, room_before)
    single_model.decide("Tuesday 08:00", 8, 22.2, 22, PEOPLE, [5] * 25, [0.2] * 25, outdoors, remove,
                        room_before)
    return list(seen)


LINE = "Last 4 hours: the setting was 22 C and the room went from 21.3 to 22.2 C\n"
assert all(LINE in text and "Room temperature now: 22.2 C\n" in text for text in told())
assert all("Last 4 hours: no record yet\n" in text for text in told(room_before=None))
assert all("22.2" not in text and "Last 4 hours" not in text for text in told(remove=["room_temperature"]))
assert all("from Tuesday 08:00 to Tuesday 12:00" in text for text in told())
OUT = "Outdoor temperature: 4.0 C 4 hours ago, 5.6 C now, 7.8 C forecast in 4 hours\n"
assert all(OUT in text for text in told()) and all(OUT in text for text in told(remove=["room_temperature"]))
assert all("Outdoor temperature: 5.6 C now, 7.8 C forecast" in text for text in told(outdoors=(None, 5.6, 7.8)))
for module in (coordinator, single_model):
    assert "{" not in module.INSTRUCTIONS and '"outdoor_temperature"' in module.INSTRUCTIONS

# "Fair" defined: exactly one sentence more, and the original instructions are the default.
plain, defined = (" ".join(text.split()) for text in (coordinator.INSTRUCTIONS, coordinator.FAIR_DEFINED))
SENTENCE = ("Fair means that whoever is further outside their comfortable range while at home "
            "should be as close to it as possible. ")
assert SENTENCE in defined and defined.replace(SENTENCE, "") == plain and "Fair means" not in plain
assert coordinator.decide("Tuesday 08:00", 22, 22, AGENT, AGENT, AGENT, (4, 5, 6))[0] == coordinator.INSTRUCTIONS
print("both controllers are told the right things")
