"""Apply the matched U5/U20 ECO to the C24 trial. Always begin with the archived RFQ."""

import argparse
import json
import re
from pathlib import Path
from uuid import NAMESPACE_URL, uuid5

import pcbnew as pcb
from check_a3_ntc_slot import extract
from check_a3_pcie_startup import FAST_CT_MPN, FAST_CT_REFS, FAST_CT_VALUE
from reinforce_a3_ntc_aux import MOVES, reinforce
from route_card_a3 import fill_zones_guarded, track_key
from stage_a3_ntc_c24 import check, generate, stage, trial_mesh, verify_cam
from stage_card_direct_monitor import draw, mm

BEAD = "MPZ1608S121ATDH5"


def trim_value(ref):
    return "348" if ref == "R180" else "332"


def trim_mpn(ref):
    return "RC0201FR-07" + trim_value(ref) + "KL"


ADDED = {"R180": "R12", "R181": "R107", "R182": "R113"}
UPDATED = {"R11", "R12", "R107", "R113", "C15", "FB1", "FB2", "C17", "C18", *FAST_CT_REFS}


def uid(k):
    return str(uuid5(NAMESPACE_URL, "x61/a3-ntc-aux/" + k))


def sheet(path, board, name, refs, extra=None):
    file = path.parent / (name + ".kicad_sch")
    src = file.read_text(encoding="utf8")
    find = board.FindFootprintByReference
    for ref in refs:
        part = find(ref)
        i = src.index(f'(property "Reference" "{ref}"')
        j = src.index("(instances (project", i)
        block = src[i:j]
        fields = {q.GetName(): q.GetText() for q in part.GetFields()}
        fields["Footprint"] = (
            str(part.GetFPID().GetLibNickname()) + ":" + str(part.GetFPID().GetLibItemName())
        )
        fields["HeightMax"] = fields["HeightMax_mm"]
        for k in ("Value", "Footprint", "Manufacturer", "Datasheet", "MPN", "HeightMax"):
            block, n = re.subn(
                r'(\(property "' + k + r'" )"[^"]*"', lambda m, val=fields[k]: m[1] + '"' + val + '"', block
            )
            if k == "HeightMax" and not n:
                block, n = re.subn(
                    r'(\(property "HeightMax_mm" )"[^"]*"',
                    lambda m, val=fields[k]: m[1] + '"' + val + '"',
                    block,
                )
            assert n == 1, (ref, k, n)
        src = src[:i] + block + src[j:]
    if extra:
        ref, x, y = extra
        other = find(ADDED[ref])
        path_parent = other.GetPath().AsString().rsplit("/", 1)[0]
        symbol = path.with_name("power.kicad_sch").read_text(encoding="utf8")
        i = symbol.index('(property "Reference" "R138"')
        symbol = symbol[
            symbol.rindex("(symbol (lib_id", 0, i) : symbol.index('(reference "R138") (unit 1)))))', i)
            + len('(reference "R138") (unit 1)))))')
        ]
        symbol = (
            symbol.replace("R138", ref)
            .replace("523k 1%", trim_value(ref) + "k 1%")
            .replace("RC0201FR-07523KL", trim_mpn(ref))
        )
        symbol = re.sub(r'\(path "[^"]+"', f'(path "{path_parent}"', symbol)
        symbol = re.sub(r'\(uuid "([^"]+)"', lambda m: '(uuid "' + uid(ref + m[1]) + '"', symbol)
        symbol = (
            symbol.replace("180.34 135.89", f"{x} {y}")
            .replace("184.15 134.62", f"{x + 3.81:g} {y - 1.27:g}")
            .replace("184.15 137.16", f"{x + 3.81:g} {y + 1.27:g}")
        )
        find(ref).SetPath(pcb.KIID_PATH(path_parent + "/" + re.search(r'\(uuid "([^"]+)"', symbol)[1]))

        def wire(a, b):
            return f'(wire (pts (xy {a}) (xy {b})) (stroke (width 0) (type default)) (uuid "{uid(ref + a + b)}"))'

        def joint(a):
            return f'(junction (at {a}) (diameter 0) (color 0 0 0 0) (uuid "{uid(ref + a)}"))'

        if ref == "R180":
            segment = "(xy 149.86 266.7) (xy 226.06 266.7)"
            assert src.count(segment) == 1
            src = src.replace(segment, "(xy 149.86 266.7) (xy 180.34 266.7)")
            symbol += (
                wire("180.34 248.92", "180.34 252.73")
                + joint("180.34 248.92")
                + wire("180.34 260.35", "180.34 266.7")
                + joint("180.34 266.7")
                + wire("180.34 266.7", "226.06 266.7")
            )
        else:
            old = f"{x - 30.48:g}"
            # Extend the existing return. Relocate its label beyond the new lower leg.
            a = f"{x - 25.4:g} 189.23"
            assert src.count(a) == 2, src.count(a)
            src = src.replace(a, f"{x} 189.23")
            symbol += (
                joint(f"{old} 171.45")
                + wire(f"{old} 171.45", f"{x} 171.45")
                + wire(f"{x} 171.45", f"{x} 176.53")
                + wire(f"{x} 184.15", f"{x} 189.23")
            )
        src = src[: src.rindex(")")] + "\n" + symbol + "\n)\n"
    src = src.replace("2.57449 V /", "2.55899 V /").replace("2.420 V UV", "2.412 V UV")
    # Keep the flags and PG pull-ups clear of the setpoint notes.
    src = src.replace("1.1361 V nominal / four precision core sense points", "1.12349 V nominal").replace(
        "1.854 V nominal / precision IO qualification", "1.854 V nominal"
    )
    src = src.replace("Rupper includes any series trim.", "Include series and parallel trims in both legs.")
    file.write_text(src, encoding="utf8", newline="\n")


