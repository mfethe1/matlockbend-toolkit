import re

with open("yc_optimized.md", "r") as f:
    text = f.read()

variables = re.findall(r'\{\{(.*?)\}\}', text)
print("Variables found:", variables)

if "name" in variables and "company" in variables:
    print("Test Passed: Required variables found.")
else:
    print("Test Failed.")
