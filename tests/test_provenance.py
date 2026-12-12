"""Synthetic checks for the experimental Provenance-inspired methods."""

from datetime import datetime, timezone

import httpx
import numpy as np

from app import doppler, flicker, flights, gridrace


def test_doppler_recovers_a_synthetic_pass():
    t = np.arange(0, 30, 1 / 16000)
    f = doppler.straight_line_curve(t, 120, 80, 400, 15)
    x = 0.3 * np.sin(2 * np.pi * np.cumsum(f) / 16000) + 0.05 * np.random.default_rng(0).normal(size=len(t))
    r = doppler.fit(x.astype(np.float32))
    assert r["usable"] and abs(r["base_hz"] - 120) < 3 and abs(r["speed_ms"] - 80) < 8
    assert abs(r["closest_at"] - 15) < 1 and 250 < r["closest_m"] < 600


def test_doppler_abstains_on_noise():
    x = np.random.default_rng(1).normal(0, 0.1, 16000 * 12).astype(np.float32)
    assert not doppler.fit(x)["usable"]


def test_grid_race_picks_the_matching_grid():
    rng = np.random.default_rng(2)
    walk = lambda: 50 + np.cumsum(rng.normal(0, 0.002, 4 * 3600))  # noqa: E731
    gb, ce = walk(), walk()
    base = datetime(2026, 1, 1, tzinfo=timezone.utc)
    trace = np.convolve(ce, [0.07, 0.43, 0.43, 0.07], "same")[3800:4100] + rng.normal(0, 0.0002, 300)
    hum = {"usable": True, "trace": list(trace)}
    utc = datetime(2026, 1, 1, 1, 3, 20, tzinfo=timezone.utc)
    out = gridrace.race(hum, utc, 3600, {"GB": (base, gb), "Continental Europe": (base, ce)})
    assert out["best"] == "Continental Europe" and abs(out["grids"]["Continental Europe"]["offset"]) <= 2


def test_flicker_alias_rules_and_synthetic_track():
    assert flicker.alias(50, 25) == 0 and not flicker.track(np.zeros(1000), 25)["usable"]
    fps, mains = 30.0, 50.02
    t = np.arange(int(fps * 40)) / fps
    means = 120 + 2 * np.sin(2 * np.pi * 2 * mains * t)
    r = flicker.track(means, fps)
    assert r["usable"] and abs(np.median(r["trace"]) - mains) < 0.01


def test_flight_snapshot_rounds_location_and_parses():
    seen = {}

    def handler(request):
        seen["url"] = str(request.url)
        return httpx.Response(200, json={"now": 1.7e12, "ac": [{"hex": "abc", "flight": "TEST1  ", "lat": 51.5, "lon": -0.1, "dst": 2.1, "alt_baro": 3000}, {"hex": "nopos"}]})

    client = httpx.Client(transport=httpx.MockTransport(handler))
    snap = flights.snapshot(51.501234, -0.123456, 50, client=client)
    assert "/v2/point/51.5/-0.12/25" in seen["url"]
    assert snap["total"] == 1 and snap["aircraft"][0]["flight"] == "TEST1"
    assert flights.nearest([snap], snap["time"] + 10)["hex"] == "abc"
    assert flights.nearest([snap], snap["time"] + 100) is None


def test_snapshot_consent_and_no_query_string(monkeypatch):
    from fastapi.testclient import TestClient
    from app.main import app
    from app.places import CENTRES

    client = TestClient(app, base_url="http://localhost")
    path = "/flights/snapshot"
    assert client.post(path, json={}).status_code == 403
    assert client.get(path).status_code == 405
    monkeypatch.setattr(flights,"snapshot",lambda *args:{"total":0})
    params = dict(zip(("lat","lon"),CENTRES["London"]))
    assert client.post(path, json=params, headers={"x-consent":"adsb"}).json()=={"total":0}


def test_call_location_needs_more_than_geocoding():
    from app.scam import place_time
    result = place_time({"areas":[dict(area="London",ids=["P1-London","OSM"],basis=["mention"])]})
    assert result["status"]=="Not determined"
