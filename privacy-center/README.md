# privacy-center/ — Centralized Privacy Dashboard (Phase 8)

Planned React + TypeScript application rendered inside a sandboxed native shell communicating **strictly** over an authenticated Unix domain socket / D-Bus bridge (NO unauthenticated HTTP port).

Required views backed **solely by real system telemetry** (no fake scores or mock status):
1. Security Overview
2. Application Permissions
3. Network Activity
4. Camera Activity
5. Microphone Activity
6. File Access History
7. Encryption Status
8. Firewall Status
9. System Integrity
10. Security Events
11. Privacy Settings
12. Security Recommendations

Intentionally empty of mock UI in Phase 1 until real privileged daemon IPC exists.
