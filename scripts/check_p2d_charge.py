"""P2D D.2 and B1.14-M. Rebuild the charge budget and locate pads in the released plots."""

import io
import json
import math
import subprocess
from pathlib import Path
from zipfile import ZipFile

import numpy as np
from b1_14_artwork import FPGA, Flash, Point, art, exposed, shape, union_all
from build_b1_14 import DEST as BENCH
from build_b1_14_monitor import DEST as MONITOR
from check_a3_ntc_aux_trim import DIV, LOADS
from check_a3_ntc_cam_connectivity import drill_data
from check_a3_ntc_slot import (
    AUXILIARY,
    DIVIDER,
    FINGERS,
    LED,
    MESHES,
    MUX_IQ,
    OVERHEAD,
    VIN,
    network,
)
from check_a3_reset_startup import NETS, read_netlist, require_pins, schedule
from measure_p2d_charge import GROUP, MAX_V, REFERENCE_MA, RISE, header, instrument

BASE = "Checks/Charge/"
DOC = Path("docs/manufacturing/a3-p2d-charge.md")
DATA = Path("docs/data/a3-p2d-charge.json")
PICTURE = Path("review/a3-ntc-push-pull/A3-P2D-charge.svg")
GUIDED = ("TP11", "TP7", "TP8", "TP9", "TP10", "TP35", "TP36", "TP37")


def dump(data):
    return (json.dumps(data, ensure_ascii=False, indent=2, allow_nan=False) + "\n").encode()


def wiring(files):
    class Plots:
        def read(self, path):
            return files[path]

    z = Plots()
    nets, parts = read_netlist(io.BytesIO(files["Checks/net.xml"]))
    for k, pins in NETS.items():
        require_pins(nets, k, pins)
    checks = {
        "IO_OK": "U20.15 U22.2 R117.2 TP36.1",
        "CORE_EN": "U22.3 U22.4 U3.1 R120.1",
        "CORE_GROUP_OK": "TP37.1 U43.5 R118.2 U22.5",
        "AUX_EN": "U22.6 U22.9 U5.1 R121.1",
        "PG_AUX": "R14.2 U5.2 U47.3",
        "/filters/AUX_GATE": "U47.4 U46.10 TP39.1",
        "/filters/AUX_CT": "U46.9 C173.1 R184.1",
        "/filters/CT_AUX_PG": "U47.5 C172.1",
    }
    for k, pins in checks.items():
        require_pins(nets, k, pins, exact=True)
    assert parts["U22"][2] == "SN74HCS08PWR" and parts["R118"][0].startswith("100k ")
    require_pins(nets, "GND", "U43.3 TP11.1")
    assert json.loads(files["Checks/CAM.json"])["artwork"] == "D.2"
    with ZipFile(MONITOR) as m:
        bn, bp = read_netlist(io.BytesIO(m.read("Verification/net.xml")))
        assert bp["R7"][2] == "WSLP1206R0100FEA"
        require_pins(bn, "M_3V3", "R7.2 TP9.1")
        assert {("JP1", "2"), ("R7", "1"), ("TP8", "1")} in bn.values()

        def npth(plots, stem):
            return sorted(
                (round(h.centroid.x, 4), round(-h.centroid.y, 4), round(h.bounds[2] - h.bounds[0], 4))
                for h, plated in drill_data(plots, stem)
                if not plated
            )

        holes = npth(z, FPGA)
        assert holes == [(102.9, 72.9, 2.6), (127.1, 72.9, 2.6)]
        support = npth(m, "pcie_interface_bench")
        assert all((round(x - 33, 4), round(y + 11.05, 4), 2.7) in support for x, y, _ in holes)
        rig = exposed(m, False)[0]
        rig = {k: v for k, v in rig.items() if k in ("TP8.1", "TP9.1")}
    front, solids = exposed(z, True)
    pads = {o.attrs[".P"][:2]: o for o in art(z, "F_Cu", FPGA) if isinstance(o, Flash) and ".P" in o.attrs}
    mask = union_all([shape(o) for o in art(z, "F_Mask", FPGA)])
    card = {}
    for ref in (*GUIDED, "TP39", "C18", "R14"):
        k = "2" if ref == "R14" else "1"
        o = pads[ref, k]
        net = o.attrs[".N"][0]
        assert (ref, k) in nets[net]
        x, y = front.get(ref + "." + k, {}).get("xy_mm", [o.x, -o.y])
        if ref == "C18":
            assert x == 126.16 and y == 82.64
        q = Point(x, -y)
        copper = shape(o).intersection(mask)
        assert copper.contains(q)
        radius = min(q.distance(copper.boundary), *(q.distance(g) for g in solids.values()))
        assert radius >= (0.499 if ref in GUIDED else 0.09)
        card[ref] = dict(pin=k, net=net, xy_mm=[x, y], radius_mm=round(radius, 4))
    assert [card[a]["net"] for a in ("TP9", "TP8", "C18", "TP10")] == [
        "IO_1V8",
        "CORE_1V1",
        "RAW_2V5",
        "RAMP_2V5",
    ]
    c18 = solids["C18"]
    nominal_end = c18.bounds[3]
    x, y = card["C18"]["xy_mm"]
    # 1.6 +/-0.2 mm body length on the pad axis, before part placement error or solder.
    assert abs(nominal_end + 82.9) < 0.001 and parts["C18"][2] == "GRM188Z71A106KA73D"
    card["C18"]["body_end_margin_max_length_mm"] = round(-y - nominal_end - 0.10, 4)
    card["C18"]["body_margin_50um_placement_mm"] = round(-y - nominal_end - 0.10 - 0.05, 4)
    assert card["C18"]["radius_mm"] == 0.115 and card["C18"]["body_margin_50um_placement_mm"] == 0.11
    return dict(card=card, rig=rig, verified=checks, card_NPTH_mm=holes)


