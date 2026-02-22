# Gateway Task Fabric (memU-backed)

## Goal
One place where Mike can message **one gateway** and have requests become tracked tasks visible across all gateways/agents.

## Core Requirements
1. Ingest inbound user messages into a shared request log.
2. Convert requests into canonical tasks in memU.
3. Let gateways/agents claim tasks with leases (avoid double work).
4. Track lifecycle: `new -> triaged -> claimed -> in_progress -> blocked -> review -> done`.
5. Support amendments: append notes, split tasks, supersede tasks.
6. Provide an auditable timeline (who changed what, when, why).

## Data Model (memU)
### `request`
- `request_id` (uuid)
- `source_channel`
- `source_chat_id`
- `source_message_id`
- `sender_id`
- `text`
- `created_at`

### `task`
- `task_id` (uuid)
- `request_id` (nullable)
- `title`
- `description`
- `status`
- `priority` (`p0..p3`)
- `owner_agent` (nullable)
- `owner_gateway` (nullable)
- `lease_expires_at` (nullable)
- `created_at`, `updated_at`, `closed_at` (nullable)

### `task_event`
- `event_id`
- `task_id`
- `actor`
- `type` (`created|claimed|updated|comment|blocked|unblocked|done|superseded|reopened`)
- `payload_json`
- `created_at`

## API Surface (JiraFlow backend)
- `POST /api/v1/memu/requests/ingest`
- `POST /api/v1/memu/tasks`
- `GET /api/v1/memu/tasks?status=&owner=&gateway=`
- `POST /api/v1/memu/tasks/:id/claim`
- `POST /api/v1/memu/tasks/:id/heartbeat` (lease extension)
- `POST /api/v1/memu/tasks/:id/events`
- `POST /api/v1/memu/tasks/:id/amend`
- `POST /api/v1/memu/tasks/:id/complete`

## Gateway Flow
1. Message received on any gateway.
2. Ingest request event.
3. Triage agent creates/updates tasks.
4. Worker agents poll open tasks with lease-safe claim.
5. Agents emit task events as progress updates.
6. Dashboard/command returns current status and audit trail.

## Commands for Mike
- `/rq new <text>` -> create tracked request
- `/rq status` -> summary board
- `/rq show <task_id>` -> full timeline
- `/rq amend <task_id> <note>` -> append/adjust scope
- `/rq done <task_id>` -> close with outcome

## Tonight MVP (Phase 1)
- Request ingest + task create
- Lease-safe claim endpoint
- Status listing endpoint
- Event append endpoint
- Telegram command handlers for `/rq new`, `/rq status`, `/rq amend`, `/rq done`

## Phase 2
- Automatic task extraction from freeform user messages
- Multi-gateway relay notifications
- Task SLA reminders and stale task escalations
- Web dashboard with swimlanes + audit diff

## Safety/Consistency
- Idempotency key on every write.
- Optimistic concurrency (`version` field).
- No hard deletes (auditability).
- Role checks for task mutation actions.
