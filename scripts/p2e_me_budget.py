"""Reprice only the fitted E.1h and ME assemblies from the two published archives.

Invoke with KiCad 9 Python. The normal manufacturing page uses the saved
price lines and checks references against the ZIPs without requiring KiCad.
"""

import csv
import io
import json
from collections import defaultdict
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile

from current_manufacturing_budget import (
    QUANTITIES,
    ROOT,
    cents,
    estimate_assembly,
    line_price,
    price_records,
    read,
    usd,
)

DATA = ROOT / "docs/data"
OUTPUT = DATA / "p2e-me-budget.json"
SOURCES = {
    "E.1h": ("a3-ntc-push-pull/A3-NTC-RAMP-R4-P2E.zip", "P2E-", "pcbway-card-eight", 300),
    "B1.14-ME": ("b1-cem-release-timer/B1.14-ME.zip", "", "jlc-bench", 133),
}
DK = "https://www.digikey.com/en/products/detail/"
TI = DK + "texas-instruments/"
ADI = DK + "analog-devices-inc/"
# Saved public USD schedule excerpts. Stock and delivery are not guaranteed.
TIERS = {
    "GRM1555C1H822GE01D": ([[1, 0.12], [10, 0.065], [50, 0.0446]], DK + "murata-electronics/GRM1555C1H822GE01D/16033819"),
    "MPZ1608Y600BTD25": ([[1, 0.1], [10, 0.068], [25, 0.0596], [50, 0.0534], [100, 0.0479]], DK + "tdk/MPZ1608Y600BTD25/5040325"),
    "MPZ1608S121ATDH5": ([[1, 0.1], [10, 0.067], [25, 0.058], [50, 0.052]], DK + "tdk/MPZ1608S121ATDH5/5040314"),
    "TLV4041R5DBVR": ([[1, 1.41], [10, 1.029]], TI + "TLV4041R5DBVR/13174019"),
    "TPS22997RYZR": ([[1, 0.87], [10, 0.62]], TI + "TPS22997RYZR/17748408"),
    "TPS3895ADRYR": (
        [[10, 0.888]],
        "https://www.mouser.com/en/ProductDetail/Texas-Instruments/TPS3895ADRYR?qs=m3hcUkkclSPvYyX4jp1yqA%3D%3D",
    ),
    "BAV70M,315": ([[1, 0.22], [10, 0.134]], DK + "nexperia-usa-inc/BAV70M-315/1966137"),
    "LTC6995IS6-2#TRMPBF": ([[1, 5.76], [10, 4.404]], ADI + "LTC6995IS6-2-TRMPBF/3913086"),
    "LTC6994IS6-1#TRMPBF": ([[1, 6.28], [10, 4.818]], ADI + "LTC6994IS6-1-TRMPBF/2399242"),
}
# Explicit estimating ranges, never substitute these parts in the BOM.
RANGES = {
    "SSM3K15ACT,L3F": (0.10, 0.55),
    "GRM0335C1E271GA01D": (0.05, 0.3),
    "GRM0335C1H221GA01D": (0.05, 0.3),
    "GRM033R61A104ME15D": (0.05, 0.25),
    "C0603C221J5GACTU": (0.05, 0.25),
    "ERA-3VRW1581V": (0.35, 1.25),
    "ERA-3VRW8201V": (0.35, 1.25),
    **{f"RT0603BRD07{k}L": (0.07, 0.25) for k in ("158K", "1M", "47K5", "523K")},
}


def design(board):
    name, prefix, _, qty = SOURCES[board]
    with ZipFile(ROOT / "review" / name) as z:

        def records(s):
            return list(
                csv.DictReader(io.StringIO(z.read("Assembly/" + prefix + s + ".csv").decode("utf-8-sig")))
            )

        bom = records("BOM")
        cpl = records("CPL")
        if prefix:
            assert json.loads(z.read("Checks/E1.json"))["layout_revision"] == board
        else:
            assert json.loads(z.read("Verification/B1.14-ME.json"))["revision"] == board
        refs = {r["Reference" if prefix else "References"]: r["MPN"] for r in bom}
        sides = {r["Ref"]: r["Side"] for r in cpl}
        assert refs.keys() == sides.keys() and len(refs) == len(cpl) == len(bom) == qty
        assert all(r["Qty"] == "1" and r["MPN"] and not r.get("DNP") for r in bom)
        (pcb,) = [k for k in z.namelist() if k.endswith(".kicad_pcb")]
        return refs, sides, z.read(pcb)


