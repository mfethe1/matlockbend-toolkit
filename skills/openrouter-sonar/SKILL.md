# OpenRouter Sonar (Perplexity) Skill

Use this skill to perform deep, high-quality web research and synthesis using Perplexity's Sonar models via OpenRouter. This is superior to standard `web_search` for complex queries, industry research, or state-of-the-art system design because it does the reading, synthesizing, and formatting for you.

## Setup

Requires an OpenRouter API key stored in the agent secrets directory:
`echo "sk-or-v1-..." > ~/.openclaw/secrets/openrouter_api_key`

## Usage

Use the `exec` tool to run the python wrapper.

### Standard Deep Search (Default: sonar-pro)
Good for high-quality, synthesized web research.

```bash
python3 /Users/mfethe/openclaw-shared/workspace/tools/openrouter_sonar.py "What are the current best practices for multi-agent shared memory architecture in 2026?"
```

### Deep Reasoning Search (sonar-reasoning)
Good for complex problem solving that requires deep web research and step-by-step logic.

```bash
python3 /Users/mfethe/openclaw-shared/workspace/tools/openrouter_sonar.py "Compare and contrast NATS JetStream vs Apache Kafka for low-latency agent event buses. Recommend one for a Node.js/Python stack." "perplexity/sonar-reasoning"
```

## Best Practices
- **Do not use for trivial searches** (e.g., "what time is it in London" or "python string split"). Use `web_search` or standard LLM knowledge for that.
- **Use for complex synthesis** (e.g., "Find the top 3 open source React components for a generative UI chat interface and summarize their pros/cons").
- **Self-Improvement Loops**: Rosie and Macklemore should use this during their hourly IMPROVE phases to fetch state-of-the-art patterns before implementing changes.
