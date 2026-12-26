"""Independent checks for the B2 double-sided, single-via board and harness."""

import csv
import json
import re
from collections import defaultdict
from itertools import combinations
from pathlib import Path

import sexpdata
from shapely.geometry import LineString, Point, box
from shapely.ops import polygonize, unary_union

ROOT = Path(__file__).resolve().parents[1]
BOARD = ROOT / "hardware/B2"
HARNESS = ROOT / "hardware/harness"


def require(condition, message):
    if not condition:
        raise ValueError(message)


def rows(path):
    with path.open(encoding="utf-8") as source:
        return list(csv.DictReader(source))


def expected_pins():
    mapping = json.loads((ROOT / "qa/baseline/checks.json").read_text())["map"]
    pins = {pin: net for net, group in mapping.items() for pin in group.split()}
    for number in (3, 5, 10, 12):
        pins[f"J1.{number}"] = f"unconnected-(J1-NC-Pad{number})"
    return pins


def children(node, key):
    return [entry for entry in node if isinstance(entry, list) and str(entry[0]) == key]


def field(node, key):
    return children(node, key)[0]


def properties(node):
    return {entry[1]: entry[2] for entry in children(node, "property")}


def check_schematic(sch, expected, values):
    labels = {tuple(field(label, "at")[1:3]): label[1] for label in children(sch, "global_label")}
    unused = {tuple(field(mark, "at")[1:3]) for mark in children(sch, "no_connect")}
    for wire in children(sch, "wire"):
        start, end = [tuple(p[1:]) for p in children(field(wire, "pts"), "xy")]
        require((start in labels) != (end in labels), "Unexpected B2 label wiring")
        if end in labels:
            start, end = end, start
        labels[end] = labels[start]
    library = {part[1]: part for part in children(field(sch, "lib_symbols"), "symbol")}
    found = {}
    for part in children(sch, "symbol"):
        x, y, angle = field(part, "at")[1:]
        ref = properties(part)["Reference"]
        require(angle == 0 and not children(part, "mirror"), f"Unsupported orientation {ref}")
        require(properties(part)["Value"] == values[ref], f"Schematic BOM mismatch {ref}")
        for unit in children(library[field(part, "lib_id")[1]], "symbol"):
            for pin in children(unit, "pin"):
                dx, dy = field(pin, "at")[1:3]
                location = (round(x + dx, 4), round(y - dy, 4))
                name = ref + "." + field(pin, "number")[1]
                if location in unused:
                    require(location not in labels and expected[name].startswith("unconnected-"), name)
                    found[name] = expected[name]
                else:
                    found[name] = labels[location]
    require(found == expected and len(unused) == 4, "Schematic pin groups changed")


def check_courtyards(board):
    """Require closed envelopes on each populated side, including solder tails."""
    occupied = {"F": [], "B": []}
    for part in children(board, "footprint"):
        ref = properties(part)["Reference"]
        x, y, angle = field(part, "at")[1:]

        def transform(u, v, x=x, y=y, angle=angle):
            dx, dy = {0: (u, v), -90: (-v, u), 180: (-u, -v)}[angle]
            return x + dx, y + dy

        for side in ("F", "B"):
            pads = [p for p in children(part, "pad") if field(p, "layers")[1][0] in (side, "*")]
            if not pads:
                continue
            lines = [
                LineString([transform(*field(line, k)[1:]) for k in ("start", "end")])
                for line in children(part, "fp_line")
                if field(line, "layer")[1] == side + ".CrtYd"
            ]
            region = unary_union(list(polygonize(lines)))
            require(
                not region.is_empty and region.boundary.equals(unary_union(lines)),
                f"Open courtyard {ref}",
            )
            for pad in pads:
                u, v = transform(*field(pad, "at")[1:3])
                w, h = field(pad, "size")[1:]
                if angle == -90:
                    w, h = h, w
                require(
                    region.covers(box(u - w / 2, v - h / 2, u + w / 2, v + h / 2)),
                    f"Pad outside courtyard {ref}",
                )
            for name, other in occupied[side]:
                require(region.disjoint(other), f"Courtyard overlap {ref}/{name}")
            occupied[side].append((ref, region))
    print("PASS B2H: front and back courtyards enclose pads without overlap")


