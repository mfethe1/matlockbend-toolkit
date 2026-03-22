# Frontend Testing Notes

## Status Overview
- **Backend**: Running on `http://localhost:8000` (Healthy)
- **Frontend**: Running on `http://localhost:3000` (Next.js Dev Mode)

## Identified Issues
| Feature | Issue | Severity | Status |
|---------|-------|----------|--------|
| App Startup | `experimental.serverActions` is deprecated in `next.config.js` | Low | Pending |
| Authentication | API Schema Mismatch: Frontend expects flat `access_token`, Backend sends nested `tokens` object. | High | Pending |
| Registration | Explicit redirect to `/login` after success (per design, but confusing for UX). | Low | Pending |
| Login | Sign-in fails/hangs due to `next-auth` authorize mismatch with Backend response. | High | Pending |

## Connectivity Matrix
- [x] Backend Health Endpoint (`/health`)
- [x] Frontend Home Page (`/`)
- [ ] Authentication Flow (`/login`, `/register`)
- [ ] Dashboard Access
- [ ] API Integration (Backend <-> Frontend)
