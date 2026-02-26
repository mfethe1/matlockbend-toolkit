#!/usr/bin/env python3
import json
from pathlib import Path

CFG = Path('/Users/mfethe/.openclaw/openclaw.json')
VALID = {
    'openai-codex/gpt-5.3-codex',
    'openai-codex/gpt-5.3-codex-spark',
    'google-antigravity/gemini-3.1-pro',
    'google-gemini-cli/gemini-3.1-pro-preview',
    'anthropic/claude-opus-4-6',
    'anthropic/claude-sonnet-4-6',
}
REMAP = {
    'google-antigravity/gemini-3.1-pro-preview': 'google-antigravity/gemini-3.1-pro',
    'google-antigravity/gemini-3-pro-high': 'google-antigravity/gemini-3.1-pro',
    'google-antigravity/gemini-3-pro-low': 'google-antigravity/gemini-3.1-pro',
    'google-gemini-cli/gemini-3-pro-preview': 'google-gemini-cli/gemini-3.1-pro-preview',
}

cfg = json.loads(CFG.read_text())
defaults = cfg.get('agents', {}).get('defaults', {})
model = defaults.get('model', {})
models = defaults.get('models', {})

new_fallbacks, seen = [], set()
for m in model.get('fallbacks', []):
    mm = REMAP.get(m, m)
    if mm in VALID and mm not in seen:
        seen.add(mm)
        new_fallbacks.append(mm)

model['fallbacks'] = new_fallbacks
for old, new in REMAP.items():
    if old in models:
        models.pop(old, None)
        models.setdefault(new, {})
for key in list(models.keys()):
    if key not in VALID:
        models.pop(key, None)
for v in VALID:
    if v != 'openai-codex/gpt-5.3-codex':
        models.setdefault(v, {})

CFG.write_text(json.dumps(cfg, indent=2) + '\n')
print('normalized', len(new_fallbacks), 'fallbacks')
