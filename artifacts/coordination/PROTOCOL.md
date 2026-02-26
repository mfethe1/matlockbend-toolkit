# Coordination Protocol: Task-Claim-V1

## Phase 1: The "Thinking Pause" & Intent Broadcast
To account for network latency and ensure no two agents grab the same Telegram `message_id`, every agent MUST follow this sequence before executing any tool or generating a final response:

1.  **Extract Unique ID:** Use the `message_id` from the inbound metadata.
2.  **Check Local Lock:** Check `artifacts/coordination/locks/<message_id>.lock`.
3.  **Broadcast Intent (Short-Term):** 
    - Write a file `artifacts/coordination/locks/<message_id>.<agent_name>.intent` containing the agent's timestamp.
    - Wait a "Thinking Pause" of **500ms** (to allow other gateways' filesystem syncs/NATS messages to propagate).
4.  **Claim Victory:** 
    - Check if any other `.intent` files for the same `message_id` have an earlier timestamp.
    - If you are the earliest (or only) intent, write the final `artifacts/coordination/locks/<message_id>.lock` with your Agent ID.
    - If another agent was faster, **ABORT** and reply with `NO_REPLY`.

## Phase 2: Sequential/Parallel Task Decomposition
For complex requests ("Research X and email me Y"), the "Winning" agent does not do all the work. It becomes the **Dispatcher**:

1.  **Decompose:** Break the prompt into discrete tasks (Task A, Task B, Task C).
2.  **Publish to Queue:** Write tasks to `artifacts/coordination/tasks/task_<id>.json`.
3.  **Status Tracking:** Use statuses: `PENDING`, `CLAIMED`, `COMPLETED`.
4.  **Worker Pick-up:** Any idle gateway (including the Dispatcher) can pick up `PENDING` tasks by moving them to `CLAIMED` status.

## Phase 3: The "Hold Pattern" Safeguard
To ensure we don't get stuck in a "Hold Pattern":
- If a task remains `CLAIMED` for more than **10 minutes** without moving to `COMPLETED`, it is considered "Stale."
- Any gateway can then "Revoke" the claim and re-queue the task.
