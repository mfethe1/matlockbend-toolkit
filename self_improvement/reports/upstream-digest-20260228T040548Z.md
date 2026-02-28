# OpenClaw Digest — 2026-02-28
**Local:** 2026.2.26 | **Latest:** 079bc2461

## ✨ Features
- **943dce37b** (Ayaan Zaidi): wire new device capabilities into runtime
- **b9e474deb** (Ayaan Zaidi): add motion activity and pedometer handlers
- **f75385981** (Ayaan Zaidi): add calendar capability handlers
- **81ebe7de4** (Ayaan Zaidi): add contacts capability handlers
- **c8ad22977** (Ayaan Zaidi): add photos latest handler
- **f637cbd24** (Ayaan Zaidi): add system notification handler
- **107be4e90** (Haitian): add global groupSenderAllowFrom for sender-level group access control (openclaw#29174) thanks @1MoreBuild
- **f53ef73a2** (tsu-builds): add support for merge_forward message parsing (openclaw#28707) thanks @tsu-builds
- **8241145ad** (Lin Z): add reaction event support (created/deleted) (openclaw#16716) thanks @schumilin
- **89669a33b** (kcinzgg): add replyInThread configuration for message replies (openclaw#27325) thanks @kcinzgg
## 🐛 Fixes
- **079bc2461** (Ayaan Zaidi): add changelog entry for android capability parity (#29398)
- **1bc9da8f9** (Ayaan Zaidi): stabilize motion sampling and gate pedometer command
- **aef535510** (Tak Hoffman): add reactionNotifications mode gating (openclaw#29388) thanks @Takhoffman
- **0e4c24ebe** (TIHU): auto-convert local image path text to image message in outbound (openclaw#29264) thanks @paceyw
- **2bef2910f** (Ayaan Zaidi): preserve whitespace in telegram html retry chunking
- **69c39368e** (Ayaan Zaidi): enforce telegram shared outbound chunking
- **4221b5f80** (Sid): pass rootId to streaming card in Feishu topic groups (openclaw#28346) thanks @Sid-Qin
- **da00ead65** (Shawn): parse code blocks and share_chat messages (openclaw#28591) thanks @kevinWangSheng
- **50aa6a43e** (Vincent Koc): preserve reasoning in provider fallback resolution (#29285)
- **ed51796d9** (Vincent Koc): accept url alias for open and navigate (#29260)
