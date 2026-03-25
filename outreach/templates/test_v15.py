import re
with open("../improved_template_v15_issueflow.md", "r") as f:
    content = f.read()
variables = re.findall(r'\{\{(.*?)\}\}', content)
print(f"Variables found: {variables}")
if 'company_name' in variables and 'first_name' in variables:
    print("Test Passed: Required variables found.")
else:
    print("Test Failed.")
