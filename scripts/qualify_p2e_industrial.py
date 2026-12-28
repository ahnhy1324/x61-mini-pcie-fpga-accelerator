"""Validate E.1 assembly variants including the startup capacitors. Keep a single set of source drawings and CAM."""

import io
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile

import pcbnew as pcb
from check_a3_fpga_balls import audit, check_ntc_cam
from package_a3_ntc_ramp import PCB, csv_text, dump, read_netlist, rows
from package_a3_reset import extended_drc
from stage_a3_ntc_c24 import check, generate

C = "LFE5UM-25F-8BG381C"
I = "LFE5UM-25F-8BG381I"
BASE = "Assembly/P2E-"
ALT = "Assembly/U1-8I/P2E-8I-"


def commands(data):
    # Ignore only KiCad generation dates. Keep apertures, X2 attributes, file function and every command.
    return [
        r
        for r in data.splitlines()
        if not r.startswith(
            (
                b"G04 Created by KiCad (PCBNEW ",
                b"%TF.CreationDate,",
                b"; #@! TF.CreationDate,",
                b"; DRILL file {KiCad ",
            )
        )
    ]


PAIR = {
    "R173": ("57.6k 0.1%", "RT0402BRD0757K6L", "2.87k 0.1%", "RT0402BRD072K87L"),
    "R174": ("10k 0.1%", "RT0402BRD0710KL", "499R 0.1%", "RT0402BRD07499RL"),
}


def exchange(raw, ref, entry):
    old, remove, new, fit = entry
    # Same values can exist elsewhere. Change fields on the selected reference only.
    start = ('(property "Reference" "' + ref + '"').encode()
    assert raw.count(start) == 1
    pre, fields = raw.split(start)
    marker = b'(property "Reference"'
    fields, token, rest = fields.partition(marker)
    val = ('(property "Value" "' + old + '"').encode()
    assert fields.count(val) == 1 and fields.count(remove.encode()) == 2
    fields = fields.replace(val, val.replace(old.encode(), new.encode())).replace(
        remove.encode(), fit.encode()
    )
    return pre + start + fields + token + rest


# Keep these changes isolated from the temperature, discharge and FPGA options.
TIMER = {
    "C144": ("100p C0G 1%", "GRM1555C1H101FA01D", "68p C0G 1%", "GRM1555C1H680FA01D"),
    "C147": ("1n 50V C0G 2%", "GRM1555C1H102GA01D", "910p 50V C0G 5%", "GRM1555C1H911JA01D"),
}
TIMER_LINKS = {"C144": ("3693919", "3694012"), "C147": ("4380474", "702508")}
TRIALS = {"rt68": ("C144",), "ct910": ("C147",), "rt68_ct910": ("C144", "C147")}


