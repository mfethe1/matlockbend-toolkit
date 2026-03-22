"""
BuildBid CAD Parser - DXF and DWG support

Strategy:
1. Try ezdxf.readfile() first (native DXF)
2. If that fails, try ezdxf.recover.readfile() (DXF recovery + some DWG support)
3. Extract: layers, text annotations, polyline areas (room candidates), line lengths
4. Output JSON summary for the iterative extraction pipeline

DWG limitation note:
  ezdxf supports DXF natively. DWG is Autodesk's proprietary binary format.
  ezdxf can sometimes read DWG via the recover module (older formats).
  For true production DWG support, integrate Autodesk APS (Forge) API.
"""

import ezdxf
import ezdxf.recover
import json
import sys
import math
import re
from pathlib import Path


def polygon_area(vertices):
    """Shoelace formula for polygon area."""
    n = len(vertices)
    if n < 3:
        return 0
    area = 0
    for i in range(n):
        j = (i + 1) % n
        area += vertices[i][0] * vertices[j][1]
        area -= vertices[j][0] * vertices[i][1]
    return abs(area) / 2


def detect_units_and_scale(doc):
    """
    Detect the drawing units and return a multiplier to convert to feet.
    CAD files can be in: inches, feet, mm, cm, m
    """
    # ezdxf units codes: 0=Unitless, 1=Inches, 2=Feet, 3=Miles, 4=mm, 5=cm, 6=m, 7=km
    unit_code = doc.header.get("$INSUNITS", 0)
    
    to_feet = {
        0: 1.0,      # Unitless — assume feet
        1: 1/12,     # Inches → feet
        2: 1.0,      # Feet
        3: 5280,     # Miles → feet (unlikely but valid)
        4: 0.00328,  # mm → feet
        5: 0.0328,   # cm → feet
        6: 3.281,    # m → feet
        7: 3280.84,  # km → feet (very unlikely)
    }
    return to_feet.get(unit_code, 1.0), unit_code


def extract_text_annotations(msp):
    """Extract all text/mtext labels from modelspace."""
    labels = []
    for entity in msp:
        try:
            if entity.dxftype() in ("TEXT", "ATTDEF", "ATTRIB"):
                text = entity.dxf.text.strip()
                if text and len(text) > 0:
                    pos = entity.dxf.insert
                    labels.append({
                        "text": text,
                        "x": float(pos.x) if hasattr(pos, 'x') else 0,
                        "y": float(pos.y) if hasattr(pos, 'y') else 0,
                        "layer": entity.dxf.layer,
                    })
            elif entity.dxftype() == "MTEXT":
                # Strip formatting codes from MTEXT
                raw = entity.text if hasattr(entity, 'text') else entity.dxf.text
                clean = re.sub(r'\\[A-Za-z][^;]*;|\\[pP][^;]*;|\{|\}', '', raw).strip()
                if clean:
                    ins = entity.dxf.insert
                    labels.append({
                        "text": clean,
                        "x": float(ins.x) if hasattr(ins, 'x') else 0,
                        "y": float(ins.y) if hasattr(ins, 'y') else 0,
                        "layer": entity.dxf.layer,
                    })
        except Exception:
            continue
    return labels


def extract_room_candidates(msp, scale_to_feet):
    """
    Find closed polylines/rectangles that could be rooms.
    Uses Shoelace formula for area. Filters by size (>50 SF, <50,000 SF).
    """
    rooms = []
    MIN_AREA_SF = 50
    MAX_AREA_SF = 50_000

    for entity in msp:
        try:
            if entity.dxftype() == "LWPOLYLINE":
                if entity.is_closed:
                    pts = [(p[0], p[1]) for p in entity.get_points()]
                    raw_area = polygon_area(pts)
                    area_sf = raw_area * (scale_to_feet ** 2)
                    
                    if MIN_AREA_SF <= area_sf <= MAX_AREA_SF:
                        # Compute bounding box for perimeter estimate
                        xs = [p[0] for p in pts]
                        ys = [p[1] for p in pts]
                        w = (max(xs) - min(xs)) * scale_to_feet
                        h = (max(ys) - min(ys)) * scale_to_feet
                        
                        centroid_x = sum(xs) / len(xs)
                        centroid_y = sum(ys) / len(ys)

                        rooms.append({
                            "area_sf": round(area_sf, 1),
                            "perimeter_lf": round(2 * (w + h), 1),  # approx from bbox
                            "layer": entity.dxf.layer,
                            "centroid_x": centroid_x,
                            "centroid_y": centroid_y,
                            "vertex_count": len(pts),
                        })

            elif entity.dxftype() == "POLYLINE":
                # Old-style polyline
                vertices = [(v.dxf.location.x, v.dxf.location.y) for v in entity.vertices]
                if len(vertices) >= 3:
                    raw_area = polygon_area(vertices)
                    area_sf = raw_area * (scale_to_feet ** 2)
                    if MIN_AREA_SF <= area_sf <= MAX_AREA_SF:
                        xs = [v[0] for v in vertices]
                        ys = [v[1] for v in vertices]
                        rooms.append({
                            "area_sf": round(area_sf, 1),
                            "perimeter_lf": round(2 * ((max(xs)-min(xs)) + (max(ys)-min(ys))) * scale_to_feet, 1),
                            "layer": entity.dxf.layer,
                            "centroid_x": sum(xs) / len(xs),
                            "centroid_y": sum(ys) / len(ys),
                            "vertex_count": len(vertices),
                        })
        except Exception:
            continue

    return rooms


