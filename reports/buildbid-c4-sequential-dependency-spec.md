# BuildBid C4 — Sequential Dependency Scheduler Spec
**Author:** Rosie (Analyst)  
**Date:** 2026-03-22  
**Task:** BACKLOG C4 — Sequential dependency job graph (predecessor/successor)  
**Owner:** Rosie (spec) → DEV-1 (implementation)  
**Status:** SPEC READY — unblocks implementation

---

## Problem

BuildBid jobs currently have no dependency model. All tasks/phases are treated as parallel, independent work items. In construction reality, work is strictly sequenced:

- Framing must complete before electrical rough-in
- Electrical rough-in must pass inspection before drywall
- Drywall must cure before painting

Without dependency enforcement, the platform cannot:
- Generate realistic schedules or Gantt views
- Block cost accrual on tasks that can't physically start
- Detect cascade delays when a predecessor slips
- Satisfy GC requirements for phased-payment milestones

**Competitive gap:** JobTread and SynkedUp both offer predecessor/successor linking at the line-item or phase level. BuildBid has nothing.

---

## Data Model

### New: `task_dependencies` Table

```sql
CREATE TABLE task_dependencies (
  id            UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  project_id    UUID NOT NULL REFERENCES projects(id) ON DELETE CASCADE,
  predecessor_task_id UUID NOT NULL REFERENCES project_tasks(id) ON DELETE CASCADE,
  successor_task_id   UUID NOT NULL REFERENCES project_tasks(id) ON DELETE CASCADE,
  dependency_type     TEXT NOT NULL DEFAULT 'finish_to_start',
  lag_days            INTEGER NOT NULL DEFAULT 0,
  created_at    TIMESTAMPTZ DEFAULT NOW(),
  created_by    UUID REFERENCES users(id),
  UNIQUE(predecessor_task_id, successor_task_id),
  CHECK (predecessor_task_id != successor_task_id)
);

CREATE INDEX idx_task_dep_project ON task_dependencies(project_id);
CREATE INDEX idx_task_dep_successor ON task_dependencies(successor_task_id);
```

### Dependency Types (MVP)
| Type | Meaning | Example |
|------|---------|---------|
| `finish_to_start` | B cannot start until A is complete | Framing → Electrical |
| `start_to_start` | B cannot start until A starts | Foundation pour → Curing |
| `finish_to_finish` | B cannot finish until A finishes | Punch list → Closeout |

`finish_to_start` covers ~90% of construction use cases. Ship all three, but default to `finish_to_start`.

### Extended `project_tasks` Fields
```sql
ALTER TABLE project_tasks ADD COLUMN IF NOT EXISTS
  computed_earliest_start DATE,
  computed_latest_start   DATE,
  is_on_critical_path     BOOLEAN DEFAULT FALSE;
```

---

## API Endpoints

### POST `/api/v1/projects/:projectId/dependencies`
Create a dependency link.
```json
{
  "predecessor_task_id": "uuid",
  "successor_task_id": "uuid",
  "dependency_type": "finish_to_start",
  "lag_days": 0
}
```
**Validation:** Must reject if adding the link would create a cycle (DAG cycle detection via DFS before insert).

### DELETE `/api/v1/projects/:projectId/dependencies/:depId`
Remove a dependency link.

### GET `/api/v1/projects/:projectId/schedule`
Returns topologically sorted tasks with computed dates.
```json
{
  "tasks": [
    {
      "id": "uuid",
      "name": "Framing",
      "computed_earliest_start": "2026-04-01",
      "computed_latest_start": "2026-04-01",
      "is_on_critical_path": true,
      "dependencies": ["uuid-predecessor"]
    }
  ],
  "critical_path_duration_days": 42
}
```

---

## Scheduling Algorithm

### Critical Path Method (CPM) — Server-Side

**Forward Pass** (earliest start/finish):
```
for each task in topological order:
  earliest_start[task] = max(
    project.start_date,
    max(earliest_finish[pred] + lag_days for pred in predecessors(task))
  )
  earliest_finish[task] = earliest_start[task] + task.duration_days
```

