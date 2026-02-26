#!/usr/bin/env python3
"""
Blueprint Parser - Construction Estimation POC
Analyzes construction blueprints using Claude Vision API to extract:
- Room names and dimensions
- Square footage
- Materials mentioned
- Fixtures and structural elements
- Cost estimation (placeholder)
"""

import os
import sys
import json
import base64
import argparse
from pathlib import Path
from typing import Dict, List, Any, Optional
from anthropic import Anthropic
from PIL import Image
import io

# Cost estimation database (placeholder - would be expanded in production)
COST_DATABASE = {
    "materials": {
        "drywall": {"unit": "sq ft", "cost": 1.50},
        "flooring": {"unit": "sq ft", "cost": 3.00},
        "paint": {"unit": "sq ft", "cost": 0.50},
        "concrete": {"unit": "sq ft", "cost": 4.00},
        "wood framing": {"unit": "linear ft", "cost": 2.50},
    },
    "fixtures": {
        "door": {"unit": "each", "cost": 200.00},
        "window": {"unit": "each", "cost": 300.00},
        "sink": {"unit": "each", "cost": 150.00},
        "toilet": {"unit": "each", "cost": 250.00},
        "bathtub": {"unit": "each", "cost": 500.00},
        "light fixture": {"unit": "each", "cost": 75.00},
    },
    "labor": {
        "general": {"unit": "hour", "cost": 45.00},
    }
}


