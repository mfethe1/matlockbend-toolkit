# OpenClaw Digest — 2026-02-28
**Local:** 2026.2.26 | **Latest:** 89669a33b

## ✨ Features
- **89669a33b** (kcinzgg): add replyInThread configuration for message replies (openclaw#27325) thanks @kcinzgg
- **36d69d05e** (拐爷&&老拐瘦): support sender/topic-scoped group session routing (openclaw#17798) thanks @yfge
- **56fa05838** (XuHao): support Docx table create/write + image/file upload actions in feishu_doc (#20304)
- **6675aacb5** (Rishabh Jain): Custom OpenAI BaseURL & Dimensions Support (#17874)
- **84a88b2ac** (Daniel Reis): add German (de) locale (#28495)
- **54eaf1732** (Ayaan Zaidi): add node canvas capability refresh flow
- **0896bb09b** (Ayaan Zaidi): wire runtime canvas capability refresh
- **29f5da5b2** (Ayaan Zaidi): expose device diagnostics and notification actions
- **d0ec3de58** (Ayaan Zaidi): implement device diagnostics and notification actions
- **e99b323a6** (Ayaan Zaidi): add device diagnostics and notification action commands
## 🐛 Fixes
- **50aa6a43e** (Vincent Koc): preserve reasoning in provider fallback resolution (#29285)
- **ed51796d9** (Vincent Koc): accept url alias for open and navigate (#29260)
- **e16d051d9** (Sid): label Codex weekly usage window as "Week" instead of "Day" (#26267)
- **f16ecd1da** (Vincent Koc): unify context window handling across discovery, merge, and OpenAI-compat transport (#29205)
- **70a4f25ab** (fuller-stack-dev): remove post-compaction audit injection message (#28507)
- **32ee2f010** (Madoka): break infinite typing-indicator retry loop on rate-limit / quota errors (openclaw#28494) thanks @guoqunabc
- **0e755ad99** (Glucksberg): use msg_type "audio" for opus files instead of "media" (openclaw#28269) thanks @Glucksberg
- **60ef92305** (Glucksberg): cache probeFeishu() results with 10-min TTL to reduce API calls (openclaw#28907) thanks @Glucksberg
- **172583972** (大猫子): honor tools.fs.workspaceOnly=false for host write/edit (#28822)
- **ad804b035** (OfflynAI): propagate mediaLocalRoots for local file sends (#27884) (openclaw#27928) thanks @joelnishanth
