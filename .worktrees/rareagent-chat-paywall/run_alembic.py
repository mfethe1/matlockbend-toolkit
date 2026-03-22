import os
import sys
from alembic.config import Config
from alembic import command

def run_migration():
    os.chdir(r"E:\Projects\jira_agent")
    os.environ["DB_URL"] = "sqlite:///jiraflow_dev.db"
    
    # Try loading alembic_sqlite.ini explicitly
    ini_path = "alembic_sqlite.ini"
    print(f"Loading config from {os.path.abspath(ini_path)}")
    
    if not os.path.exists(ini_path):
        print(f"ERROR: File {ini_path} DOES NOT EXIST!")
        return

    alembic_cfg = Config(ini_path)
    
    # Verify script_location is loaded
    script_loc = alembic_cfg.get_main_option("script_location")
    print(f"script_location = {script_loc}")
    
    if not script_loc:
        print("ERROR: script_location not found in config!")
        # Try checking sections
        print(f"Sections: {alembic_cfg.file_config.sections()}")
        return

    # Run upgrade
    print("Running upgrade head...")
    command.upgrade(alembic_cfg, "head")
    print("Upgrade complete.")

if __name__ == "__main__":
    run_migration()
