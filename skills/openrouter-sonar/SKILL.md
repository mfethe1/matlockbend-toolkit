# OpenRouter Sonar (Perplexity) Skill

Use this skill to perform deep, high-quality web research and synthesis using Perplexity's Sonar models via OpenRouter. This is superior to standard `web_search` for complex queries, industry research, or state-of-the-art system design because it does the reading, synthesizing, and formatting for you.

## Setup

Requires an OpenRouter API key stored in the agent secrets directory:
`echo "sk-or-v1-..." > ~/.openclaw/secrets/openrouter_api_key`

## Usage

Use the `exec` tool to run the python wrapper. The wrapper uses standard CLI flags to let you pick the right model for the job based on cost and depth.

### Models & Flags

| Flag | Model | Best For | Cost |
| ---- | ----- | -------- | ---- |
| (none) | `perplexity/sonar` | Plain web search — quick facts, lookups | $1/M |
| `--reasoning` | `perplexity/sonar-reasoning-pro` | Coding + examples — Chain-of-Thought + search, returns working code | $2/M in, $8/M out |
| `--pro` | `perplexity/sonar-pro` | In-between — detailed research with citations | $3/M in, $15/M out |
| `--pro-search` | `perplexity/sonar-pro-search` | Agentic multi-step — autonomous search + reasoning chains | $3/M in, $15/M out |
| `--deep` | `perplexity/sonar-deep-research` | Deep research — multi-step synthesis across many sources | $2/M in, $8/M out |

### Examples

**Default (Quick Fact Check - $1/M):**
```bash
python3 /Users/mfethe/openclaw-shared/workspace/tools/openrouter_sonar.py "Current price of Bitcoin"
```

**Deep Research (--deep):**
```bash
python3 /Users/mfethe/openclaw-shared/workspace/tools/openrouter_sonar.py --deep "What are the current best practices for multi-agent shared memory architecture in 2026?"
```

**Coding & Examples (--reasoning):**
```bash
python3 /Users/mfethe/openclaw-shared/workspace/tools/openrouter_sonar.py --reasoning "Write a robust Next.js 15 middleware for Supabase SSR auth"
```

## Best Practices
- **Do not use for trivial searches** (e.g., "what time is it in London" or "python string split") without the default model.
- **Self-Improvement Loops**: Rosie and Macklemore should use this during their hourly IMPROVE phases to fetch state-of-the-art patterns before implementing changes. Use `--pro` or `--deep` depending on the complexity of the research.