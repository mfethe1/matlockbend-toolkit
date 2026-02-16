import os
import re

EDRIVE_ROOT = next(
    (p for p in ("/Volumes/EDrive-1", "/Volumes/EDrive", os.path.expanduser("~/EDrive-mount"))
    if os.path.isdir(p)),
    "/Volumes/EDrive-1"
)
PROSPECTS_FILE = f"{EDRIVE_ROOT}/Projects/agent-coordination/outreach/JIRAFLOW_PROSPECTS.md"
DRAFTS_DIR = f"{EDRIVE_ROOT}/Projects/agent-coordination/outreach/drafts"

TEMPLATE = """Subject: Automating {COMPANY}'s Jira updates (from an Indy dev)

Hi {FIRST_NAME},

I'm a local developer here in Indy (Protelynx). I built JiraFlow, an AI agent that automates the link between Jira and your codebase.

{ANGLE}

It's already running in production. Since you're at {COMPANY}, I thought this might solve the "status update" overhead your teams face.

Would you be open to trying it out on a pilot project? I can get you set up in 5 minutes.

Best,

Michael Fethe
Founder, Protelynx (Indianapolis)
https://issueflow-ai.pages.dev
"""

def main():
    if not os.path.exists(PROSPECTS_FILE):
        print(f"File not found: {PROSPECTS_FILE}")
        return

    os.makedirs(DRAFTS_DIR, exist_ok=True)
    
    with open(PROSPECTS_FILE, "r") as f:
        content = f.read()

    # Split by "## " to get sections
    sections = content.split("## ")[1:]
    
    for section in sections:
        lines = section.split("\n")
        title_line = lines[0]
        
        # Parse Company Name
        # e.g. "1. Geneca (Indianapolis)" -> Geneca
        match = re.search(r"\d+\.\s+([^(]+)", title_line)
        if not match:
            continue
        company = match.group(1).strip()
        
        # Parse Contact
        contact_line = next((l for l in lines if "- **Contact:**" in l), None)
        if not contact_line:
            continue
            
        # Parse Angle
        angle_line = next((l for l in lines if "- **Outreach Angle:**" in l), None)
        angle = "It automates Jira updates so devs can focus on code."
        if angle_line:
            angle = angle_line.split("Angle:**")[1].strip().strip('"')

        # Parse Name and Email
        # Contact: Joel Basgall (CEO/Founder) - `joel.basgall@geneca.com`
        contact_text = contact_line.split("**Contact:**")[1].strip()
        name_part = contact_text.split("(")[0].strip()
        first_name = name_part.split(" ")[0]
        
        email = "Unknown"
        email_match = re.search(r"`([^`]+)`", contact_text)
        if email_match:
            email = email_match.group(1)

        # Generate Draft
        body = TEMPLATE.format(
            COMPANY=company,
            FIRST_NAME=first_name,
            ANGLE=angle
        )
        
        filename = f"draft_{company.replace(' ', '_')}_{first_name}.txt"
        filepath = os.path.join(DRAFTS_DIR, filename)
        
        with open(filepath, "w") as f:
            f.write(f"To: {email}\n")
            f.write(body)
            
        print(f"Generated draft for {company}: {filepath}")

if __name__ == "__main__":
    main()
