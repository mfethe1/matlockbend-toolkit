import sys
import json
import math
import ezdxf
from typing import Dict, List, Any

# Mocking a "Semantic Classifier" (Placeholders for SAM 2 logic)
def classify_layer(layer_name: str) -> str:
    """Guess the semantic type of a layer based on industry standard names."""
    name = layer_name.lower()
    if any(x in name for x in ['wall', 'struc', 'fram']):
        return "WALL"
    elif any(x in name for x in ['door', 'glaz', 'wind']):
        return "OPENING"
    elif any(x in name for x in ['plumb', 'fix', 'san']):
        return "PLUMBING"
    elif any(x in name for x in ['elec', 'pow', 'lite']):
        return "ELECTRICAL"
    elif any(x in name for x in ['hvac', 'mech', 'duct']):
        return "HVAC"
    else:
        return "OTHER"

def parse_dxf(file_path: str) -> Dict[str, Any]:
    """
    Parses a DXF file to extract geometry and classify it for estimation.
    Returns a JSON-serializable dictionary structure.
    """
    try:
        doc = ezdxf.readfile(file_path)
        msp = doc.modelspace()
    except IOError:
        return {"error": "Not a DXF file or file not found."}
    except ezdxf.DXFStructureError:
        return {"error": "Invalid or corrupted DXF file."}

    estimation_data = {
        "metadata": {
            "units": doc.header.get('$INSUNITS', 0), # 0 = Unitless, 1 = Inches, 4 = MM
            "filename": file_path
        },
        "layers": {},
        "summary": {
            "total_wall_length_ft": 0.0,
            "layer_counts": {}
        }
    }

    print(f"Processing {file_path}...")

    # Iterate through entities
    for e in msp:
        layer = e.dxf.layer
        semantic_type = classify_layer(layer)
        
        if semantic_type == "OTHER":
            continue

        if layer not in estimation_data["layers"]:
            estimation_data["layers"][layer] = {
                "type": semantic_type,
                "segments": [],
                "color": e.dxf.color,
                "total_length": 0.0
            }

        # Extract Geometry
        length = 0.0
        start = (0,0)
        end = (0,0)

        if e.dxftype() == 'LINE':
            start = e.dxf.start
            end = e.dxf.end
            length = math.hypot(end[0] - start[0], end[1] - start[1])
        
        elif e.dxftype() == 'LWPOLYLINE':
            # Simplified polyline length calculation
            points = e.get_points()
            for i in range(len(points) - 1):
                p1 = points[i]
                p2 = points[i+1]
                seg_len = math.hypot(p2[0] - p1[0], p2[1] - p1[1])
                length += seg_len
                # Store simplified segments for 3D rendering
                estimation_data["layers"][layer]["segments"].append({
                    "start": {"x": p1[0], "y": p1[1]},
                    "end": {"x": p2[0], "y": p2[1]},
                    "length": seg_len
                })
        
        if length > 0:
            estimation_data["layers"][layer]["total_length"] += length
            if semantic_type == "WALL":
                estimation_data["summary"]["total_wall_length_ft"] += length # Assuming units=inches/feet needs normalization

    # Normalize Units (Mock logic: assume inches if large numbers, feet if small)
    # Real logic needs to check $INSUNITS
    total_len = estimation_data["summary"]["total_wall_length_ft"]
    if total_len > 1000: # Likely inches
        estimation_data["summary"]["total_wall_length_ft"] = total_len / 12.0
        units = "Inches"
    else:
        units = "Feet"
    
    estimation_data["metadata"]["detected_units"] = units

    return estimation_data

if __name__ == "__main__":
    # Create a mock file or read argument
    if len(sys.argv) > 1:
        result = parse_dxf(sys.argv[1])
        print(json.dumps(result, indent=2))
    else:
        print("Usage: python process_cad.py <file.dxf>")
