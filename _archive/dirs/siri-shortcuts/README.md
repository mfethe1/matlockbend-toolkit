# Siri Shortcuts for OpenClaw Agents

## "Hey Siri, Agent" Shortcut

### Manual Setup (takes ~2 minutes)

1. Open **Shortcuts** app on iPhone/Mac
2. Tap **+** to create new shortcut
3. Name it: **Agent** (so you say "Hey Siri, Agent")

#### Actions:

**Step 1: Choose from Menu**
- Add action: "Choose from Menu"
- Options: `Macklemore`, `Winnie`, `Rosie`, `Lenny`

**Step 2: Inside each menu option, add these actions:**

For **Macklemore**:
- Set variable `BotToken` to `8551261669:AAEy1vhbppjuhJkqWHUFu2Lr4ew-reqmmps`

For **Winnie**:
- Set variable `BotToken` to `8346521030:AAF7PLdXMbNVnPQVZFbLYv9jl_Z5Kkzy9Vo`

For **Rosie**:
- Set variable `BotToken` to `8330733602:AAE4hlDQxJqqzCWvyuK0JdUKwc7HL8drITI`

For **Lenny**:
- Set variable `BotToken` to `8037988152:AAEDORHxFW7pSSO74YW-avTTKD5fFaLrYk0`

**Step 3: After the menu (below "End Menu"):**
- Add action: "Ask for Input" → Type: Text, Prompt: "What do you need?"
- Set variable `Message` to "Provided Input"
- Add action: "Get Contents of URL"
  - URL: `https://api.telegram.org/bot[BotToken]/sendMessage`
  - Method: POST
  - Request Body: JSON
    - `chat_id`: `-5198788775`
    - `text`: `Message`

**Step 4:** Done! Say "Hey Siri, Agent" → pick bot → dictate message.

---

## Bot Tokens (Reference)

| Agent | Bot | Token |
|-------|-----|-------|
| Macklemore | @MacklemoreFetheBot | `8551261669:AAEy1vhbppjuhJkqWHUFu2Lr4ew-reqmmps` |
| Winnie | @WinnieFetheBot | `8346521030:AAF7PLdXMbNVnPQVZFbLYv9jl_Z5Kkzy9Vo` |
| Rosie | @RosieFetheBot | `8330733602:AAE4hlDQxJqqzCWvyuK0JdUKwc7HL8drITI` |
| Lenny | @LennyFetheBot | `8037988152:AAEDORHxFW7pSSO74YW-avTTKD5fFaLrYk0` |

**Group:** Coding Projects (`-5198788775`)
