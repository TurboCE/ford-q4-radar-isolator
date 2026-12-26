"""Static design bounds and paired parking-log integration. All currents in mA."""

import argparse
import csv
from itertools import product
from math import isfinite
from pathlib import Path

from verify import BOARD, HARNESS, require, rows

VOLTAGES = (0, 9, 11.8, 12, 14.4, 16)


def design():
    parts = {row["Reference"]: row["Value"] for row in rows(BOARD / "BOM.csv")}
    for ref, value in {
        "R1": "3k3",
        "R2": "3k3",
        "R3": "47k",
        "R4": "10k",
        "R5": "10k",
        "U1": "VOMA618A-4X001T",
        "Q1": "BSS84AK",
        "D2": "BZT52-C12",
    }.items():
        require(parts[ref] == value, f"Recalculate design after {ref} change")
    branch = [r for r in rows(HARNESS / "BOM.csv") if r["Ref"] == "R6"]
    require(len(branch) == 1 and "820 ohm 5% 2W" in branch[0]["Specification"], "Check R6")

    # At 1 mA the LED forward drop is at most 1.4 V under the data sheet test conditions.
    series_max = 6600 * 1.01 + 820 * 1.05
    require(1.4 + 0.001 * series_max < 9, "Insufficient 1 mA headroom at 9 V")
    fault_current = 16 / (820 * 0.95)
    require(16 * fault_current < 2, "R6 rated power exceeded before thermal derating")
    print(f"R6 alone at 16 V: {1000 * fault_current:.3f} mA, {16 * fault_current:.3f} W")
    for radar in VOLTAGES:
        current = max(0, radar - 1.27) / 7420
        print(f"Radar {radar:4.1f} V: LED estimate {1000 * current:.3f} mA")
    # 12 V ideal gate clamp; 0.2 V saturated U1, 2k Box input, 10k R5.
    cases = 0
    for radar, vin, broken in product(VOLTAGES, VOLTAGES, (False, True)):
        led = 0 if broken else max(0, radar - 1.27) / 7420
        drive = max(0, vin - 0.2) if led else 0
        vsg = min(12, drive * 47 / 57)
        sink = (drive - vsg) / 10000
        ign = vin if vsg >= 5 else 0
        require(ign == (vin if radar and not broken else 0), "Unexpected ideal IGN")
        require(sink <= led * 1.6, "Nominal CTR model cannot supply gate current")
        require(ign / 2000 + ign / 10000 < 0.010, "IGN model exceeds 10 mA")
        cases += 1
    print(f"PASS {cases} ideal DC cases. No dynamic, leakage, temperature or device test.")


def integrate(path, max_gap):
    with path.open(encoding="utf-8-sig") as source:
        reader = csv.DictReader(source)
        previous_time = None
        previous_current = 0.0
        total = 0
        for line, row in enumerate(reader, 2):
            require(
                None not in row and all(row.get(k) for k in ("seconds", "mA")), f"{path}:{line} invalid"
            )
            elapsed, current = float(row["seconds"]), float(row["mA"])
            require(isfinite(elapsed) and isfinite(current) and current >= 0, f"{path}:{line} invalid")
            if previous_time is None:
                require(elapsed == 0, "Start at lock time t=0")
            else:
                dt = elapsed - previous_time
                require(0 < dt <= max_gap, f"{path}:{line} gap or unordered time")
                total += dt * (previous_current + current) / 2
            previous_time, previous_current = elapsed, current
        require(previous_time is not None and previous_time >= 86400, "At least 24 hours required")
    return previous_time, total / 3600000


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--logs", nargs=2, type=Path, metavar=("STOCK", "FITTED"))
    parser.add_argument("--max-gap", type=float, default=1.0, help="Maximum sample interval in seconds")
    parser.add_argument("--days", type=float)
    parser.add_argument("--usable-ah", type=float)
    args = parser.parse_args()
    if args.logs:
        for value in (args.days, args.usable_ah, args.max_gap):
            require(
                value is not None and isfinite(value) and value > 0,
                "Provide positive days, usable Ah and gap",
            )
        duration, base = integrate(args.logs[0], args.max_gap)
        elapsed, fitted = integrate(args.logs[1], args.max_gap)
        require(duration == elapsed, "Log durations must match")
        predicted = fitted * args.days * 86400 / duration
        print(f"Stock {base:.5f} Ah, fitted {fitted:.5f} Ah, delta {fitted - base:+.5f} Ah")
        print(
            f"Projected total {predicted:.5f} Ah; available margin {args.usable_ah - predicted:.5f} Ah"
        )
        require(predicted < args.usable_ah, "Insufficient estimated reserve")
        print("Estimate only. Check wakeups, sleep current and actual restart separately.")
    else:
        design()
