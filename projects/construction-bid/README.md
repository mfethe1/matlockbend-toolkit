# BidCraft Blueprint Parser POC

A proof-of-concept blueprint parser for construction cost estimation using Claude Vision API.

## Quick Start

### Setup
```bash
cd /home/michael-fethe/.openclaw/workspace/projects/construction-bid
source .venv/bin/activate
```

### Test with Mock Data (No API Key Required)
```bash
python test_parser.py
```

### Parse Real Blueprints (Requires API Key)
```bash
# Set your Anthropic API key
export ANTHROPIC_API_KEY="your-key-here"

# Parse a blueprint
python blueprint_parser.py samples/mock_blueprint.png -o result.json
```

## Features

- 🔍 **Automated Blueprint Analysis** - Uses Claude Vision to extract room dimensions, materials, and fixtures
- 💰 **Cost Estimation** - Generates room-by-room cost breakdowns
- 📊 **Structured Output** - Clean JSON format for integration
- 🖼️ **Multiple Formats** - Supports PNG, JPEG, GIF, WebP (PDF ready)

## Project Structure

```
construction-bid/
├── blueprint_parser.py       # Main parser script
├── test_parser.py           # Mock testing framework
├── RESULTS.md               # Detailed POC results & analysis
├── README.md                # This file
├── samples/                 # Sample blueprints
│   ├── mock_blueprint.png
│   ├── floor_plan_1.jpg
│   ├── sample4.png
│   └── results/             # Parsed results
└── .venv/                   # Python virtual environment
```

## API Key Setup

The parser needs an Anthropic API key. Set it via:

1. **Environment variable:**
   ```bash
   export ANTHROPIC_API_KEY="your-key-here"
   ```

2. **Command line:**
   ```bash
   python blueprint_parser.py blueprint.png -k "your-key-here"
   ```

## Output Example

```json
{
  "blueprint_type": "residential",
  "rooms": [
    {
      "name": "Living Room",
      "dimensions": {"length": "20 ft", "width": "15 ft"},
      "square_footage": "300",
      "materials": ["drywall", "wood flooring"],
      "fixtures": ["2 windows", "1 door"]
    }
  ],
  "cost_estimate": {
    "total_estimated_cost": 21450.0,
    "rooms": [...]
  }
}
```

## Status

✅ **POC Complete** - Architecture built and tested with mock data  
⚠️ **Blocked** - Needs Anthropic API key for real blueprint testing

See [RESULTS.md](RESULTS.md) for detailed analysis and next steps.

## Dependencies

- Python 3.8+
- anthropic==0.79.0
- pillow
- PyPDF2
- pdf2image

All installed in `.venv`

## Next Steps

1. Obtain Anthropic API key
2. Test with real construction blueprints
3. Validate extraction accuracy
4. Enhance cost database with real pricing

---

**Built for BidCraft Construction Estimation Project**