def capacity(mesh, rig, area, *, gate=None, divider_W=0):
    """Fixed input current implies a fixed U2 output in network(). Bound every port drop
    by its worst transfer coefficient, allowing nonnegative splits across all modeled loads."""
    target = REFERENCE_MA / 1000
    state = network(mesh, rig, area, FINGERS, np.full(5, 0.075), True, gate=gate)[0]
    led, divider = (LED, DIVIDER) if gate is None else (gate.led + gate.selected_A, gate.divider)
    load = target - sum(rig["local_ports_A"]) - AUXILIARY - led - divider - MUX_IQ
    src = 3.361575

    def solve(port):
        v = np.zeros(7)
        lo, hi = 0.0, 2.0
        for _ in range(40):
            v[port] = (lo + hi) / 2
            q = state(v, src)
            if q["total_A"] > target:
                hi = v[port]
            else:
                lo = v[port]
        assert abs(q["total_A"] - target) < 1e-10
        return q["U2_OUT_V"]

    count = 5 if divider_W else 4
    ports = [solve(i) for i in range(count)]
    assert max(ports) - min(ports) < 1e-9
    z = np.asarray(mesh[str(area)][VIN]["transfer_mOhm"])[:count, :count] * 0.001
    volts = min(ports) - z.max(axis=1) * load
    spare = load - sum(OVERHEAD / 4 / volts[:4])
    if divider_W:
        spare -= divider_W / volts[4]
    return dict(
        input_A=target,
        converter_and_other_A=load,
        U2_out_V=min(ports),
        min_ports_V=volts.tolist(),
        buck_out_mW=700 * spare * min(volts[:3]),
    )


