"""R4.10 LFE5UM-25 bit counts and Master SPI timing. No FPGA toolchain or image required."""

from math import ceil

# FPGA-TN-02039-2.6, Tables B.1/B.2 and B.4. Unencrypted, per-frame CRC + one dummy byte.
FRAMES = 7562
DATA_BYTES = 592 // 8
FRAME_OVERHEAD = 2 + 1
# Each separately initialized block has its own address, write instruction, data and CRC.
EBR_BYTES = 8 + 4 + (1024 * 18 // 8) + 2
BLOCKS = 56
EMPTY_BYTES = FRAMES * (DATA_BYTES + FRAME_OVERHEAD)
FULL_BYTES = EMPTY_BYTES + BLOCKS * EBR_BYTES
MEGABITS = [n * 8 / 1e6 for n in (EMPTY_BYTES, FULL_BYTES)]
# Table B.1 pads each 592-bit frame to 640 bits before compression. The
# Project Trellis prefix code needs at least one bit per padded input byte.
PADDED_BYTES = ceil(DATA_BYTES / 8) * 8
MIN_COMPRESSED = FRAMES * (ceil(PADDED_BYTES / 8) + FRAME_OVERHEAD)
RATES = (2.4, 4.8, 9.7, 19.4, 38.8, 62)
SLOW_CYCLES = 192  # planning assumption, includes initial command traffic
START_MS = 0.005 + SLOW_CYCLES / (2.4 * 0.8 * 1000)
RESERVE_MS = (
    1.0  # illustrative engineering reserve, replace with actual gaps and wake-up
)
SCOPE = (
    "Uncompressed frame and EBR subtotals only, 0 or 56 separate EBR writes. "
    "Excludes file header, other control words and wake-up. Not a maximum image size."
)


def envelope(budget, precharge, trial, four=None):
    base = next(t for t in precharge["trials"] if t["selected"])
    tp1 = {
        "default": base["program_ms"],
        "100p_8n2": trial["timing"]["rows"][-1]["TP1_ms"],
    }
    rows = []
    if four:
        for key in ("four", "four_late"):
            tp1[key] = four["timing"]["cases"][key]["TP1_ms"]
    for fit, program in tp1.items():
        for mhz in RATES:
            fast = mhz * 1.2
            clocks_ms = mhz * 0.8 * 1000
            setup = 400 / fast - 6 - 5 - budget["board_ns"]
            fixed = program + 33 + START_MS + RESERVE_MS
            for ms in (100, budget["aligned_min_ms"]):
                # Count only complete quad bytes strictly before deadline.
                limit = max(0, ceil((ms - fixed) * clocks_ms / 2) - 1)
                assert (
                    fixed + limit * 2 / clocks_ms
                    < ms
                    <= fixed + (limit + 1) * 2 / clocks_ms
                )
                rows.append(
                    {
                        "fit": fit,
                        "MHz": mhz,
                        "deadline_ms": ms,
                        "fixed_ms": fixed,
                        "max_quad_bytes": limit,
                        "read40_ns": setup,
                        "example_160KiB_ms": fixed + 160 * 1024 * 2 / clocks_ms,
                        "max_distinct_ebr_optimistic": min(
                            BLOCKS, (limit - MIN_COMPRESSED) // EBR_BYTES
                        )
                        if limit >= MIN_COMPRESSED
                        else None,
                    }
                )
    return {
        "scope": SCOPE,
        "frames": FRAMES,
        "frame_data_bytes": DATA_BYTES,
        "frame_overhead_bytes": FRAME_OVERHEAD,
        "ebr_bytes": EBR_BYTES,
        "blocks": BLOCKS,
        "compressed_floor": MIN_COMPRESSED,
        "frame_subtotal_bytes": EMPTY_BYTES,
        "with_56_ebr_bytes": FULL_BYTES,
        "slow_cycles": SLOW_CYCLES,
        "initial_ms": START_MS,
        "reserve_ms": RESERVE_MS,
        "tp1_ms": tp1,
        "rows": rows,
    }


def bench_reset(card_xml, bench_xml, timing, budget):
    """Verify both sides of JM1 and screen the three B1.12 Mini reset inputs."""
    import xml.etree.ElementTree as ET

    def nodes(xml, expected):
        groups = {}
        for net in ET.fromstring(xml).findall("./nets/net"):
            name = net.attrib["name"].split("/")[-1]
            if name not in expected:
                continue
            pins = sorted(
                n.attrib["ref"] + "." + n.attrib["pin"] for n in net.findall("node")
            )
            if sorted(expected[name].split()) != pins or name in groups:
                raise ValueError("Unexpected reset or clock request path at " + name)
            groups[name] = pins
        if groups.keys() != expected.keys():
            raise ValueError("Incomplete clock request and reset connections")
        return groups

    bench = nodes(
        bench_xml,
        {
            "M_RAILS_OK": "U6.5 R27.2 U23.1",
            "M_RESET_READY": "R72.1 U23.6 U3.3",
            "M_PI_PERST_N": "JH1.16 R18.1 U3.1",
            "M_PWR_EN": "JH1.13 R1.1 TP1.1 U3.6",
            "M_PERST_N": "JM1.22 R19.1 TP2.1 U3.4",
            "M_CLKREQ_N": "JH1.15 JM1.7",
        },
    )
    card = nodes(
        card_xml,
        {
            "PERST_N": "J1.22 R5.1 U7.2",
            "PERST_1V8_N": "R4.2 U1.R1 U7.4",
            "CLKREQ_N": "J1.7 Q1.3",
        },
    )
    for net, pin in (("SLOT_3V3", "1"), ("GND", "2")):
        if ET.fromstring(card_xml).find(f"./nets/net[@name='{net}']/node[@ref='Q1'][@pin='{pin}']") is None:
            raise ValueError("Incorrect Q1 connection at " + net)
    if not timing["invalid_if_IN_high_at_end_of_startup"]:
        raise ValueError("U23 output must start low for this timing model")
    samples = []
    config = next(
        r
        for r in budget["rows"]
        if r["fit"] == "default" and r["MHz"] == 19.4 and r["deadline_ms"] == 100
    )
    finish = config["fixed_ms"] + 2 * FULL_BYTES / (19.4 * 800)
    for ramp, row in timing["from_3p003V_by_ramp_mV_per_ms"].items():
        early, late = row["ready_ms"]
        for delay in (100, 150, 200):
            # Pi timer starts at the assumed R28 reference. PWR_EN already high.
            first, last = max(delay, early), max(delay, late)
            samples.append(
                {
                    "ramp": ramp,
                    "host_ms": delay,
                    "ready_ms": [early, late],
                    "release_ms": [first, last],
                    "transfer_margin_ms": first - finish,
                    "link_window_left_ms": delay + 200 - last - 20,
                }
            )
    return {
        "bench": bench,
        "card": card,
        "default_19p4_ms": finish,
        "rows": samples,
        "scope": "Linux Pi 5 reset delay begins at R28.1 crossing 3.003 V. PWR_EN high. "
        "U23 armed with IN low. Excludes gate and buffer delay. Link screen assumes 20 ms after release. "
        "No X61, firmware enumeration, reference clock stability or cold-start guarantee.",
    }