def populate(b):
    find = b.FindFootprintByReference
    for ref in ["R11", "R12", "R107", "R113"]:
        p = find(ref)
        donor = find("R106")
        for field in ("Datasheet", "Manufacturer", "MPN", "HeightMax_mm"):
            p.GetFieldByName(field).SetText(donor.GetFieldByName(field).GetText())
        if ref == "R11":
            p.SetValue(donor.GetValue())
        elif ref == "R12":
            p.SetValue("3.09k 0.01% 2ppm")
            p.GetFieldByName("MPN").SetText("RNCF0402TKW3K09")
        else:
            p.SetValue("2k 0.01% 5ppm")
            p.GetFieldByName("MPN").SetText("RNCF0402TKY2K00")
    for ref in FAST_CT_REFS:
        p = find(ref)
        assert p.GetFieldByName("MPN").GetText() == "GRM0335C1H102JE01D"
        p.SetValue(FAST_CT_VALUE)
        p.GetFieldByName("MPN").SetText(FAST_CT_MPN)
        p.GetFieldByName("Datasheet").SetText(
            "https://www.digikey.com/en/products/detail/murata-electronics/GRM0335C1E331GA01D/7363116"
        )
    for ref in ("C17", "C18"):
        p = find(ref)
        p.SetValue("10u 10V X7R")
        for k, v in {
            "Manufacturer": "Murata",
            "MPN": "GRM188Z71A106KA73D",
            "HeightMax_mm": "1.0",
            "Datasheet": "https://search.murata.co.jp/Ceramy/image/img/A01X/G101/ENG/GRM188Z71A106KA73-01A.pdf",
        }.items():
            p.GetFieldByName(k).SetText(v)
    c = find("C15")
    c.SetValue("3.9n 50V C0G 2%")
    for field in ("Datasheet", "MPN"):
        f = c.GetFieldByName(field)
        f.SetText(f.GetText().replace("H332GE", "H392GE"))
    for ref, x, y in [("FB1", 101.75, 89.0875), ("FB2", 101.5, 92.3375)]:
        old = find(ref)
        p = find("FB3").Duplicate()
        p.SetReference(ref)
        p.SetPath(old.GetPath())
        p.SetOrientationDegrees(-90)
        p.SetPosition(mm((x, y)))
        p.SetValue(BEAD)
        p.GetFieldByName("MPN").SetText(BEAD)
        p.GetFieldByName("Datasheet").SetText(
            "https://product.tdk.com/en/search/emc/emc/beads/info?part_no=" + BEAD
        )
        for n in ("1", "2"):
            p.FindPadByNumber(n).SetNet(old.FindPadByNumber(n).GetNet())
        b.Delete(old)
        b.Add(p)
    for ref, donor, x, y, deg in [
        ("R180", "R139", 120.465, 80.1, 180),
        ("R181", "R138", 107.62, 101.4, -90),
        ("R182", "R139", 124.995, 102.87, -90),
    ]:
        p = find(donor).Duplicate()
        p.SetReference(ref)
        p.SetValue(trim_value(ref) + "k 1%")
        p.GetFieldByName("MPN").SetText(trim_mpn(ref))
        p.SetOrientationDegrees(deg)
        p.SetPosition(mm((x, y)))
        for n in ("1", "2"):
            p.FindPadByNumber(n).SetNet(find(ADDED[ref]).FindPadByNumber(n).GetNet())
        b.Add(p)