class BlueprintParser:
    """Parse construction blueprints using Claude Vision API"""
    
    def __init__(self, api_key: Optional[str] = None):
        """
        Initialize the parser with Anthropic API key.
        
        Args:
            api_key: Anthropic API key. If None, will try to get from environment.
        """
        self.api_key = api_key or os.environ.get("ANTHROPIC_API_KEY")
        if not self.api_key:
            raise ValueError(
                "Anthropic API key not found. Set ANTHROPIC_API_KEY environment variable "
                "or pass api_key parameter."
            )
        self.client = Anthropic(api_key=self.api_key)
    
    def encode_image(self, image_path: str) -> tuple[str, str]:
        """
        Encode image to base64 for API.
        
        Args:
            image_path: Path to the image file
            
        Returns:
            Tuple of (base64_data, media_type)
        """
        path = Path(image_path)
        
        # Determine media type from extension
        ext = path.suffix.lower()
        media_type_map = {
            '.jpg': 'image/jpeg',
            '.jpeg': 'image/jpeg',
            '.png': 'image/png',
            '.gif': 'image/gif',
            '.webp': 'image/webp'
        }
        media_type = media_type_map.get(ext, 'image/jpeg')
        
        # Read and encode image
        with open(image_path, 'rb') as f:
            image_data = base64.standard_b64encode(f.read()).decode('utf-8')
        
        return image_data, media_type
    
    def parse_blueprint(self, image_path: str) -> Dict[str, Any]:
        """
        Parse a blueprint image using Claude Vision API.
        
        Args:
            image_path: Path to the blueprint image
            
        Returns:
            Dictionary with extracted information
        """
        print(f"Parsing blueprint: {image_path}")
        
        # Encode image
        image_data, media_type = self.encode_image(image_path)
        
        # Construct the prompt for Claude
        prompt = """You are a construction blueprint analyzer. Please analyze this blueprint/floor plan image and extract the following information in JSON format:

{
  "blueprint_type": "residential|commercial|industrial",
  "rooms": [
    {
      "name": "room name",
      "dimensions": {
        "length": "value with unit",
        "width": "value with unit",
        "height": "value with unit (if shown)"
      },
      "square_footage": "calculated area",
      "materials": ["list of materials mentioned"],
      "fixtures": ["doors", "windows", "sinks", etc.],
      "notes": "any special notes or features"
    }
  ],
  "structural_elements": {
    "walls": "description",
    "foundation": "type if visible",
    "framing": "details if shown",
    "other": []
  },
  "overall_dimensions": {
    "total_square_footage": "total area",
    "levels": "number of floors"
  },
  "materials_summary": {
    "primary_materials": [],
    "quantities": {}
  }
}

Please be as detailed as possible. If dimensions are shown, extract them precisely. If information is not visible or unclear, indicate that in the notes."""

        # Call Claude API
        try:
            message = self.client.messages.create(
                model="claude-3-5-sonnet-20241022",
                max_tokens=4096,
                messages=[
                    {
                        "role": "user",
                        "content": [
                            {
                                "type": "image",
                                "source": {
                                    "type": "base64",
                                    "media_type": media_type,
                                    "data": image_data,
                                },
                            },
                            {
                                "type": "text",
                                "text": prompt
                            }
                        ],
                    }
                ],
            )
            
            # Extract the text response
            response_text = message.content[0].text
            
            # Try to parse JSON from response
            # Claude might wrap JSON in markdown code blocks
            if "```json" in response_text:
                json_start = response_text.find("```json") + 7
                json_end = response_text.find("```", json_start)
                json_text = response_text[json_start:json_end].strip()
            elif "```" in response_text:
                json_start = response_text.find("```") + 3
                json_end = response_text.find("```", json_start)
                json_text = response_text[json_start:json_end].strip()
            else:
                json_text = response_text.strip()
            
            parsed_data = json.loads(json_text)
            
            # Add metadata
            parsed_data["source_file"] = str(Path(image_path).name)
            parsed_data["analysis_model"] = "claude-3-5-sonnet-20241022"
            
            return parsed_data
            
        except Exception as e:
            print(f"Error parsing blueprint: {e}")
            return {
                "error": str(e),
                "source_file": str(Path(image_path).name)
            }
    
    def estimate_costs(self, parsed_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Generate cost estimates based on parsed blueprint data.
        
        Args:
            parsed_data: The parsed blueprint data
            
        Returns:
            Dictionary with cost estimates
        """
        costs = {
            "rooms": [],
            "materials": {},
            "fixtures": {},
            "labor": {},
            "total_estimated_cost": 0.0,
            "notes": []
        }
        
        total_sqft = 0
        
        # Process each room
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
            
            # Estimate materials cost (placeholder calculation)
            # Assume: drywall for walls/ceiling + flooring
            sqft = room_cost["square_footage"]
            if sqft > 0:
                # Rough estimate: 2x sqft for walls + ceiling, 1x for floor
                drywall_cost = (sqft * 2) * COST_DATABASE["materials"]["drywall"]["cost"]
                flooring_cost = sqft * COST_DATABASE["materials"]["flooring"]["cost"]
                paint_cost = (sqft * 2) * COST_DATABASE["materials"]["paint"]["cost"]
                
                room_cost["materials_cost"] = drywall_cost + flooring_cost + paint_cost
            
            # Count fixtures
            fixtures = room.get("fixtures", [])
            for fixture in fixtures:
                fixture_lower = fixture.lower()
                for fixture_type, data in COST_DATABASE["fixtures"].items():
                    if fixture_type in fixture_lower:
                        room_cost["fixtures_cost"] += data["cost"]
            
            # Labor estimate (rough: $15-20 per sqft for general construction)
            room_cost["labor_cost"] = sqft * 15.0
            
            # Calculate room total
            room_cost["total"] = (
                room_cost["materials_cost"] + 
                room_cost["fixtures_cost"] + 
                room_cost["labor_cost"]
            )
            
            costs["rooms"].append(room_cost)
            costs["total_estimated_cost"] += room_cost["total"]
        
        # Add summary notes
        costs["notes"].append(
            f"Total area analyzed: {total_sqft:.0f} sq ft"
        )
        costs["notes"].append(
            "This is a rough estimate based on placeholder costs. "
            "Actual costs will vary based on location, materials quality, "
            "labor rates, and project complexity."
        )
        
        return costs


def main():
    """Main entry point for the script"""
    parser = argparse.ArgumentParser(
        description="Parse construction blueprints and estimate costs"
    )
    parser.add_argument(
        "blueprint",
        help="Path to blueprint image or PDF"
    )
    parser.add_argument(
        "-o", "--output",
        help="Output JSON file (default: stdout)"
    )
    parser.add_argument(
        "-k", "--api-key",
        help="Anthropic API key (default: from ANTHROPIC_API_KEY env var)"
    )
    parser.add_argument(
        "--no-costs",
        action="store_true",
        help="Skip cost estimation"
    )
    
    args = parser.parse_args()
    
    # Verify input file exists
    if not Path(args.blueprint).exists():
        print(f"Error: File not found: {args.blueprint}", file=sys.stderr)
        sys.exit(1)
    
    try:
        # Initialize parser
        bp_parser = BlueprintParser(api_key=args.api_key)
        
        # Parse blueprint
        parsed_data = bp_parser.parse_blueprint(args.blueprint)
        
        # Generate cost estimates
        if not args.no_costs and "error" not in parsed_data:
            costs = bp_parser.estimate_costs(parsed_data)
            parsed_data["cost_estimate"] = costs
        
        # Output results
        output_json = json.dumps(parsed_data, indent=2)
        
        if args.output:
            with open(args.output, 'w') as f:
                f.write(output_json)
            print(f"Results written to: {args.output}")
        else:
            print(output_json)
        
        # Return success
        sys.exit(0)
        
    except Exception as e:
        print(f"Fatal error: {e}", file=sys.stderr)
        import traceback
        traceback.print_exc()
        sys.exit(1)


if __name__ == "__main__":
    main()