def assembly(board, refs, sides, raw):
    from calculate_assembly_cost import scan

    with TemporaryDirectory(dir=ROOT / "build") as d:
        p = Path(d) / "fitted.kicad_pcb"
        p.write_bytes(raw)
        g = scan(board, p)
    smt = {r["ref"] for r in g["smts"]}
    manual = {r["ref"] for r in g["through_hole"]}
    assert smt | manual == set(refs) and g["smd_sides"] == 2
    xray = set(g["leadless_refs_assumed"])
    if board == "E.1h":
        xray.update(["U1", "U45", "U46"])
    assert xray <= smt
    return dict(
        sides=2,
        smt_joints=g["smt_joints"],
        manual_joints=g["manual_joints"],
        xray_per_board=len(xray),
        xray_refs=sorted(xray),
        smt=len(smt),
        through_hole=sorted(manual),
        feeders=[len({refs[r] for r in smt}), len({(sides[r], refs[r]) for r in smt})],
    )


def catalog():
    offers, anchors = price_records(read("current-bom-price-observations.json"))
    ntc = json.loads((DATA / "a3-ntc-first-article-budget.json").read_bytes())
    b1 = json.loads((DATA / "b1-12v-monitor-budget.json").read_bytes())
    bench = read("b1-9-price-observations.json")
    for v in ntc["additional_price_observations"] + bench["offers"]:
        offers[v["mpn"]] = (
            v["tiers_usd"],
            v["source"],
            v["availability"],
            v.get("minimum", 1),
            v.get("multiple", 1),
        )
    for k, (t, s) in (b1["exact_part_price_sources"] | TIERS).items():
        offers[k] = (t, s, "catalog_snapshot", 1, 1)
    allowances = {
        k: (v["unit_usd_range"], v["source"])
        for v in ntc["additional_price_allowances"] + bench["allowances"]
        for k in v["mpns"]
    }
    for k, v in (b1["passive_unit_price_allowances_usd"] | RANGES).items():
        allowances[k] = (v, None)
    from p2e_s2 import EXPECTED

    info = json.loads((DATA / "p2e-resistor-sourcing.json").read_bytes())
    assert set(info["parts"]) == set(EXPECTED.values())
    for k, v in info["parts"].items():
        assert k in v["source"] and v["tiers_usd"][0][0] == 1
        assert v["stock_snapshot"] >= max(QUANTITIES) * list(EXPECTED.values()).count(k)
        offers[k] = (v["tiers_usd"], v["source"], "DigiKey_CT_" + v["reviewed"], 1, 1)
    return offers, anchors, allowances


def price(k, n, offers, anchors, allowances):
    if k in offers:
        tiers, source, status, minimum, multiple = offers[k]
        order, rate, total = line_price(tiers, n, minimum, multiple)
        basis = "mpn_snapshot"
        return dict(
            basis=basis,
            source=source,
            snapshot_note=status,
            units=order,
            unit=float(rate),
            usd=[float(total)] * 2,
        )
    if k in allowances:
        values, source = allowances[k]
        limits = [cents(usd(v) * n) for v in values]
    else:
        _, tiers, high, source = next(a for a in anchors if k.startswith(a[0]))
        limits = [line_price(tiers, n)[2], cents(usd(high) * n)]
    assert 0 < limits[0] <= limits[1], (k, n, limits)
    return dict(basis="estimate", source=source, units=n, usd=list(map(float, limits)))


def calculate():
    offers, anchors, allowances = catalog()
    fees = read("assembly-cost-model.json")["fee_assumptions"]
    quotes = read("quote-observations.json")["quotes"]
    out = dict(
        estimated_only=True,
        release=False,
        currency="USD",
        boards={},
        u1_tray_example=dict(
            quantity=90,
            usd=4067.91,
            source=DK + "lattice-semiconductor-corporation/LFE5UM-25F-8BG381C/5358097",
        ),
        fee_url="https://jlcpcb.com/help/article/pcb-assembly-price",
    )
    for board, (_, _, qid, _) in SOURCES.items():
        refs, sides, raw = design(board)
        cfg = assembly(board, refs, sides, raw)
        (base,) = [q for q in quotes if q["id"] == qid]
        groups = defaultdict(list)
        for ref, k in refs.items():
            groups[k].append(ref)
        lots = []
        for n in QUANTITIES:
            prices = {
                k: dict(
                    refs=sorted(v), needed=n * len(v), **price(k, n * len(v), offers, anchors, allowances)
                )
                for k, v in sorted(groups.items())
            }
            parts = [sum(usd(v["usd"][i]) for v in prices.values()) for i in (0, 1)]
            labor = [estimate_assembly(board, n, m, fees, cfg) for m in cfg["feeders"]]
            (old,) = [r for r in base["quantities"] if r["quantity"] == n]
            ship = sum(usd(r["usd"]) for r in old["shipments"])
            pcb = usd(old["pcbUsd"])
            subtotal = [pcb + ship + p + a for p, a in zip(parts, labor)]
            lot = dict(
                quantity=n,
                parts=list(map(float, parts)),
                assembly=list(map(float, labor)),
                pcb=float(pcb),
                freight=float(ship) if ship else None,
                subtotal=list(map(float, subtotal)),
                prices=prices,
            )
            if board == "E.1h":
                from p2e_s2 import EXPECTED

                assert all(refs[r] == m for r, m in EXPECTED.items())
                lot["resistors_usd"] = float(sum(usd(prices[k]["usd"][0]) for k in set(EXPECTED.values())))
                lot["tray_delta"] = float(
                    usd(out["u1_tray_example"]["usd"]) - usd(prices[refs["U1"]]["usd"][0])
                )
            lots.append(lot)
        out["boards"][board] = dict(
            fitted=len(refs),
            mpns=len(groups),
            assembly=cfg,
            lots=lots,
            quote_id=qid,
            pcb_date=base["observedDate"],
            pcb_vendor=base["vendor"],
        )
    return out