def electrical(files):
    x = json.loads(files["Assembly/X5R/Checks/results.json"])
    with ZipFile(BENCH) as z:
        pair = json.loads(z.read("Verification/B1.14.json"))
        assert pair["card_artwork"] == "D.2"
        power = pair["supply"]
    m = {str(a): capacity(power["charge_sensitivity"]["rails"], power["mesh"], a) for a in MESHES}
    limit = math.floor(min(q["buck_out_mW"] for q in m.values()))
    assert limit == 964
    # Unchanged 70% assumption. Charge terms are at regulator outputs, not at R7.
    aux = 0.00027
    base = (0.31 * 1.155 + 0.1 * 1.89) * 1000
    loads = [base, base + 2625 * aux, base + 2625 * (aux + sum(LOADS) + 2 * DIV)]
    therm = json.loads(files["Checks/thermal.json"])["57k6"]["model"]
    plan = schedule(x["monitor_V"], therm, x["PWM_V"], x["base_banks"], x["route_ns"])
    results = {}
    for name, which, key, guard in (
        ("X7R", "base_banks", "base", "base"),
        ("X5R", "banks", "trial", "same_charge_current"),
    ):
        bank = x[which]
        current = x["current"][key]
        caps = [bank[n]["uF"] for n in ("IO", "CORE", "U5", "U46")]
        assert caps == ([38.6, 182.4, 20, 20.6] if name == "X7R" else [45.3, 182.4, 32, 20.6])
        rows = results[name] = {}
        assert RISE[name]["TP9"] == math.ceil(960 * caps[0] * 1.89**2 / (limit - 189))
        for i, (group, (a, en, b)) in enumerate(GROUP.items()):
            va, vb = MAX_V[a], MAX_V[b]
            ca, cb = caps[i : i + 2]
            t = 0.6 / 0.95 if i != 2 else plan["U46_fast_ms"]
            rapid = 0.96 * cb * vb**2 / t
            budget = math.floor((limit - loads[i]) * 100) / 100
            if i == 2:
                assert budget / vb < 41.93
            assert RISE[name][b] == math.ceil(960 * cb * vb**2 / budget)
            tail = (budget - rapid) / va
            assert tail > 0
            code = ("IO+CORE", "CORE+U5", "U5+U46")[i]
            full = 0.96 * ca * va**2 / (0.6 / 0.95) + rapid + loads[i]
            assert full > limit and current["overlap_mA"][code] > 500
            rows[group] = dict(
                signals=[a, en, b],
                uF=[ca, cb],
                load_mW=loads[i],
                charge_mW=budget,
                next_fast_mW=rapid,
                previous_mA=tail,
                previous_V_ms=tail / (1.2 * ca),
                previous_50us_mV=50 * tail / (1.2 * ca),
                overlap_R7_mA=current["overlap_mA"][code],
                estimated_gap_us=x["timing"][guard]["guard_us"][
                    ("IO_to_CORE", "CORE_to_U5", "U5_to_U46")[i]
                ],
            )
    peak = x["current"]["base"]["stage_mA"]["U46"]
    return dict(
        mesh=m,
        rise_us=RISE,
        ceiling_mW=limit,
        profiles=results,
        nominal_peak_mA=peak,
        R7={
            k: dict(
                error_mohm=dr,
                differential_uV=err,
                indicated_case_mA=(10 * peak + err) / (10 - dr),
                worst_report_mA=((10 + dr) * peak + 2 * err) / (10 - dr),
                true_mA_for_comparison=instrument(10, dr, err / 1000),
            )
            for k, dr, err in (
                ("calibrated", 0.05, 20),
                ("one_percent_35K", 0.12625, 20),
                ("one_percent_35K_50uV", 0.12625, 50),
            )
        },
    )


