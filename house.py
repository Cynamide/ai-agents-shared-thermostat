"""Talk to the simulated house (BOPTEST must be running on this computer)."""
import requests

URL = "http://127.0.0.1"
DAY = 24 * 3600
STEP_HOURS = 4
FLOOR_AREA = 192  # m2, BOPTEST reports energy per m2


def stop(house_id):
    requests.put(f"{URL}/stop/{house_id}", timeout=60)


class House:
    """Use as `with House(start_day) as house:` so it is always shut down.

    `opened` is told the id of every house, so that houses left running by a
    crash can be shut down later with `stop`.
    """
    opened = staticmethod(lambda house_id: None)

    def __init__(self, start_day, warmup_days=3):
        self.past = None  # what happened in the last step, fetched when needed
        self.id = self._call("POST", "/testcases/bestest_hydronic_heat_pump/select", raw=True)["testid"]
        self.opened(self.id)
        try:
            self.state = self._call("PUT", "/initialize", start_time=start_day * DAY,
                                    warmup_period=warmup_days * DAY)
            self._call("PUT", "/step", step=STEP_HOURS * 3600)
        except BaseException:
            self.__exit__()
            raise

    def __enter__(self):
        return self

    def __exit__(self, *_):
        stop(self.id)

    def _call(self, method, path, raw=False, **data):
        url = URL + path if raw else f"{URL}{path}/{self.id}"
        reply = requests.request(method, url, json=data or None, timeout=600)
        reply.raise_for_status()
        body = reply.json()
        return body if raw else body["payload"]

    @property
    def room(self):
        """Room temperature now, in C."""
        return self.state["reaTZon_y"] - 273.15

    def forecast(self, name, hours=24):
        """Hourly forecast values, starting now."""
        return self._call("PUT", "/forecast", point_names=[name],
                          horizon=hours * 3600, interval=3600)[name]

    def outdoor_forecast(self, hours=24):
        return [t - 273.15 for t in self.forecast("TDryBul", hours)]

    def energy_so_far(self):
        """Electricity used for heating since the start, in kWh."""
        return self._call("GET", "/kpi")["ener_tot"] * FLOOR_AREA

    def advance(self, setting):
        """Hold the thermostat at `setting` C for the next 4 hours.

        With None, the house follows its own built-in thermostat schedule.
        """
        if setting is None:
            self.state = self._call("POST", "/advance", oveTSet_activate=0)
        else:
            self.state = self._call("POST", "/advance", oveTSet_u=setting + 273.15,
                                    oveTSet_activate=1)

    def room_after(self, hours):
        """Room temperature this many hours into the last 4-hour step."""
        end = self.state["time"]
        if self.past is None or self.past[0] != end:
            self.past = end, self._call("PUT", "/results", point_names=["reaTZon_y"],
                                        start_time=end - STEP_HOURS * 3600, final_time=end)
        times, rooms = self.past[1]["time"], self.past[1]["reaTZon_y"]
        wanted = end - (STEP_HOURS - hours) * 3600
        nearest = min(range(len(times)), key=lambda i: abs(times[i] - wanted))
        return rooms[nearest] - 273.15