def summary():
    data = json.loads(OUTPUT.read_bytes())
    assert data["estimated_only"] and not data["release"] and data["boards"].keys() == SOURCES.keys()
    for board, record in data["boards"].items():
        refs, _, _ = design(board)
        assert [l["quantity"] for l in record["lots"]] == list(QUANTITIES)
        assert record["fitted"] == len(refs) and record["mpns"] == len(set(refs.values()))
        for lot in record["lots"]:
            lines = lot.pop("prices")
            assert {r: k for k, v in lines.items() for r in v["refs"]} == refs
            assert all(
                v["needed"] == lot["quantity"] * len(v["refs"]) <= v["units"] for v in lines.values()
            )
            assert sum(len(v["refs"]) for v in lines.values()) == len(refs)
            if board == "E.1h":
                from p2e_s2 import EXPECTED

                assert all(refs[r] == m for r, m in EXPECTED.items())
                assert all(
                    lines[k]["units"] == lines[k]["needed"]
                    and lines[k]["snapshot_note"].startswith("DigiKey_CT_")
                    for k in set(EXPECTED.values())
                )
                assert sum(usd(lines[k]["usd"][0]) for k in set(EXPECTED.values())) == usd(
                    lot["resistors_usd"]
                )
                assert usd(lot["tray_delta"]) == usd(data["u1_tray_example"]["usd"]) - usd(
                    lines[refs["U1"]]["usd"][0]
                )
            for i in (0, 1):
                assert sum(usd(v["usd"][i]) for v in lines.values()) == usd(lot["parts"][i])
                assert usd(lot["subtotal"][i]) == usd(lot["pcb"]) + usd(lot["freight"] or 0) + usd(
                    lot["parts"][i]
                ) + usd(lot["assembly"][i])
    return data["boards"]


def shopping(data):
    from p2e_s2 import EXPECTED

    src = json.loads((DATA / "p2e-resistor-sourcing.json").read_bytes())
    lots = data["boards"]["E.1h"]["lots"]
    with ZipFile(ROOT / "review" / SOURCES["E.1h"][0]) as z:
        bom = {
            r["Reference"]: r
            for r in csv.DictReader(io.StringIO(z.read("Assembly/P2E-BOM.csv").decode("utf-8-sig")))
        }
    sheet = io.StringIO()
    w = csv.writer(sheet, lineterminator="\n")
    w.writerow(
        [
            "E.1h S2 references",
            "Value",
            "MPN",
            "Package",
            "Vendor",
            "Pack",
            "MOQ",
            "Stock snapshot",
            "Review date",
            "Per board",
        ]
        + [f"{n} boards {s}" for n in QUANTITIES for s in ("qty", "USD/unit", "USD")]
        + ["URL"]
    )
    for mpn in sorted(set(EXPECTED.values())):
        q = src["parts"][mpn]
        lines = [lot["prices"][mpn] for lot in lots]
        refs = sorted(lines[0]["refs"], key=lambda r: int(r[1:]))
        assert {r for r, k in EXPECTED.items() if k == mpn} == set(refs)
        row = bom[refs[0]]
        w.writerow(
            [
                " ".join(refs),
                row["Value"],
                mpn,
                row["Footprint"].split("_")[-2],
                src["supplier"],
                src["pack"],
                src["minimum"],
                q["stock_snapshot"],
                q["reviewed"],
                len(refs),
            ]
            + [v for line in lines for v in (line["units"], line["unit"], f"{line['usd'][0]:.2f}")]
            + [q["source"]]
        )
    return sheet.getvalue().encode("utf-8-sig")


if __name__ == "__main__":
    OUTPUT.write_text(
        json.dumps(calculate(), indent=1, ensure_ascii=False) + "\n", encoding="utf8", newline="\n"
    )
    (ROOT / "docs/manufacturing/p2e-resistors.csv").write_bytes(shopping(json.loads(OUTPUT.read_bytes())))
    print(json.dumps(summary(), indent=1))
