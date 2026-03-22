@echo off
cd /d E:\Projects\jira_agent
call .venv\Scripts\activate.bat
python -m uvicorn jiraflow.api.app:create_app --factory --host 0.0.0.0 --port 8000
