import ezdxf
import json
import sys

def parse_dxf(file_path):
    """
    Parses a DXF file to extract layers and basic entity counts.
    This acts as the 'Layer Extractor' for the cost estimation model.
    """
    try:
        doc = ezdxf.readfile(file_path)
    except IOError:
        print(json.dumps({"error": f"Not a DXF file or a generic I/O error: {file_path}"}))
        sys.exit(1)
    except ezdxf.DXFStructureError:
        print(json.dumps({"error": "Invalid or corrupted DXF file."}))
        sys.exit(1)

    # Layer Analysis
    layers = {}
    for layer in doc.layers:
        layers[layer.dxf.name] = {
            "color": layer.dxf.color,
            "line_weight": layer.dxf.lineweight,
            "entity_count": 0,
            "total_length": 0.0
        }

    # Entity Analysis (Lines/Polylines)
    msp = doc.modelspace()
    for e in msp:
        layer_name = e.dxf.layer
        if layer_name not in layers:
            layers[layer_name] = {"entity_count": 0, "total_length": 0.0}
        
        layers[layer_name]["entity_count"] += 1
        
        # Calculate rough linear footage for lines
        if e.dxftype() == 'LINE':
            start = e.dxf.start
            end = e.dxf.end
            length = ((end[0] - start[0])**2 + (end[1] - start[1])**2)**0.5
            layers[layer_name]["total_length"] += length
        # TODO: Add Polyline/Arc length logic

    # Output structured data for the pricing engine
    result = {
        "filename": file_path,
        "layers": layers,
        "summary": {
            "total_layers": len(layers),
            "total_entities": sum(l["entity_count"] for l in layers.values())
        }
    }
    
    print(json.dumps(result, indent=2))

if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python dwg_parser.py <file.dxf>")
        sys.exit(1)
    
    parse_dxf(sys.argv[1])
