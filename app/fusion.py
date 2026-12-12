"""Group compatible observations. A search seed is never evidence for itself."""

from datetime import timedelta
from .places import area, coords, distance, CENTRES
from .transport import (
    CREDIT,
    RAIL,
    MAP,
    STATIONS,
    config,
    lookup,
    match,
    geocode,
    names,
)


def fuse(data, claims, point, utc, online):
    areas, ev, log = data["areas"], data["evidence"], data["sources"]
    settings = config() if online else {}
    station, spoken = names(claims.where, data["transcript"])

    def candidate(name, location, key):
        target = next((a for a in areas if a["area"] == name), None)
        if target is None:
            target = dict(area=name, ids=[], basis=[])
            areas.append(target)
        if location:
            target["centre"] = [round(v, 1) for v in location]
        if key not in target["ids"]:
            target["ids"].append(key)

    def resolve():
        if not spoken:
            log[MAP] = "Skipped · no recognised public place, station or line in speech"
            return
        name, kind = spoken[0]
        hits = geocode(name, settings)
        log[MAP] = (
            f"Ran · {name}. First public name only. A mention cannot establish presence."
        )
        if not hits:
            log[MAP] = "No result · " + name
            return
        ev["OSM"] = (
            name
            + " in speech matches a mapped "
            + kind
            + " name. Could be a destination or playback."
        )
        if kind == "line" or len({area(p) for p in hits}) != 1:
            log[MAP] += " No single area inferred."
            return
        candidate(area(hits[0]), hits[0], "OSM")
        return hits[0]

    resolved = lookup(MAP, online, log, resolve)
    if not point and not claims.where:
        point = resolved
    if not point and not claims.where and areas:
        point = coords(areas[0]["area"])
    grid = data["grid"]
    if utc and grid.get("reliable"):
        utc += timedelta(seconds=grid["offset"])
        log["Movement time"] = (
            "Grid-aligned opening · " + utc.isoformat() + " · GB network only"
        )
    for provider, key in ((CREDIT, "AIR"), (RAIL, "RAIL")):
        note = lookup(
            provider,
            online,
            log,
            lambda: match(provider, data["events"], utc, point, station, settings, log),
        )
        if note:
            ev[key] = note
            if key == "AIR":
                candidate(area(point), point, key)
            else:
                place = next(
                    (name for name, code in STATIONS.items() if code == station), None
                )
                location = coords(place) if place else None
                candidate(
                    area(location) if location else "Station " + station, location, key
                )
    # Resolving a spoken place name on a map cannot corroborate presence.
    areas[:] = [
        a for a in areas
        if set(a["ids"]) & {"GPS","AIR","RAIL"} or "announcement" in a["basis"]
    ]
    for a in areas:
        centre = a.get("centre") or CENTRES.get(a["area"])
        if "GPS" in a["ids"]:
            centre = data["meta"]["gps"]
        if centre:
            a["centre"] = [round(v, 1) for v in centre]
        a["against"] = []
        a["limits"] = [
            "A named place can be discussed elsewhere. GPS tags can be edited."
        ]
        a["next"] = (
            "Collect a separate time-stamped landmark or a continuous station announcement."
        )
        if (
            claims.where
            and (alleged := coords(claims.where))
            and centre
            and distance(alleged, centre) > 40
        ):
            a["limits"].append(
                "Far from the entered location. Check travel or a different reference point."
            )
    for a in areas:
        for other in areas:
            if (
                a.get("centre")
                and other.get("centre")
                and distance(a["centre"], other["centre"]) > 40
            ):
                a["against"].extend(
                    k
                    for k in other["ids"]
                    if k == "GPS" or k.startswith("P") or k == "OSM"
                )

    # Count families only once. A geocoder is not independent of the speech it resolved.
    def weight(a):
        ids = set(a["ids"])
        return (
            5 * ("GPS" in ids)
            + 3 * ("announcement" in a["basis"])
            + int("mention" in a["basis"] or "OSM" in ids)
            + 2 * len(ids & {"AIR", "RAIL"})
            - int("GPS" in a["against"])
        )

    areas.sort(key=weight, reverse=True)
    data["anchors"] = CENTRES if areas else {}
    data["constraints"] = [
        log["Time reference"],
        grid["reason"],
        "Network timing cannot identify a town. A route, weather model or movement alone cannot locate a microphone.",
    ]
    if utc and "DATE" in ev:
        from datetime import datetime

        if (
            abs((datetime.fromisoformat(data["meta"]["created"]) - utc).total_seconds())
            > 120
        ):
            data["constraints"].append(
                "DATE differs from the reference by over two minutes. Check export time, clock and timezone."
            )
    for key in ("WX", "AIR", "RAIL", "OSM", "C2PA"):
        if key in ev:
            data["constraints"].append(key + " · " + ev[key])
