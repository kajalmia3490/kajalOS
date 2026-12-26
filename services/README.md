# services/ — Privileged & Session Rust Daemons

Memory-safe Rust workspace for KAJAL OS system services.

| Crate | Phase | Status | Responsibility |
| --- | --- | --- | --- |
| `kajal-policy` | 1 | Authored (awaiting `rustc`/`cargo` to compile & run tests) | Shared fail-closed permission types, validation, expiry, and revocation logic |
| `kajal-permd` | 6 | Planned | Polkit-authenticated permission manager bridging portals, Flatpak, PipeWire |
| `kajal-netd` | 7 | Planned | `nftables` netlink policy manager, lockdown switch, DNS & WireGuard control |
| `kajal-auditd` | 8/10 | Planned | Real-only security event collector & bounded `0600` SQLite store |
| `kajal-usbd` | 10 | Planned | `USBGuard` policy bridge & device approval notifications |
