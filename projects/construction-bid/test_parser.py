#!/usr/bin/env python3
"""
Test script for blueprint parser - uses mock data when API key unavailable
"""

import json
import sys
from pathlib import Path

# Mock parsed data for testing without API key
MOCK_BLUEPRINT_DATA = {
    "mock_blueprint.png": {
        "blueprint_type": "residential",
        "rooms": [
            {
                "name": "Living Room",
                "dimensions": {
                    "length": "20 ft",
                    "width": "15 ft",
                    "height": "8 ft"
                },
                "square_footage": "300",
                "materials": ["drywall", "wood flooring", "paint"],
                "fixtures": ["2 windows", "1 door"],
                "notes": "Main living space with natural lighting"
            },
            {
                "name": "Kitchen",
                "dimensions": {
                    "length": "15 ft",
                    "width": "15 ft",
                    "height": "8 ft"
                },
                "square_footage": "225",
                "materials": ["drywall", "tile flooring", "paint"],
                "fixtures": ["2 windows", "1 door", "sink"],
                "notes": "Kitchen area with basic fixtures"
            },
            {
                "name": "Bedroom",
                "dimensions": {
                    "length": "25 ft",
                    "width": "15 ft",
                    "height": "8 ft"
                },
                "square_footage": "375",
                "materials": ["drywall", "carpet flooring", "paint"],
                "fixtures": ["2 windows", "1 door"],
                "notes": "Master bedroom"
            }
        ],
        "structural_elements": {
            "walls": "Standard wood frame construction",
            "foundation": "Not visible in floor plan",
            "framing": "2x4 standard framing",
            "other": ["Interior partition walls"]
        },
        "overall_dimensions": {
            "total_square_footage": "900",
            "levels": "1"
        },
        "materials_summary": {
            "primary_materials": ["drywall", "wood framing", "paint", "flooring"],
            "quantities": {
                "drywall": "~2000 sq ft",
                "flooring": "~900 sq ft"
            }
        }
    }
}


def test_with_mock_data(blueprint_path: str, output_dir: str):
    """Test the parser structure with mock data"""
    
    # Import the parser module
    sys.path.insert(0, str(Path(__file__).parent))
    import blueprint_parser
    
    filename = Path(blueprint_path).name
    
    # Get mock data if available
    if filename in MOCK_BLUEPRINT_DATA:
        parsed_data = MOCK_BLUEPRINT_DATA[filename].copy()
        parsed_data["source_file"] = filename
        parsed_data["analysis_model"] = "mock-data-v1"
        print(f"✓ Using mock data for: {filename}")
    else:
        # Generic mock data
        parsed_data = {
            "blueprint_type": "unknown",
            "rooms": [],
            "structural_elements": {},
            "overall_dimensions": {"total_square_footage": "0", "levels": "1"},
            "materials_summary": {"primary_materials": [], "quantities": {}},
            "source_file": filename,
            "analysis_model": "mock-data-v1",
            "note": "This is mock data - real analysis requires Anthropic API key"
        }
        print(f"✓ Using generic mock data for: {filename}")
    
    # Test cost estimation
    print("✓ Testing cost estimation...")
    try:
        # Create a mock parser instance for cost calculation
        # We'll calculate costs without the API
        costs = calculate_mock_costs(parsed_data)
        parsed_data["cost_estimate"] = costs
        print(f"✓ Cost estimation complete: ${costs['total_estimated_cost']:,.2f}")
    except Exception as e:
        print(f"✗ Cost estimation failed: {e}")
    
    # Save results
    output_path = Path(output_dir) / f"{Path(blueprint_path).stem}_result.json"
    output_path.parent.mkdir(parents=True, exist_ok=True)
    
    with open(output_path, 'w') as f:
        json.dump(parsed_data, f, indent=2)
    
    print(f"✓ Results saved to: {output_path}")
    return parsed_data


def calculate_mock_costs(parsed_data):
    """Calculate costs using the same logic as BlueprintParser"""
    from blueprint_parser import COST_DATABASE
    
    costs = {
        "rooms": [],
        "materials": {},
        "fixtures": {},
        "labor": {},
        "total_estimated_cost": 0.0,
        "notes": []
    }
    
    total_sqft = 0
    
    for room in parsed_data.get("rooms", []):
        room_cost = {
            "name": room.get("name", "Unknown"),
            "square_footage": 0,
            "materials_cost": 0,
            "fixtures_cost": 0,
            "labor_cost": 0,
            "total": 0
        }
        
        # Extract square footage
        sqft_str = room.get("square_footage", "0")
        try:
            sqft = float(''.join(filter(lambda x: x.isdigit() or x == '.', str(sqft_str))))
            room_cost["square_footage"] = sqft
            total_sqft += sqft
        except:
            pass
        
        # Estimate materials cost
        sqft = room_cost["square_footage"]
        if sqft > 0:
            drywall_cost = (sqft * 2) * COST_DATABASE["materials"]["drywall"]["cost"]
            flooring_cost = sqft * COST_DATABASE["materials"]["flooring"]["cost"]
            paint_cost = (sqft * 2) * COST_DATABASE["materials"]["paint"]["cost"]
            
            room_cost["materials_cost"] = drywall_cost + flooring_cost + paint_cost
        
        # Count fixtures
        fixtures = room.get("fixtures", [])
        for fixture in fixtures:
            fixture_lower = str(fixture).lower()
            for fixture_type, data in COST_DATABASE["fixtures"].items():
                if fixture_type in fixture_lower:
                    room_cost["fixtures_cost"] += data["cost"]
        
        # Labor estimate
        room_cost["labor_cost"] = sqft * 15.0
        
        # Calculate room total
        room_cost["total"] = (
            room_cost["materials_cost"] + 
            room_cost["fixtures_cost"] + 
            room_cost["labor_cost"]
        )
        
        costs["rooms"].append(room_cost)
        costs["total_estimated_cost"] += room_cost["total"]
    
    costs["notes"].append(f"Total area analyzed: {total_sqft:.0f} sq ft")
    costs["notes"].append(
        "This is a rough estimate based on placeholder costs. "
        "Actual costs will vary based on location, materials quality, "
        "labor rates, and project complexity."
    )
    
    return costs


def main():
    """Main test runner"""
    samples_dir = Path(__file__).parent / "samples"
    results_dir = samples_dir / "results"
    
    print("=" * 60)
    print("Blueprint Parser Test (Mock Mode)")
    print("=" * 60)
    print()
    
    # Find all image files
    image_files = list(samples_dir.glob("*.png")) + list(samples_dir.glob("*.jpg"))
    
    if not image_files:
        print("✗ No sample blueprints found in samples/")
        return 1
    
    print(f"Found {len(image_files)} sample blueprints")
    print()
    
    # Test each blueprint
    for blueprint_path in image_files:
        print(f"Processing: {blueprint_path.name}")
        print("-" * 60)
        try:
            result = test_with_mock_data(str(blueprint_path), str(results_dir))
            print()
        except Exception as e:
            print(f"✗ Error: {e}")
            import traceback
            traceback.print_exc()
            print()
    
    print("=" * 60)
    print(f"✓ Test complete! Results saved to: {results_dir}")
    print()
    print("NOTE: These tests use mock data. To test with real API:")
    print("  1. Set ANTHROPIC_API_KEY environment variable")
    print("  2. Run: python blueprint_parser.py <blueprint_file>")
    print("=" * 60)
    
    return 0


if __name__ == "__main__":
    sys.exit(main())
