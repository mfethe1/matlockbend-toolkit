import os

file_path = r"E:\Projects\jira_agent\alembic\versions\965c874cf8d0_initial_schema.py"

with open(file_path, "r", encoding="utf-8") as f:
    content = f.read()

# Replace ticket constraint
old_ticket_constraint = """    op.create_check_constraint(
        "ck_tickets_triage_score_range",
        "tickets",
        "triage_score IS NULL OR (triage_score >= 0 AND triage_score <= 100)",
    )"""

new_ticket_constraint = """    if op.get_bind().dialect.name != "sqlite":
        op.create_check_constraint(
            "ck_tickets_triage_score_range",
            "tickets",
            "triage_score IS NULL OR (triage_score >= 0 AND triage_score <= 100)",
        )"""

content = content.replace(old_ticket_constraint, new_ticket_constraint)

# Replace agent_tasks constraints
old_agent_constraints = """    op.create_check_constraint(
        "ck_agent_tasks_progress_range",
        "agent_tasks",
        "progress >= 0.0 AND progress <= 1.0",
    )
    op.create_check_constraint(
        "ck_agent_tasks_retry_count",
        "agent_tasks",
        "retry_count >= 0 AND retry_count <= max_retries",
    )"""

new_agent_constraints = """    if op.get_bind().dialect.name != "sqlite":
        op.create_check_constraint(
            "ck_agent_tasks_progress_range",
            "agent_tasks",
            "progress >= 0.0 AND progress <= 1.0",
        )
        op.create_check_constraint(
            "ck_agent_tasks_retry_count",
            "agent_tasks",
            "retry_count >= 0 AND retry_count <= max_retries",
        )"""

content = content.replace(old_agent_constraints, new_agent_constraints)

with open(file_path, "w", encoding="utf-8") as f:
    f.write(content)

print("Wrapped check constraints with sqlite check")
