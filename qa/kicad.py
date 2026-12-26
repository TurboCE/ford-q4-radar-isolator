"""Run KiCad 10 sign-off checks without overwriting the saved baseline."""

import argparse
import hashlib
import shutil
import subprocess
import tempfile
import xml.etree.ElementTree as ET
from pathlib import Path

from verify import BOARD, expected_pins, rows


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--save-reports", action="store_true", help="Save passing reports under qa/B2H")
    args_cli = parser.parse_args()
    version = subprocess.check_output(["kicad-cli", "version"], text=True).strip()
    if not version.startswith("10."):
        raise RuntimeError(f"Expected KiCad 10, found {version}")
    with tempfile.TemporaryDirectory() as directory:
        report = Path(directory)
        for args in [
            [
                "pcb",
                "export",
                "pos",
                "--smd-only",
                "--format",
                "csv",
                "--units",
                "mm",
                "Q4B.kicad_pcb",
                "-o",
                report / "positions.csv",
            ],
            [
                "sch",
                "erc",
                "--severity-all",
                "--exit-code-violations",
                "Q4B.kicad_sch",
                "-o",
                report / "erc.txt",
            ],
            [
                "pcb",
                "drc",
                "--schematic-parity",
                "--severity-all",
                "--all-track-errors",
                "--exit-code-violations",
                "Q4B.kicad_pcb",
                "-o",
                report / "drc.txt",
            ],
            [
                "sch",
                "export",
                "netlist",
                "--format",
                "kicadxml",
                "Q4B.kicad_sch",
                "-o",
                report / "nets.xml",
            ],
        ]:
            result = subprocess.run(["kicad-cli", *args], cwd=BOARD, check=False)
            if result.returncode and args[-1].is_file() and args[-1].suffix == ".txt":
                print(args[-1].read_text())
            result.check_returncode()
        # The board library uses pad-based origins. This export checks sides and packages,
        # and is not a centroid file for a placement machine.
        placements = rows(report / "positions.csv")
        actual_parts = {r["Ref"]: (r["Val"], r["Package"], r["Side"]) for r in placements}
        wanted_parts = {
            r["Reference"]: (
                r["Value"],
                r["Land_pattern"],
                "bottom" if r["Reference"] in {"D2", "Q1", "R3", "R4"} else "top",
            )
            for r in rows(BOARD / "BOM.csv")
            if not r["Reference"].startswith("J")
        }
        if len(placements) != 9 or actual_parts != wanted_parts:
            raise ValueError("Unexpected KiCad SMD side, value or package")
        nets = ET.parse(report / "nets.xml").findall("nets/net")
        actual = [
            frozenset(node.get("ref") + "." + node.get("pin") for node in net.findall("node"))
            for net in nets
        ]
        expected = expected_pins()
        groups = {
            frozenset(pin for pin, name in expected.items() if name == net)
            for net in set(expected.values())
        }
        if len(actual) != len(groups) or set(actual) != groups:
            raise ValueError("KiCad netlist differs from B2 reference")
        if args_cli.save_reports:
            target = Path(__file__).parent / "B2H"
            target.mkdir(exist_ok=True)
            for name in ("erc.txt", "drc.txt"):
                shutil.copyfile(report / name, target / name)
            inputs = [
                BOARD / name
                for name in (
                    "Q4B.kicad_pcb",
                    "Q4B.kicad_sch",
                    "Q4B.kicad_pro",
                    "B2.kicad_sym",
                    "fp-lib-table",
                    "sym-lib-table",
                    "BOM.csv",
                )
            ]
            inputs.extend(sorted((BOARD / "B2.pretty").glob("*.kicad_mod")))
            manifest = "".join(
                f"{hashlib.sha256(p.read_bytes()).hexdigest()}  {p.relative_to(BOARD)}\n" for p in inputs
            )
            (target / "inputs.sha256").write_text(manifest)
            (target / "version.txt").write_text(
                f"KiCad {version}\n{len(actual)} pin groups match baseline\nSMD BOM and placement sides match (5 top, 4 bottom)\n"
            )
        print(f"PASS: KiCad {version} ERC, DRC, schematic parity and pin groups")


if __name__ == "__main__":
    main()
