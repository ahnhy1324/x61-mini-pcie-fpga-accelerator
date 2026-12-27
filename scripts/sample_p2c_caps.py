"""Sample the manufacturer's combined C(T,DC,AC) curves. Refresh manually, never during CAD builds."""

import json
from pathlib import Path
from urllib.parse import urlencode
from urllib.request import Request, urlopen

from p2c_x6s import LARGE, ORIGINAL, SMALL

SIM = "https://ds.murata.com/simsurfing/mlcc.html"
CURVES = Path("docs/data/a3-p2c-x6s-curves.json")
TEMP = "c_temp_capacitance_capchange"


def read(mpn, kind, dc, ac):
    query = [
        {"partnumber": mpn[:-1], "chara_type": kind, "parameter": {"dc": str(v), "ac": str(a)}}
        for v in dc
        for a in ac
    ]
    params = urlencode(
        {
            "callback": "check",
            "ReqType": "Characteristics",
            "ReqChara": json.dumps(query, separators=(",", ":")),
            "CallBack": "check",
            "WorkInfo": "audit",
        }
    )
    req = Request(
        "https://ds.murata.com/simserve/characteristics?" + params,
        headers={"User-Agent": "Mozilla/5.0", "Referer": SIM},
    )
    with urlopen(req, timeout=30) as f:
        page = f.read().decode("utf8")
    result = json.loads(page[page.index("{") : page.rindex("}") + 1])["JsonCharaData"]
    for record in result:
        if record["partnumber"] != mpn[:-1] or record["chara_type"] != kind:
            raise ValueError(mpn)
        curve = record["charadata"][0]
        if curve["error"] or (curve["y_unit"], curve["y_subunit"]) != ("F", "u"):
            raise ValueError(curve["caption2"])
        yield curve


def collect():
    result = {
        "source": SIM,
        "temperature_request": TEMP,
        "scope": "Typical MLCC curves, not production limits. Ordering suffix D omitted in queries.",
        "parts": {},
    }
    for part, levels in ((SMALL, [0.01, 0.2]), (LARGE, [0.01, 0.1])):
        rows = []
        for c in read(part, TEMP, [1.89, 2.625], levels):
            if c["x_unit"] != "degC" or c["caption2"] != f"capacitance, DC{c['dc']}V, AC{c['ac']}Vrms":
                raise ValueError(c["caption2"])
            data = {float(t[0]): float(v[0]) for t, v, _ in c["data"]}
            if set(data) != {i / 2 for i in range(-110, 211)}:
                raise ValueError("Unexpected temperature grid")
            points = {-25, 0, 25, 55, 75, 85}
            for low in (-25, 0):
                points.add(min((t for t in data if low <= t <= 85), key=data.get))
            rows.append(
                {
                    "DC_V": float(c["dc"]),
                    "AC_Vrms": float(c["ac"]),
                    "C_uF": [[t, round(data[t], 8)] for t in sorted(points)],
                }
            )
        if {(x["DC_V"], x["AC_Vrms"]) for x in rows} != {(v, a) for v in (1.89, 2.625) for a in levels}:
            raise ValueError(part)
        result["parts"][part] = rows
    kind = "c_acvoltage_capacitance"
    (ac,) = read(ORIGINAL, kind, [0], [1])
    if ac["caption2"] != "capacitance, DC0V, 25.0degC" or ac["x_unit"] != "Vrms":
        raise ValueError(ac["caption2"])
    pts = {float(x[0]): float(c[0]) for x, c in ac["data"]}
    result["control"] = {
        "part": ORIGINAL,
        "type": kind,
        "DC_V": 0,
        "degC": 25,
        "Vrms_uF": [[a, round(pts[a], 8)] for a in (0.01, 1)],
    }
    return result


if __name__ == "__main__":
    CURVES.write_text(json.dumps(collect(), indent=2) + "\n", encoding="utf8", newline="\n")
