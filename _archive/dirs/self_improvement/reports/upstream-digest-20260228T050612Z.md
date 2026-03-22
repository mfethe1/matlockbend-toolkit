# OpenClaw Digest — 2026-02-28
**Local:** 2026.2.26 | **Latest:** 27882dc73

## ✨ Features
- **27882dc73** (BigUncle): add quota optimization flags (openclaw#10513) thanks @BigUncle
- **d9230b13a** (Yihao): skip reply-to in DM conversations (#13211)
- **943dce37b** (Ayaan Zaidi): wire new device capabilities into runtime
- **b9e474deb** (Ayaan Zaidi): add motion activity and pedometer handlers
- **f75385981** (Ayaan Zaidi): add calendar capability handlers
- **81ebe7de4** (Ayaan Zaidi): add contacts capability handlers
- **c8ad22977** (Ayaan Zaidi): add photos latest handler
- **f637cbd24** (Ayaan Zaidi): add system notification handler
- **107be4e90** (Haitian): add global groupSenderAllowFrom for sender-level group access control (openclaw#29174) thanks @1MoreBuild
- **f53ef73a2** (tsu-builds): add support for merge_forward message parsing (openclaw#28707) thanks @tsu-builds
## 🐛 Fixes
- **f29c642c1** (Ayaan Zaidi): enforce lane floor for calver appcast entries
- **10f1be107** (Clawborn): replace console.log with runtime log for typing indicator errors (openclaw#18841) thanks @Clawborn
- **b28344eac** (青雲): insert document blocks sequentially to preserve order (#26022) (openclaw#26172) thanks @echoVic
- **83698bf13** (Ayaan Zaidi): derive canonical APP_BUILD after deps install
- **af9edc98e** (Ayaan Zaidi): unify sparkle build policy and defaults
- **e4cb6a88b** (傅洋): handle message_type "media" for video downloads (openclaw#25502) thanks @4ier
- **6a8d83b6d** (neverland): Remove incorrect oc_ prefix assumption in resolveFeishuSession (#10407)
- **079bc2461** (Ayaan Zaidi): add changelog entry for android capability parity (#29398)
- **1bc9da8f9** (Ayaan Zaidi): stabilize motion sampling and gate pedometer command
- **aef535510** (Tak Hoffman): add reactionNotifications mode gating (openclaw#29388) thanks @Takhoffman
