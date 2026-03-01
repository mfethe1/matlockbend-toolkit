# Research Note: Generative UI for IssueFlow Onboarding

**Date:** 2026-02-28
**Topic:** Static Generative UI (GenUI) Patterns for 2026
**Source:** CopilotKit / UX Tigers 2026 Predictions

## Concept
Move away from hard-coded wizards. Use "Static Generative UI" where the agent selects pre-built UI components to show based on user intent/context, rather than just text.

## Application for IssueFlow
- **Dynamic Onboarding:** Instead of a fixed 5-step wizard, the onboarding agent decides which component to show next (e.g., "Import from Jira" component vs. "Create First Issue" component) based on the user's initial goal statement.
- **Error Recovery:** If an import fails, dynamically render a "Retry with specific parameters" component or a "Manual Entry" form, rather than a generic error.

## Action Item
- Prototype a simple `OnboardingOrchestrator` component in IssueFlow that takes an "intent" prop and renders one of 5 pre-built components (Import, Create, Invite, Configure, Tour).
- Use an LLM call to classify user input into one of these intents.