def populate(files, cli, *, early_trip=False, bleed_pair=False, timers=None):
    """Check one separate assembly at a time, without publishing duplicate hardware files."""
    if sum((early_trip, bleed_pair, timers is not None)) > 1 or (
        timers is not None and timers not in TRIALS
    ):
        raise ValueError("Choose one supported bench population")
    changes = (
        PAIR
        if bleed_pair
        else {"R173": ("57.6k 0.1%", "RT0402BRD0757K6L", "49.9k 0.1%", "RT0402BRD0749K9L")}
        if early_trip
        else {"U1": (C, C, I, I)}
    )
    if timers:
        changes = {ref: TIMER[ref] for ref in TRIALS[timers]}
    with TemporaryDirectory() as tmp:
        root = Path(tmp)
        for name, raw in files.items():
            if name.startswith("Hardware/Card/"):
                target = root / name
                target.parent.mkdir(parents=True, exist_ok=True)
                if timers:
                    if target.name in ("x61_accel.kicad_pcb", "power_sense_analog.kicad_sch"):
                        for ref, entry in changes.items():
                            raw = exchange(raw, ref, entry)
                            old_id, new_id = TIMER_LINKS[ref]
                            prefix = (entry[3] + "/").encode()
                            assert raw.count(prefix + old_id.encode()) == 1
                            raw = raw.replace(prefix + old_id.encode(), prefix + new_id.encode())
                elif bleed_pair and target.name in ("x61_accel.kicad_pcb", "thermal_window.kicad_sch"):
                    for ref, entry in changes.items():
                        raw = exchange(raw, ref, entry)
                    if target.suffix == ".kicad_sch":
                        note = b"Default R173: 59.8 C trip / 49.8 C restart (TH1)."
                        assert raw.count(note) == 1
                        raw = raw.replace(note, b"R173 + R174 trial. TH1 off 59.8 C / on 49.7 C.")
                elif not bleed_pair and target.suffix in (".kicad_pcb", ".kicad_sch", ".kicad_sym"):
                    old, remove, new, mpn = next(iter(changes.values()))
                    raw = raw.replace(remove.encode(), mpn.encode()).replace(old.encode(), new.encode())
                    if early_trip:
                        raw = raw.replace(
                            b"Default R173: 59.8 C trip / 49.8 C restart (TH1).",
                            b"R173 trial only. TH1 trip 56.1 C / restart 46.0 C.",
                        )
                target.write_bytes(raw)
        board = root / PCB
        src = board.parent
        check(board, cli)
        generate(board, cli)
        erc = json.loads((src / "erc.json").read_bytes())["sheets"]
        assert len(erc) == 18 and not any(row["violations"] for row in erc)
        for drc in [(src / "drc.json").read_bytes(), extended_drc(root, cli)]:
            assert not any(
                json.loads(drc)[k] for k in ("violations", "schematic_parity", "unconnected_items")
            )
        n, p = read_netlist(io.BytesIO(files["Checks/net.xml"]))
        nets, parts = read_netlist(src / "net.xml")
        assert nets == n and len(nets) == 438
        assert p["U1"] == (C, p["U1"][1], C)
        expected = dict(p)
        for ref, (old, remove, new, mpn) in changes.items():
            assert p[ref] == (old, p[ref][1], remove)
            expected[ref] = (new, p[ref][1], mpn)
        assert parts == expected
        b = pcb.LoadBoard(str(board))
        pos = {
            r["Ref"]: r for r in rows((src / "positions.csv").read_bytes()) if r["Ref"] not in ("J1", "J2")
        }
        basepos = rows(files[BASE + "CPL.csv"])
        bom = rows(files[BASE + "BOM.csv"])
        assert len(bom) == len(pos) == len(basepos) == 300
        assert {r["Reference"] for r in bom} == pos.keys() and not pos.keys() & {"R1", "R2"}
        assert [pos[r["Ref"]] for r in basepos] == [
            dict(r, Val=changes[r["Ref"]][2]) if r["Ref"] in changes else r for r in basepos
        ]
        for row in bom:
            ref = row["Reference"]
            part = b.FindFootprintByReference(ref)
            if ref in changes:
                old, remove, new, mpn = changes[ref]
                assert row["MPN"] == remove and row["Value"] == old
                row.update(Value=new, MPN=mpn)
            assert not part.IsDNP() and row["Qty"] == "1"
            assert (row["Value"], row["Footprint"], row["MPN"]) == parts[ref]
            assert row["MPN"] == part.GetFieldByName("MPN").GetText()
            assert row["Value"] == part.GetValue() == pos[ref]["Val"]
            assert row["Manufacturer"] == part.GetFieldByName("Manufacturer").GetText()
        balls = audit(
            board,
            src / "net.xml",
            [Path(f"build/a3-ntc-ball-audit/lattice-{x}.csv") for x in (50490, 50488, 52309)],
        )
        before = json.loads(files["Checks/U1.json"])
        assert (
            balls["part"] == parts["U1"][2]
            and json.loads(dump(balls["balls"])) == before["balls"]
            and balls["ball_count"] == 381
        )
        paths = sorted(k for k in files if k.startswith("CAM/") and k.endswith((".gbr", ".drl")))
        assert len(paths) == 17
        with ZipFile(root / "plots.zip", "w") as z:
            for path in paths:
                raw = (src / path).read_bytes()
                assert commands(raw) == commands(files[path]), path
                z.writestr(path, raw)
        with ZipFile(root / "plots.zip") as z:
            cams = check_ntc_cam(z, balls["balls"])
            assert cams == before["CAM"]
        if timers:
            items = []
            for ref, (_, remove, val, fit) in changes.items():
                part = b.FindFootprintByReference(ref)
                assert pos[ref]["Side"] == "bottom" and part.GetFieldByName("Datasheet").GetText().endswith(
                    fit + "/" + TIMER_LINKS[ref][1]
                )
                items.append(
                    dict(
                        Profile=timers,
                        Reference=ref,
                        Remove=remove,
                        Fit=fit,
                        Value=val,
                        Side="bottom",
                        PosX_mm=pos[ref]["PosX"],
                        PosY_mm=pos[ref]["PosY"],
                        Usage="Bench only. Start from the default BOM. Restore after trial.",
                    )
                )
            return dict(
                parts=items,
                identical_nets=len(nets),
                fitted=len(pos),
                balls=balls["ball_count"],
                same_artwork=paths,
                erc=0,
                drc=0,
                extended_drc=0,
                unconnected=0,
                parity=0,
            )
        if bleed_pair:
            from a3_ntc_thermal_model import analyze
            from check_a3_pcie_startup import NTC_ONLY_NETS

            for net, pins in NTC_ONLY_NETS.items():
                assert {f"{a}.{b}" for a, b in nets[net]} == set(pins.split())
            assert ("R173", "1") in nets["VIN_PROTECTED"] and ("R174", "2") in nets["GND"]
            assert {pos[ref]["Side"] for ref in changes} == {"bottom"}
            study = analyze(hot_divider_top_ohms=2870, hot_divider_bottom_ohms=499)
            t = study["temperatures"]
            assert 57.0 < t["hot_off"]["min_C"] < t["hot_off"]["max_C"] < 61.35
            assert 49.7 < t["hot_rearm"]["nominal_C"] < 49.75
            files["Checks/R173-R174.json"] = dump(
                dict(
                    artwork="E.1",
                    changed=changes,
                    fitted=len(pos),
                    identical_nets=len(nets),
                    same_artwork=paths,
                    erc=0,
                    drc=0,
                    extended_drc=0,
                    parity=0,
                    unconnected=0,
                    balls=balls["ball_count"],
                    flashes=cams,
                    release=False,
                    measured=False,
                    model=study,
                )
            )
            files["Rework/PAIR-ONLY.csv"] = csv_text(
                [
                    dict(
                        Reference=ref,
                        Remove=v[1],
                        Fit=v[3],
                        Value=v[2],
                        Side=pos[ref]["Side"],
                        PosX_mm=pos[ref]["PosX"],
                        PosY_mm=pos[ref]["PosY"],
                        Usage="Bench only. Replace and verify BOTH before power. Never mix with original R173 or R174.",
                    )
                    for ref, v in changes.items()
                ]
            )
            return
        refdes = next(iter(changes))
        if early_trip:
            from a3_ntc_thermal_model import analyze
            from check_a3_pcie_startup import NTC_ONLY_NETS

            for net, pins in NTC_ONLY_NETS.items():
                assert {r + "." + pin for r, pin in nets[net]} == set(pins.split())
            assert ("R173", "1") in nets["VIN_PROTECTED"]
            option = analyze(hot_divider_top_ohms=49900)
            limits = option["temperatures"]["hot_off"]
            assert 53.50 < limits["min_C"] < limits["max_C"] < 57.55
            (item,) = rows(files["Rework/R173-only.csv"])
            assert item["Reference"] == refdes and item["Remove"] == remove
            assert item["Side"] == pos[refdes]["Side"] == "bottom"
            assert all(float(item["Pos" + a + "_mm"]) == float(pos[refdes]["Pos" + a]) for a in "XY")
            files["Rework/R173-earlier.csv"] = csv_text([dict(item, Fit=mpn)])
            files["Checks/R173-49k9.json"] = dump(
                dict(
                    base=remove,
                    alternate=mpn,
                    changed=[refdes],
                    board="E.1",
                    installed=len(pos),
                    identical_nets=len(nets),
                    same_artwork=paths,
                    erc=0,
                    drc=0,
                    extended_drc=0,
                    parity=0,
                    unconnected=0,
                    hardware_tested=False,
                    release=False,
                    model=option,
                )
            )
            return
        files[ALT + "BOM.csv"] = csv_text(bom)
        files[ALT + "CPL.csv"] = csv_text([pos[r["Ref"]] for r in basepos])
        files["Checks/U1-8I.json"] = dump(
            dict(
                base=C,
                alternate=I,
                changed=["U1"],
                board="E.1",
                installed=len(pos),
                identical_nets=len(nets),
                balls=balls["ball_count"],
                same_artwork=paths,
                flashes=cams,
                erc=0,
                drc=0,
                extended_drc=0,
                parity=0,
                unconnected=0,
                hardware_tested=False,
                release=False,
            )
        )