def edit(path):
    b = pcb.LoadBoard(str(path))
    populate(b)
    sheet(path, b, "power", ["R11", "R12", "C15", "C17", "C18"], ("R180", 180.34, 256.54))
    sheet(path, b, "filters", ["FB1", "FB2"])
    sheet(path, b, "power_sense_main", ["R107", "C140", "C143"], ("R181", 335.28, 180.34))
    sheet(path, b, "power_sense_analog", ["R113", "C146"], ("R182", 246.38, 180.34))
    for file in path.parent.glob("*.kicad_sch"):
        file.write_bytes(file.read_bytes().replace(b"NTC-C24-EVAL", b"NTC-AUX-EVAL"))
    F, B = pcb.F_Cu, pcb.B_Cu
    fb = "/power/FB_U5"
    raw = "RAW_2V5"
    keep = {}
    deleted = 0
    for t in list(b.GetTracks()):
        net = t.GetNetname()
        x, y = pcb.ToMM(t.GetStart())
        if t.Type() != pcb.PCB_VIA_T and (
            (net == raw and (t.GetLayer() == B or (x in (121.95, 121.98) and y > 83))) or net == fb
        ):
            b.Delete(t)
            deleted += 1
        else:
            keep[t.m_Uuid.AsString()] = track_key(t)
    assert deleted == 15, deleted
    draw(
        b,
        raw,
        B,
        0.5,
        (101.75, 88.3875),
        (101.0626, 89.0749),
        (100.8876, 89.0749),
        (100.8876, 91.0251),
        (101.5, 91.6375),
    )
    draw(b, raw, F, 0.15, (121.95, 83.53), (123.3, 83.53))
    draw(b, fb, F, 0.15, (120.785, 80.1), (121.685, 81.0), (122.625, 81.0), (122.85, 81.0))
    draw(b, fb, F, 0.15, (122.625, 81.0), (122.625, 82.57))
    draw(b, fb, F, 0.15, (121.95, 82.57), (122.625, 82.57), (123.3, 82.57))
    draw(b, "GND", F, 0.15, (120.145, 80.1), (120.145, 80.55), (120.54, 80.945), (120.54, 81.1))
    draw(b, "SENSE_AUX_2V5", B, 0.15, (106.65, 101.08), (107.62, 101.08))
    draw(b, "GND", B, 0.15, (106.65, 102.06), (107.28, 102.06), (107.62, 101.72))
    draw(b, "SENSE_SERDES_2V5", F, 0.15, (124.45, 102.005), (124.995, 102.55))
    draw(b, "GND", F, 0.15, (124.995, 103.224844), (124.335819, 103.884025))
    labels = [
        a
        for a in b.GetDrawings()
        if hasattr(a, "GetText")
        and a.GetText() in ("SRC", "VOK", "UB3", "SLT")
        and a.GetLayer() == pcb.F_SilkS
        and pcb.ToMM(a.GetPosition())[0] == 126.1
    ]
    assert len(labels) == 4
    for a in labels:
        a.SetPosition(mm((126.335, pcb.ToMM(a.GetPosition())[1])))
    b.GetTitleBlock().SetRevision("A3 NTC AUX evaluation")
    b.BuildConnectivity()
    fill_zones_guarded(b)
    tracks = {t.m_Uuid.AsString(): track_key(t) for t in b.GetTracks()}
    assert all(tracks[k] == v for k, v in keep.items())
    prior = path.parent.parent / "before" / path.name
    prior.parent.mkdir(exist_ok=True)
    pcb.SaveBoard(str(prior), b)
    reinforce(b)
    b.GetTitleBlock().SetRevision("A3 NTC AUX / 330 pF / via revision 2")
    b.BuildConnectivity()
    fill_zones_guarded(b)
    project = path.with_suffix(".kicad_pro")
    backup = project.read_bytes()
    try:
        pcb.SaveBoard(str(path), b)
    finally:
        project.write_bytes(backup)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("folder", type=Path)
    parser.add_argument("--cli", type=Path, default=Path("kicad-cli"))
    parser.add_argument("--only", choices=("eda", "cam", "mesh"))
    args = parser.parse_args()
    assert args.folder.resolve().is_relative_to(Path("build").resolve())
    target = args.folder / "x61_accel.kicad_pcb"
    if args.only in (None, "eda"):
        edit(stage(args.folder))
        check(target, args.cli)
    if args.only in (None, "cam"):
        generate(target, args.cli)
        verify_cam(target, UPDATED, ADDED, moves=MOVES)
    if args.only in (None, "mesh"):
        trial_mesh(target, [key + ".2" for key in ADDED])
        copper = extract(pcb.LoadBoard(str(target)), target)
        target.with_name("trial-input.json").write_text(
            json.dumps(copper, indent=1, allow_nan=False, default=float) + "\n", encoding="utf8", newline="\n"
        )
