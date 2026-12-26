"""Run KiCad 10 sign-off checks without overwriting the saved baseline."""

import subprocess
import tempfile
import xml.etree.ElementTree as ET
from pathlib import Path

from verify import BOARD, expected_pins


def main():
    with tempfile.TemporaryDirectory() as directory:
        report = Path(directory)
        for args in [
            ["sch", "erc", "--exit-code-violations", "Q4B.kicad_sch", "-o", report / "erc.txt"],
            [
                "pcb",
                "drc",
                "--schematic-parity",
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
            subprocess.run(["kicad-cli", *args], cwd=BOARD, check=True)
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
        print("PASS: KiCad ERC, DRC, schematic parity and pin groups")


if __name__ == "__main__":
    main()