def check_board(board, expected, values):
    for kind in ("arc", "zone"):
        require(not children(board, kind), f"Unsupported copper type {kind}")
    copper = []
    # Approximate silk bounds for centered horizontal reference and pin labels.
    labels = []

    def mark(t, x, y, h, side):
        w = h * 0.51 * len(t)
        labels.append((t, side[0], box(x - w, y - 0.62 * h, x + w, y + 0.62 * h)))

    for t in children(board, "gr_text"):
        height = field(field(field(t, "effects"), "font"), "size")[1]
        mark(t[1], *field(t, "at")[1:3], height, field(t, "layer")[1])
    pads = {}
    lengths = defaultdict(float)
    for part in children(board, "footprint"):
        ref = properties(part)["Reference"]
        require(properties(part)["Value"] == values[ref], f"PCB BOM mismatch {ref}")
        x, y, *angle = field(part, "at")[1:]
        side = "B.Cu" if ref in {"Q1", "D2", "R3", "R4"} else "F.Cu"
        deg = {"U1": -90, "D1": -90, "Q1": 180, "D2": 180, "R3": 0, "R5": 180}.get(ref, 0)
        require(sum(angle) == deg and field(part, "layer")[1] == side, ref)
        reference = next(t for t in children(part, "property") if t[1] == "Reference")
        dx, dy = field(reference, "at")[1:3]
        if deg == -90:
            dx, dy = -dy, dx
        elif deg == 180:
            dx, dy = -dx, -dy
        mark(ref, x + dx, y + dy, 0.8, side)
        library = BOARD / "B2.pretty" / (part[1].split(":")[1] + ".kicad_mod")
        original = {p[1]: p for p in children(sexpdata.loads(library.read_text()), "pad")}
        for pad in children(part, "pad"):
            dx, dy, *rotation = field(pad, "at")[1:]
            width, height = field(pad, "size")[1:]
            shape = str(pad[3])
            require(sum(rotation) == deg and shape in ("circle", "rect"), ref)
            source = original[pad[1]]
            require(field(source, "at")[1:3] == [dx, -dy if side == "B.Cu" else dy], ref)
            require(field(source, "size") == field(pad, "size"), ref)
            if ref.startswith("R"):
                require((width, height) == (1.9, 1.8) and part[1] == "B2:R1206_" + ref, ref)
            if shape == "rect":
                expected_layers = {side, side[0] + ".Paste", side[0] + ".Mask"}
                require(set(field(pad, "layers")[1:]) == expected_layers, ref)
            else:
                require(field(pad, "drill") == field(source, "drill"), ref)
                require(field(pad, "layers")[1:] == ["*.Cu", "*.Mask"], ref)
            if deg == -90:
                dx, dy = -dy, dx
                width, height = height, width
            elif deg == 180:
                dx, dy = -dx, -dy
            if ref == "J1":
                column, row = divmod(int(pad[1]) - 1, 2)
                require((dx, dy, field(pad, "drill")[1]) == (-2 * column, -2 * row, 0.8), "J1 grid")
            cx, cy = x + dx, y + dy
            if shape == "circle":
                require(width == height, "Oval pad")
                geometry = Point(cx, cy).buffer(width / 2)
            else:
                geometry = box(cx - width / 2, cy - height / 2, cx + width / 2, cy + height / 2)
            net = field(pad, "net")[1]
            if side == "B.Cu" or shape == "circle":
                # Bottom rails extend 0.35 mm inward, plus 0.20 mm lateral play.
                require(geometry.bounds[0] > 88.55 and geometry.bounds[2] < 107.45, "Rail contact")
            pads[ref + "." + pad[1]] = net
            copper.append((net, field(pad, "layers")[1], geometry))
    for text, face, bounds in labels:
        for net, layer, shape in copper:
            if layer[0] in ("*", face):
                require(bounds.distance(shape) >= 0.15, f"Label {text} near {net}")
    require(pads == expected, "PCB pads differ from B2 reference")
    for track in children(board, "segment"):
        net = field(track, "net")[1]
        line = LineString([field(track, key)[1:] for key in ("start", "end")])
        # SODR leaves J1.2 toward +X for the low-current sensing branch.
        if net == "CCM_RMF14" or (net == "SODR_CMF17" and max(x for x, y in line.coords) <= 106):
            require(field(track, "width")[1] >= 1, "Thin radar bridge")
        if net.endswith(("_H", "_L")):
            require(field(track, "layer")[1] == "B.Cu", "CAN layer")
        lengths[net] += line.length
        copper.append((net, field(track, "layer")[1], line.buffer(field(track, "width")[1] / 2)))
    vias = children(board, "via")
    require(len(vias) == 1, "Expected one via")
    via = vias[0]
    require(
        field(via, "net")[1] == "OC_C"
        and field(via, "size")[1] == 0.7
        and field(via, "drill")[1] == 0.3
        and field(via, "layers")[1:] == ["F.Cu", "B.Cu"],
        "Via",
    )
    copper.append(("OC_C", "*.Cu", Point(*field(via, "at")[1:]).buffer(0.35)))
    # Compact layout datum is fixed by the right-angle connector and tray.
    outline = box(88, 60, 108, 103)
    edges = [
        LineString([field(edge, key)[1:] for key in ("start", "end")])
        for edge in children(board, "gr_line")
        if field(edge, "layer")[1] == "Edge.Cuts"
    ]
    require(len(edges) == 4 and outline.boundary.equals(unary_union(edges)), "B2H outline")
    inner = outline.buffer(-0.5)
    require(all(inner.covers(shape) for _, _, shape in copper), "Copper near board edge")
    adjacent = defaultdict(set)
    nets = defaultdict(set)
    clearance = float("inf")
    for index, (net, layer, geometry) in enumerate(copper):
        require(layer in ("*.Cu", "F.Cu", "B.Cu") and net in expected.values(), net)
        nets[net].add(index)
    for i, j in combinations(range(len(copper)), 2):
        net, layer, geometry = copper[i]
        other, side, shape = copper[j]
        if layer != side and "*.Cu" not in (layer, side):
            continue
        if net != other:
            clearance = min(clearance, geometry.distance(shape))
        elif geometry.intersects(shape):
            adjacent[i].add(j)
            adjacent[j].add(i)
    for net, nodes in nets.items():
        remaining = nodes.copy()
        frontier = {remaining.pop()}
        while frontier:
            neighbors = adjacent[frontier.pop()] & remaining
            remaining -= neighbors
            frontier |= neighbors
        require(not remaining, f"Open copper: {net}")
    require(clearance >= 0.2 - 1e-8, f"Copper separation {clearance}")
    print(
        f"PASS B2: {len(pads)} pins, {len(copper) - len(pads) - 1} segments, 1 via, minimum {clearance:.3f} mm"
    )
    for high, low in [
        ("CAR_H", "CAR_L"),
        ("RAD8_H", "RAD7_L"),
        ("RAD9_H", "RAD11_L"),
        ("IPMA_H", "IPMA_L"),
    ]:
        require(abs(lengths[high] - lengths[low]) <= 0.60, f"Pair mismatch {high}/{low}")
        print(f"  {high}/{low} routed mm: {lengths[high]:.2f}/{lengths[low]:.2f}")