def assign_labels_to_rooms(rooms, labels, label_radius_ft=20.0, scale_to_feet=1.0):
    """
    Assign text labels to rooms based on proximity of label centroid to room centroid.
    A label within label_radius_ft of a room's centroid is considered that room's label.
    """
    label_radius_raw = label_radius_ft / scale_to_feet if scale_to_feet != 0 else label_radius_ft
    
    for room in rooms:
        best_label = None
        best_dist = float("inf")
        for label in labels:
            dist = math.sqrt(
                (label["x"] - room["centroid_x"]) ** 2 +
                (label["y"] - room["centroid_y"]) ** 2
            )
            if dist < label_radius_raw and dist < best_dist:
                best_dist = dist
                best_label = label["text"]
        room["label"] = best_label or f"Space ({room['area_sf']} SF)"
    
    return rooms


def parse_layer_stats(msp, scale_to_feet):
    """Per-layer entity counts and total linear footage."""
    layers = {}
    for entity in msp:
        try:
            layer_name = entity.dxf.layer
            if layer_name not in layers:
                layers[layer_name] = {"entity_count": 0, "total_length_ft": 0.0, "types": {}}

            layers[layer_name]["entity_count"] += 1
            etype = entity.dxftype()
            layers[layer_name]["types"][etype] = layers[layer_name]["types"].get(etype, 0) + 1

            if etype == "LINE":
                start = entity.dxf.start
                end = entity.dxf.end
                length = math.sqrt(
                    (end.x - start.x) ** 2 + (end.y - start.y) ** 2
                ) * scale_to_feet
                layers[layer_name]["total_length_ft"] += length

            elif etype == "ARC":
                radius = entity.dxf.radius * scale_to_feet
                angle = abs(entity.dxf.end_angle - entity.dxf.start_angle) % 360
                arc_len = 2 * math.pi * radius * (angle / 360)
                layers[layer_name]["total_length_ft"] += arc_len

            elif etype == "LWPOLYLINE":
                for seg_start, seg_end in zip(list(entity.get_points()), list(entity.get_points())[1:]):
                    length = math.sqrt(
                        (seg_end[0] - seg_start[0]) ** 2 + (seg_end[1] - seg_start[1]) ** 2
                    ) * scale_to_feet
                    layers[layer_name]["total_length_ft"] += length
        except Exception:
            continue

    # Round lengths for cleaner output
    for stats in layers.values():
        stats["total_length_ft"] = round(stats["total_length_ft"], 2)

    return layers


def parse_cad_file(file_path):
    """Main entry point — tries readfile then recover.readfile."""
    doc = None
    method = "unknown"

    try:
        doc = ezdxf.readfile(file_path)
        method = "native"
    except Exception as e1:
        try:
            doc, _ = ezdxf.recover.readfile(file_path)
            method = "recover"
        except Exception as e2:
            return {
                "error": f"Cannot parse file: {e1} / {e2}",
                "filename": file_path,
                "supported_formats": "DXF (ASCII/Binary). DWG requires Autodesk APS for full support.",
            }

    msp = doc.modelspace()
    scale_to_feet, unit_code = detect_units_and_scale(doc)

    text_labels = extract_text_annotations(msp)
    room_candidates = extract_room_candidates(msp, scale_to_feet)
    room_candidates = assign_labels_to_rooms(room_candidates, text_labels, scale_to_feet=scale_to_feet)
    layer_stats = parse_layer_stats(msp, scale_to_feet)

    total_area = sum(r["area_sf"] for r in room_candidates)
    total_entities = sum(l["entity_count"] for l in layer_stats.values())

    # Extract spec-like annotations (text that contains numbers + units)
    spec_pattern = re.compile(r'\b\d+(?:\.\d+)?\s*(?:psi|psf|ksf|mph|ksi|lbs?|tons?|sf|lf|sq\s*ft|lin\s*ft|r-\d+|#\d+)\b', re.IGNORECASE)
    specs_found = [
        label["text"]
        for label in text_labels
        if spec_pattern.search(label["text"])
    ][:20]  # cap at 20

    # Material annotations (common material keywords in text)
    material_keywords = r'\b(concrete|rebar|steel|wood|lumber|gypsum|insulation|brick|masonry|asphalt|copper|pvc|hvac|plumbing)\b'
    materials_found = list({
        label["text"]
        for label in text_labels
        if re.search(material_keywords, label["text"], re.IGNORECASE)
    })[:15]

    return {
        "method": method,
        "filename": file_path,
        "units": {
            "code": unit_code,
            "to_feet_multiplier": scale_to_feet,
            "description": {0: "unitless/assumed feet", 1: "inches", 2: "feet", 4: "mm", 5: "cm", 6: "m"}.get(unit_code, "unknown"),
        },
        "summary": {
            "total_entities": total_entities,
            "total_layers": len(layer_stats),
            "room_candidates": len(room_candidates),
            "estimated_total_area_sf": round(total_area, 1),
            "text_annotations": len(text_labels),
        },
        "rooms": [
            {
                "label": r["label"],
                "area_sf": r["area_sf"],
                "perimeter_lf": r["perimeter_lf"],
                "layer": r["layer"],
            }
            for r in sorted(room_candidates, key=lambda r: r["area_sf"], reverse=True)
        ],
        "layers": layer_stats,
        "text_annotations": [label["text"] for label in text_labels[:30]],
        "specs_detected": specs_found,
        "materials_detected": materials_found,
    }


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print(json.dumps({"error": "Usage: python3 dwg_parser.py <file.dxf|file.dwg>"}))
        sys.exit(1)

    file_path = sys.argv[1]
    result = parse_cad_file(file_path)
    print(json.dumps(result, indent=2, default=str))
