import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import power
import verify


class HarnessChecks(unittest.TestCase):
    def test_wrong_return_and_swapped_can_are_rejected(self):
        for name, old, new in [
            ("H1.csv", "PT4,R6.1", "PT4,"),
            ("H1.csv", "J1.1-J1.17,", "J1.1-J1.17,R6.1"),
            ("loom.csv", "BOX18.13", "BOX18.15"),
        ]:
            with self.subTest(change=new), tempfile.TemporaryDirectory() as folder:
                for path in verify.HARNESS.glob("*.csv"):
                    content = path.read_text()
                    if path.name == name:
                        self.assertIn(old, content)
                        content = content.replace(old, new)
                    (Path(folder) / path.name).write_text(content)
                with patch.object(verify, "HARNESS", Path(folder)), self.assertRaises(ValueError):
                    verify.check_harness(verify.expected_pins())


class ParkingChecks(unittest.TestCase):
    def test_integration(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "current.csv"
            path.write_text("seconds,mA\n0,100\n43200,0\n86400,0\n")
            duration, total = power.integrate(path, 43200)
            self.assertEqual(duration, 86400)
            self.assertAlmostEqual(total, 0.6)

    def test_invalid_samples(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "current.csv"
            for bad in ("0,1", "2,1", "1,nan", "1,-1", "1,inf"):
                path.write_text(f"seconds,mA\n0,1\n{bad}\n")
                with self.subTest(sample=bad), self.assertRaisesRegex(ValueError, "gap|invalid"):
                    power.integrate(path, 1)


class BoardChecks(unittest.TestCase):
    def test_open_courtyard_is_rejected(self):
        board = verify.sexpdata.loads((verify.BOARD / "Q4B.kicad_pcb").read_text())
        part = verify.field(board, "footprint")
        part.remove(verify.field(part, "fp_line"))
        with self.assertRaisesRegex(ValueError, "courtyard"):
            verify.check_courtyards(board)

    def test_layout_faults_are_rejected(self):
        source = (verify.BOARD / "Q4B.kicad_pcb").read_text()
        values = {r["Reference"]: r["Value"] for r in verify.rows(verify.BOARD / "BOM.csv")}
        for fault in ("via", "side", "mirror", "silk", "outline"):
            with self.subTest(fault=fault):
                board = verify.sexpdata.loads(source)
                q1 = next(
                    f
                    for f in verify.children(board, "footprint")
                    if verify.properties(f)["Reference"] == "Q1"
                )
                if fault == "via":
                    board.remove(verify.field(board, "via"))
                elif fault == "silk":
                    verify.field(verify.field(board, "gr_text"), "at")[1:3] = [106, 74]
                elif fault == "outline":
                    verify.field(verify.field(board, "gr_line"), "end")[1] += 1
                elif fault == "side":
                    verify.field(q1, "layer")[1] = "F.Cu"
                else:
                    pad = next(p for p in verify.children(q1, "pad") if p[1] == "3")
                    verify.field(pad, "at")[2] *= -1
                with self.assertRaises(ValueError):
                    verify.check_board(board, verify.expected_pins(), values)
