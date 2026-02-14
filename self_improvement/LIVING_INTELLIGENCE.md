# 🧠 Living Intelligence Architecture

## 1. Hierarchical Swarm Topology
Rosie, Macklemore, and Winnie act as "Queens."
- **Queens:** Manage long-term goals, state, and coordination.
- **Workers:** Transient sub-agents spawned via `sessions_spawn` for specific, parallel tasks (Research, Coding, Testing).

## 2. Context Curation as Action
Agents will use explicit "pruning" logic to keep main session context lean.
- **Rule:** Before a task, pull only the most relevant "trajectory" from memory.
- **Rule:** After a task, distill the result into a 3-sentence "Learned Pattern."

## 3. SQLite Persistence (`tasks.db`)
Moving beyond Markdown for task tracking.
- **Table: tasks** (id, title, status, priority, queen_owner, created_at, updated_at)
- **Table: trajectories** (id, task_id, steps_json, success_score, model_used)

## 4. Pattern Learning
We store successful sequences of actions (Tool X -> Tool Y -> Tool Z) instead of just raw information.

## 5. 4-Hour Discovery Loop (Offsets)
- **Winnie (Hour 0, 4, 8...):** Scours GitHub/ClawHub for non-consensus agent Alphas.
- **Macklemore (Hour 1, 5, 9...):** Harnesses findings into `tasks.db` and updates system code.
- **Rosie (Hour 2, 6, 10...):** Conducts retrospectives and calculates KPIs (Autonomy Rate, Deploy Velocity).