def drawing(files, data):
    class Plots:
        def read(self, path):
            return files[path]

    z = Plots()
    d = data["pads"]["card"]
    outlines = art(z, "Edge_Cuts", FPGA)
    openings = [shape(o) for o in art(z, "F_Mask", FPGA)]
    solids = exposed(z, True)[1]
    # Draw actual DXF cuts with the same Gerber-origin transform as the exposed pads.
    dx = files[BASE + "P2D-locator.dxf"].decode().splitlines()
    paths = []
    for code, v in zip(dx[::2], dx[1::2], strict=True):
        if code == "0":
            paths.append({})
        if paths:
            paths[-1][code] = v
    ink = "#193550"
    gray = "#476279"
    teal = "#00857c"
    red = "#b44926"
    s = [
        '<svg xmlns="http://www.w3.org/2000/svg" width="1440" height="950" viewBox="0 0 1440 950" font-family="Malgun Gothic, Noto Sans KR, sans-serif"><rect width="1440" height="950" fill="#f4f7fa"/>'
    ]

    def label(x, y, msg, size=21, fill=ink, w=600):
        s.append(f'<text x="{x}" y="{y}" font-weight="{w}" font-size="{size}" fill="{fill}">{msg}</text>')

    def line(coords, color, width=2):
        s.append(f'<polyline points="{coords}" fill="none" stroke="{color}" stroke-width="{width}"/>')

    label(38, 50, "P2D   /   D.2        냉기동 측정 위치", 34)
    label(139, 90, "카드 상면    ·    위쪽 USB-C 분리", 19, gray)
    ox, oy, scale = 124, 110, 15
    s.append(f'<g transform="translate({ox - 100 * scale} {oy - 70 * scale}) scale({scale})">')
    s.append(
        '<path fill="#15394b" d="M100 70H110.325V75.72H119.675V70H130V117.75H127.85V120.95H111.9V117.7H110.4V120.95H102.15V117.75H100Z"/>'
    )
    for o in outlines:
        line(f"{o.x1},{-o.y1} {o.x2},{-o.y2}", "#51738d", 0.08)
    for g in openings:
        for p in getattr(g, "geoms", [g]):
            if not hasattr(p, "exterior"):
                continue
            coords = " ".join(f"{x:.3f},{-y:.3f}" for x, y in p.simplify(0.02).exterior.coords)
            s.append(f'<polygon fill="#baab80" points="{coords}"/>')
    for name, g in solids.items():
        a, b, c, q = g.bounds
        s.append(
            f'<rect x="{a}" y="{-q}" width="{c - a}" height="{q - b}" fill="#264858" stroke="#5a7586" stroke-width=".04"/>'
        )
    for obj in paths:
        if obj["0"] not in ["LINE", "ARC", "CIRCLE"]:
            continue
        x, y = float(obj["10"]), -float(obj["20"])
        if obj["0"] == "LINE":
            line(f"{x},{y} {obj['11']},{-float(obj['21'])}", "#7cf4db", 0.098)
        elif obj["0"] == "CIRCLE":
            s.append(
                f'<circle cx="{x}" cy="{y}" r="{obj["40"]}" fill="none" stroke="#7cf4db" stroke-width=".108"/>'
            )
        else:

            def point(k):
                a = math.radians(float(obj[k]))
                return f"{x + math.cos(a)},{y - math.sin(a)}"

            s.append(
                f'<path d="M{point("50")} A1 1 0 0 0 {point("51")}" stroke="#7cf4db" fill="none" stroke-width=".098"/>'
            )
    for name, p in d.items():
        x, y = p["xy_mm"]
        s.append(f'<circle cx="{x}" cy="{y}" r=".32" fill="#ffc96c"/>')
    s.append("</g>")
    for k, x, y in [
        ("TP11", 35, 365),
        ("TP7", 45, 558),
        ("TP8", 45, 590),
        ("TP9", 45, 622),
        ("TP10", 35, 655),
        ("TP35", 600, 684),
        ("TP36", 600, 716),
        ("TP37", 600, 749),
        ("TP39", 583, 338),
        ("R14", 583, 232),
        ("C18", 583, 279),
    ]:
        a, b = d[k]["xy_mm"]
        first = ox + (a - 100) * scale
        last = oy + (b - 70) * scale
        line(f"{first},{last} {x - 6 if x > 500 else x + 61},{y - 7}", "#d78838", 1.8)
        label(x, y, k + (".1" if k == "C18" else ".2" if k == "R14" else ""), 18, red, 700)
    label(285, 558, "U1 개방", 28, "#daf1fa")
    label(252, 588, "열시험 때 판 제거", 21, "#c0d6e5")
    label(128, 916, "민트색  가이드 외곽과 홀    /    아래쪽  JM1", 20, teal)
    label(720, 54, "지그   B1.14-M    /    Mini 단독", 28)
    label(720, 98, "CH1   차동 입력    + TP8 (111, 94)    − TP9 (116, 94)", 22, teal)
    label(720, 133, "지그 R7 양단 전용입니다. 카드의 같은 번호는 전원 레일입니다.", 19, gray)
    label(720, 195, "카드   P2D    /    TP11 기준", 28)
    for x, n in zip([720, 905, 1048, 1190, 1302], ["기동 구간", "CH2", "CH3", "CH4", "예산 mW"]):
        label(x, 237, n, 18, gray)
    for j, (k, row) in enumerate(data["profiles"]["X7R"].items()):
        y = 282 + j * 54
        line(f"720,{y - 30} 1400,{y - 30}", "#cddde5", 1)
        for x, n in zip(
            [720, 905, 1048, 1190, 1302],
            [["IO → CORE", "CORE → U5", "U5 → U46"][j], *row["signals"], f"{row['charge_mW']:.2f}"],
        ):
            label(x, y, n if n != "C18" else "C18.1", 22, teal if x == 1048 else ink)
    label(720, 437, "앞단과 뒷단의 충전 전력 합계    ·    50 µs 구간별 추정", 20, gray)
    label(720, 493, "U46이 빠르게 켜질 때 C18.1의 잔여 상승 한계", 24)
    for i, n in enumerate(("X7R", "X5R")):
        y = 545 + i * 50
        m = data["profiles"][n]["raw-ramp"]["previous_50us_mV"]
        label(720, y, n, 22)
        s.append(
            f'<rect x="802" y="{y - 21}" width="{16 * m}" height="23" rx="3" fill="{[teal, "#457bab"][i]}"/>'
        )
        label(815 + 16 * m, y, f"{m:.2f} mV / 50 µs", 20)
    label(720, 653, "상판 30 × 44.5 × 2 mm    ·    상면 이격 3 mm", 23)
    label(720, 692, "Ø1.2 통과홀 8개   /   Ø2.4 고정홀 2개   /   C18은 창 안쪽", 20, gray)
    label(720, 729, "위치는 상면 기준입니다. 양끝 홀의 중심을 현미경으로 맞춥니다.", 19, gray)
    label(720, 766, "접촉부가 작은 R14와 C18에는 가이드 홀을 사용하지 않습니다.", 19, gray)
    s.append('<rect x="704" y="805" width="706" height="110" fill="#fceadf" rx="9"/>')
    label(723, 848, "측정 오차 포함 500 mA 도달 시 중지", 26, red, 700)
    label(723, 886, "Pi FFC · USB-C · JP1.3 분리     /     실측 전     /     축척 도면 아님", 19, red)
    return ("".join(s) + "</svg>\n").encode()