**Backward Pass** (latest start/finish, float):
```
for each task in reverse topological order:
  latest_finish[task] = min(
    project.deadline,
    min(latest_start[succ] - lag_days for succ in successors(task))
  )
  latest_start[task] = latest_finish[task] - task.duration_days
  float[task] = latest_start[task] - earliest_start[task]
  is_critical[task] = (float[task] == 0)
```

**Implementation:** Pure TypeScript, no external scheduler library. Runs at schedule-fetch time (or on task/dependency mutation, cached per project with 30s TTL).

### Cycle Detection (Pre-Insert)
```typescript
function hasCycle(graph: Map<string, string[]>, start: string, target: string): boolean {
  const visited = new Set<string>();
  const stack = [target];
  while (stack.length) {
    const node = stack.pop()!;
    if (node === start) return true;
    if (!visited.has(node)) {
      visited.add(node);
      (graph.get(node) || []).forEach(n => stack.push(n));
    }
  }
  return false;
}
```
Run before every `POST /dependencies`. Return `409 Conflict` with message `"Dependency would create a cycle"` if detected.

---

## UI Requirements

### Dependency Graph View (New Tab on Project Detail)
- Simple horizontal Gantt-style layout (not D3 — use plain SVG or a lightweight lib like `react-flow` already in repo)
- Tasks rendered as bars; dependency arrows connect predecessor end → successor start
- Critical path bars highlighted in red/amber
- Click a task → side panel shows "Blocked by" and "Blocks" lists

### Task Edit Drawer (Existing Component — Extend)
- Add "Dependencies" section: multi-select predecessor tasks from same project
- Show computed `earliest_start` date (read-only, calculated)
- Show warning banner if task has no start date and is blocked by an incomplete predecessor

### Task Status Auto-Blocking
- If predecessor task status = `in_progress` or `todo`, successor's start CTA is disabled with tooltip: "Waiting on: [Task Name]"
- When predecessor moves to `complete`, successor becomes actionable — send in-app notification to assignee

---

## Error States & Edge Cases

| Scenario | Handling |
|----------|----------|
| Cycle detection | 409 + human-readable message |
| Predecessor deleted | CASCADE delete dependency; successor becomes unblocked |
| Lag days > project duration | Warn on save, do not block |
| No predecessors | Task is a "root" — starts at project start date |
| Circular via indirect chain | DFS catches transitive cycles |
| Duration = 0 | Treat as milestone; point on timeline, no bar |

---

## Out of Scope (v1)

- Gantt export to PDF/MS Project — defer
- Resource-leveling (avoiding over-allocation) — defer
- Lag in hours (days only for MVP)
- Inter-project dependencies — defer

---

## Implementation Sequence

| Step | Owner | Est |
|------|-------|-----|
| 1. Migration: `task_dependencies` table + indexes | DEV-1 | 1h |
| 2. DAG cycle detection util + unit tests | DEV-1 | 2h |
| 3. POST/DELETE dependency endpoints | DEV-1 | 2h |
| 4. CPM scheduler + GET /schedule endpoint | DEV-1 | 3h |
| 5. Extend task edit drawer (predecessor picker) | DEV-1 | 2h |
| 6. Dependency graph/Gantt view (new tab) | DEV-1 | 4h |
| 7. Status auto-blocking logic + notifications | DEV-1 | 2h |
| 8. QA + regression (Lenny) | QA-1 | 3h |
| **Total** | | **~19h** |

---

## Acceptance Criteria

- [ ] Can create A→B dependency; B's earliest start is computed as A's end + lag
- [ ] Cycle creation is rejected with 409
- [ ] Deleting predecessor auto-cleans dependency row
- [ ] Critical path tasks are flagged; float=0 tasks highlighted in UI
- [ ] Blocking CTA enforced in UI when predecessor is incomplete
- [ ] All new code passes TypeScript strict + existing test suite

---

## Notes

- C4 and C3 (pricing mode engine) are independent — can develop in parallel
- C4 is a P1 but prerequisite for the "project timeline" milestone GCs care about
- JobTread's dependency UI is their #2 retention feature after job costing — prioritize UX clarity

**NEXT:** Rosie hands off to DEV-1 (feature-dev-developer) for implementation. Lenny owns QA gate.
