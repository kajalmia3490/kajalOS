# SELinux Policy Baseline Notes

- Default mode: **Enforcing** (`SELINUX=enforcing`, `SELINUXTYPE=targeted`).
- Never disable SELinux (`setenforce 0`) in production configs or install scripts.
- Phase 3 will author custom targeted SELinux modules (`.te`/`.fc`/`.if`) confining:
  - `kajal_permd_t` (permission daemon)
  - `kajal_netd_t` (firewall & lockdown daemon)
  - `kajal_auditd_t` (security event watcher & SQLite writer)
- Validate zero unexpected AVC denials (`ausearch -m avc -ts boot`) during automated QEMU boot tests.