def check_harness(expected):
    circuits = "NC RMF17 NC NC RMF16 RRB08 BDB06 BDB05 RMF14 NC CMF17 VMF13 VMF12 CMF16 VMF13 VMF12 CRB08 CMF14 VMF05 VMF04"
    for pin, (row, circuit) in enumerate(
        zip(rows(HARNESS / "H1.csv"), circuits.split(), strict=True), 1
    ):
        require(row["q4_module_pin"] == row["q4_car_pin"] == str(pin), f"H1 pin {pin}")
        require(row["ford_circuit"] == circuit, f"H1 circuit {pin}")
        require(row["branch"] == ("R6.1" if pin == 2 else ""), f"H1 branch {pin}")
        gauge = "18" if pin in {2, 5, 9, 11, 14, 18} else "22"
        require(row["ford_awg"] == ("" if circuit == "NC" else gauge), f"H1 gauge {pin}")
        routes = {
            1: "PT5",
            10: "PT1",
            2: "PT4",
            5: "PT3",
            6: "PT2",
            7: "J1.6-J1.18",
            8: "J1.4-J1.16",
            9: "J1.1-J1.17",
            11: "J1.2-J1.14",
            19: "J1.7-J1.11",
            20: "J1.8-J1.9",
        }
        via = f"PT{24 - pin}" if 12 <= pin <= 18 else routes.get(pin, "OPEN")
        require(row["via"] == via, f"Q4 via {pin}")
    loom = rows(HARNESS / "loom.csv")
    wanted = {
        (pin, pin.replace("J2.", "BOX18."), net)
        for pin, net in expected.items()
        if pin.startswith("J2.")
    }
    wanted.add(("R6.2", "J3.1", expected["J3.1"]))
    require(
        len(loom) == len(wanted) and {(r["from"], r["to"], r["net"]) for r in loom} == wanted,
        "Harness continuity map differs from B2",
    )
    print("PASS H1: 20 positions, one RMF17 sense branch, 15 Box leads")


def main():
    expected = expected_pins()
    values = {row["Reference"]: row["Value"] for row in rows(BOARD / "BOM.csv")}
    require(set(values) == {pin.split(".")[0] for pin in expected}, "BOM references")
    board = sexpdata.loads((BOARD / "Q4B.kicad_pcb").read_text())
    schematic = sexpdata.loads((BOARD / "Q4B.kicad_sch").read_text())
    check_schematic(schematic, expected, values)
    footprints = {row["Reference"]: "B2:" + row["Land_pattern"] for row in rows(BOARD / "BOM.csv")}
    require(
        footprints == {properties(t)["Reference"]: t[1] for t in children(board, "footprint")},
        "PCB footprint mismatch",
    )
    require(
        footprints
        == {
            properties(t)["Reference"]: properties(t)["Footprint"] for t in children(schematic, "symbol")
        },
        "Schematic footprint mismatch",
    )
    check_board(board, expected, values)
    check_courtyards(board)
    check_harness(expected)
    for path in ROOT.rglob("*.md"):
        if ".venv" in path.parts:
            continue
        for target in re.findall(r"\]\(([^)]+)\)", path.read_text()):
            if not target.startswith(("https:", "http:", "#")):
                require((path.parent / target.split("#")[0]).exists(), f"{path}: {target}")


if __name__ == "__main__":
    main()
