# OpenClaw Digest — 2026-02-27
**Local:** 2026.2.26 | **Latest:** de77497ea

## ✨ Features
- **6675aacb5** (Rishabh Jain): Custom OpenAI BaseURL & Dimensions Support (#17874)
- **84a88b2ac** (Daniel Reis): add German (de) locale (#28495)
- **54eaf1732** (Ayaan Zaidi): add node canvas capability refresh flow
- **0896bb09b** (Ayaan Zaidi): wire runtime canvas capability refresh
- **29f5da5b2** (Ayaan Zaidi): expose device diagnostics and notification actions
- **d0ec3de58** (Ayaan Zaidi): implement device diagnostics and notification actions
- **e99b323a6** (Ayaan Zaidi): add device diagnostics and notification action commands
- **01f1d355a** (Ayaan Zaidi): add device status and info actions
- **1f7b3c613** (Ayaan Zaidi): add camera list and device selection

## 🐛 Fixes
- **4aa2dc685** (Peter Steinberger): land #29078 from @cathrynlavery with restart fallback
- **db67492a0** (Cathryn Lavery): actively kickstart launchd on supervised gateway restart
- **ee2eaddeb** (Sid): increase verification timeout and reduce max_tokens for custom provider probes (#27380)
- **8bc80fad4** (Peter Steinberger): land #29032 /agentstatus alias from @maloqab
- **186761173** (Rodrigo Uroz): readonly sync recovery (openclaw#25799) thanks @rodrigouroz
- **8da3a9a92** (Peter Steinberger): auto-enable OpenAI Responses server-side compaction (#16930, #22441, #25088)
- **6b317b1f1** (wangchunyue): normalize whitespace-padded tool call names before dispatch (#27094)
- **aae90cb03** (Ayaan Zaidi): include replied media files in reply context (#28488)
- **0fb7add7d** (Ayaan Zaidi): document canvas capability refresh params fix (#28413) (thanks @obviyus)
- **3a3503551** (Ayaan Zaidi): send object params for canvas capability refresh