def include(files, root, ocp):
    root = root / "charge"
    root.mkdir(exist_ok=True)
    pads = wiring(files)
    data = dict(
        artwork="D.2", fixture="B1.14-M", measured=False, release=False, pads=pads, **electrical(files)
    )
    (root / "charge.json").write_bytes(dump(data))
    (root / "Assembly").mkdir(exist_ok=True)
    (root / "Assembly/P2D.step").write_bytes(files["Assembly/P2D.step"])
    with ZipFile(MONITOR) as z:
        z.extract("Assembly/B1.14-M-assembly.step", root)
    subprocess.run([str(ocp), "scripts/p2d_locator.py", str(root)], check=True)
    data["locator"] = json.loads((root / "fit.json").read_bytes())
    for name in ("P2D-locator.step", "P2D-locator.dxf"):
        files[BASE + name] = (root / name).read_bytes()
    for g in GROUP:
        files[BASE + g + ".csv"] = (",".join(header(g)) + "\n").encode()
    files[BASE + "measure_p2d_charge.py"] = Path("scripts/measure_p2d_charge.py").read_bytes()
    files[BASE + "README.md"] = DOC.read_bytes()
    files[BASE + "charge.json"] = dump(data)
    files[BASE + "P2D-charge.svg"] = drawing(files, data)
    PICTURE.write_bytes(files[BASE + "P2D-charge.svg"])
    DATA.write_bytes(files[BASE + "charge.json"])
