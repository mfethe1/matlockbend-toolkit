#!/usr/bin/env python3
"""
Migrate Pydantic V1 @validator to V2 @field_validator in truth_dashboard_routes.py
"""
import re

# Path on Windows machine
file_path = r"E:\Projects\Options_probability\src\api\truth_dashboard_routes.py"

# Read file
with open(file_path, 'r', encoding='utf-8') as f:
    content = f.read()

# Replace import
content = content.replace(
    'from pydantic import BaseModel, Field, validator',
    'from pydantic import BaseModel, Field, field_validator'
)

# Replace @validator with @field_validator
content = content.replace("@validator('model_name')", "@field_validator('model_name')")
content = content.replace("@validator('predicted_direction')", "@field_validator('predicted_direction')")
content = content.replace("@validator('symbol')", "@field_validator('symbol')")

# Update function signatures (add @classmethod and change v to value with type hints)
# Pattern: def validate_xxx(cls, v):
content = re.sub(
    r'(\s+)def validate_model_name\(cls, v\):',
    r'\1@classmethod\n\1def validate_model_name(cls, value: str) -> str:',
    content
)
content = re.sub(
    r'(\s+)def validate_direction\(cls, v\):',
    r'\1@classmethod\n\1def validate_direction(cls, value: str) -> str:',
    content
)
content = re.sub(
    r'(\s+)def validate_symbol\(cls, v\):',
    r'\1@classmethod\n\1def validate_symbol(cls, value: str) -> str:',
    content
)

# Replace all occurrences of 'v.' with 'value.' in validator functions
# This is a bit crude but should work for these simple validators
content = content.replace('if v.lower()', 'if value.lower()')
content = content.replace('return v.lower()', 'return value.lower()')
content = content.replace('return v.upper()', 'return value.upper()')
content = content.replace("(r'^[A-Z0-9\\.\\-]{1,10}$', v.upper())", "(r'^[A-Z0-9\\.\\-]{1,10}$', value.upper())")

# Write back
with open(file_path, 'w', encoding='utf-8') as f:
    f.write(content)

print("✅ Pydantic V2 migration complete!")
print("Changed:")
print("  - validator → field_validator import")
print("  - @validator decorators → @field_validator")
print("  - Added @classmethod decorators")
print("  - Function params: (cls, v) → (cls, value: str) -> str")
print("  - Variable references: v → value")
