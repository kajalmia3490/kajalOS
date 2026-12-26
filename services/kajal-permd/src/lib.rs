//! KAJAL OS — Centralized Permission Manager (`kajal-permd`, Module D / Phase 6)
//!
//! - `#![forbid(unsafe_code)]`
//! - Strict typed IPC line protocol over Unix domain socket (`AF_UNIX`), capped at 1024 bytes.
//! - Zero shell execution: Flatpak backend uses fixed argument arrays only.
//! - Records bounded permission history and enforces immediate revocation.

#![forbid(unsafe_code)]

use std::collections::VecDeque;
use std::io::{BufRead, BufReader, Write};
use std::os::unix::net::UnixStream;
use std::process::Command;

use kajal_policy::{Decision, GrantMode, Permission, PolicyError, PolicyStore};

pub const MAX_IPC_LINE_BYTES: usize = 1024;
pub const MAX_HISTORY_ENTRIES: usize = 500;

#[derive(Debug, Clone, PartialEq, Eq)]
pub struct PermissionHistoryEntry {
    pub timestamp_utc_sec: u64,
    pub app_id: String,
    pub permission: Permission,
    pub action: String,
}

#[derive(Debug, Clone, PartialEq, Eq)]
pub enum BackendAction {
    FlatpakOverride { app_id: String, arg: String },
}

pub trait EnforcementBackend {
    fn apply(&mut self, action: &BackendAction) -> Result<(), String>;
}

/// Safe dry-run / test backend recording exact argument vectors without mutating host Flatpak.
#[derive(Default)]
pub struct RecordingBackend {
    pub actions: Vec<BackendAction>,
}

impl EnforcementBackend for RecordingBackend {
    fn apply(&mut self, action: &BackendAction) -> Result<(), String> {
        self.actions.push(action.clone());
        Ok(())
    }
}

/// Production Flatpak backend (uses fixed `Command::new("flatpak")` arg array — no shell).
pub struct FlatpakBackend;

impl EnforcementBackend for FlatpakBackend {
    fn apply(&mut self, action: &BackendAction) -> Result<(), String> {
        match action {
            BackendAction::FlatpakOverride { app_id, arg } => {
                kajal_policy::validate_app_id(app_id).map_err(|_| "invalid app_id".to_string())?;
                let status = Command::new("flatpak")
                    .args(["override", "--user", arg, app_id])
                    .status()
                    .map_err(|e| format!("failed to spawn flatpak: {e}"))?;
                if status.success() {
                    Ok(())
                } else {
                    Err(format!("flatpak override exited with {status}"))
                }
            }
        }
    }
}

pub struct PermissionManager<B: EnforcementBackend> {
    store: PolicyStore,
    history: VecDeque<PermissionHistoryEntry>,
    backend: B,
}

impl<B: EnforcementBackend> PermissionManager<B> {
    pub fn new(backend: B) -> Self {
        Self {
            store: PolicyStore::default(),
            history: VecDeque::with_capacity(MAX_HISTORY_ENTRIES),
            backend,
        }
    }

    pub fn check(&self, app_id: &str, permission: Permission, now_sec: u64) -> Decision {
        self.store.evaluate(app_id, permission, now_sec)
    }

    pub fn grant(
        &mut self,
        app_id: &str,
        permission: Permission,
        mode: GrantMode,
        now_sec: u64,
    ) -> Result<(), PolicyError> {
        self.store.set_grant(app_id, permission, mode, now_sec, 86400)?;
        if let Some(arg) = flatpak_override_arg(permission, mode) {
            let _ = self.backend.apply(&BackendAction::FlatpakOverride {
                app_id: app_id.to_string(),
                arg: arg.to_string(),
            });
        }
        self.push_history(PermissionHistoryEntry {
            timestamp_utc_sec: now_sec,
            app_id: app_id.to_string(),
            permission,
            action: format!("grant:{mode:?}"),
        });
        Ok(())
    }

    pub fn revoke(
        &mut self,
        app_id: &str,
        permission: Permission,
        now_sec: u64,
    ) -> Result<(), PolicyError> {
        self.store.revoke(app_id, permission)?;
        if let Some(arg) = flatpak_override_arg(permission, GrantMode::Deny) {
            let _ = self.backend.apply(&BackendAction::FlatpakOverride {
                app_id: app_id.to_string(),
                arg: arg.to_string(),
            });
        }
        self.push_history(PermissionHistoryEntry {
            timestamp_utc_sec: now_sec,
            app_id: app_id.to_string(),
            permission,
            action: "revoke:immediate".to_string(),
        });
        Ok(())
    }

    pub fn history(&self) -> &VecDeque<PermissionHistoryEntry> {
        &self.history
    }

    pub fn backend(&self) -> &B {
        &self.backend
    }

    fn push_history(&mut self, entry: PermissionHistoryEntry) {
        if self.history.len() == MAX_HISTORY_ENTRIES {
            self.history.pop_front();
        }
        self.history.push_back(entry);
    }

    /// Handle a single typed IPC line:
    /// - `CHECK <app_id> <perm> <now_sec>`
    /// - `GRANT <app_id> <perm> <allow|deny|ask|temp:TTL> <now_sec>`
    /// - `REVOKE <app_id> <perm> <now_sec>`
    /// - `HISTORY_COUNT`
    pub fn handle_ipc_line(&mut self, raw: &str) -> String {
        if raw.len() > MAX_IPC_LINE_BYTES || raw.chars().any(|c| c == '\0') {
            return "ERR invalid_frame".to_string();
        }
        let parts: Vec<&str> = raw.trim().split_whitespace().collect();
        match parts.as_slice() {
            ["CHECK", app_id, perm_s, now_s] => {
                let (Some(perm), Ok(now)) = (parse_permission(perm_s), now_s.parse::<u64>()) else {
                    return "ERR bad_args".to_string();
                };
                format!("OK {:?}", self.check(app_id, perm, now))
            }
            ["GRANT", app_id, perm_s, mode_s, now_s] => {
                let (Some(perm), Ok(now)) = (parse_permission(perm_s), now_s.parse::<u64>()) else {
                    return "ERR bad_args".to_string();
                };
                let Some(mode) = parse_mode(mode_s, now) else {
                    return "ERR bad_mode".to_string();
                };
                match self.grant(app_id, perm, mode, now) {
                    Ok(()) => "OK granted".to_string(),
                    Err(_) => "ERR policy_rejected".to_string(),
                }
            }
            ["REVOKE", app_id, perm_s, now_s] => {
                let (Some(perm), Ok(now)) = (parse_permission(perm_s), now_s.parse::<u64>()) else {
                    return "ERR bad_args".to_string();
                };
                match self.revoke(app_id, perm, now) {
                    Ok(()) => "OK revoked".to_string(),
                    Err(_) => "ERR policy_rejected".to_string(),
                }
            }
            ["HISTORY_COUNT"] => format!("OK {}", self.history.len()),
            _ => "ERR unknown_command".to_string(),
        }
    }
}

pub fn serve_single_connection<B: EnforcementBackend>(
    mgr: &mut PermissionManager<B>,
    stream: UnixStream,
) -> std::io::Result<()> {
    let mut reader = BufReader::new(stream.try_clone()?);
    let mut writer = stream;
    let mut line = String::new();
    let n = reader.read_line(&mut line)?;
    if n > MAX_IPC_LINE_BYTES {
        writeln!(writer, "ERR frame_too_large")?;
        return Ok(());
    }
    let resp = mgr.handle_ipc_line(&line);
    writeln!(writer, "{resp}")
}

fn parse_permission(s: &str) -> Option<Permission> {
    match s {
        "camera" => Some(Permission::Camera),
        "microphone" => Some(Permission::Microphone),
        "location" => Some(Permission::Location),
        "filesystem" => Some(Permission::Filesystem),
        "network" => Some(Permission::Network),
        "bluetooth" => Some(Permission::Bluetooth),
        "usb" => Some(Permission::Usb),
        "screen_recording" => Some(Permission::ScreenRecording),
        "clipboard" => Some(Permission::Clipboard),
        _ => None,
    }
}

fn parse_mode(s: &str, now_sec: u64) -> Option<GrantMode> {
    match s {
        "allow" => Some(GrantMode::Allow),
        "deny" => Some(GrantMode::Deny),
        "ask" => Some(GrantMode::AskEveryTime),
        _ if s.starts_with("temp:") => {
            let ttl: u64 = s.strip_prefix("temp:")?.parse().ok()?;
            Some(GrantMode::Temporary {
                expires_at_epoch_sec: now_sec.saturating_add(ttl),
            })
        }
        _ => None,
    }
}

fn flatpak_override_arg(permission: Permission, mode: GrantMode) -> Option<&'static str> {
    let allowed = matches!(mode, GrantMode::Allow | GrantMode::Temporary { .. });
    match permission {
        Permission::Network => Some(if allowed { "--share=network" } else { "--unshare=network" }),
        Permission::Bluetooth => Some(if allowed { "--allow=bluetooth" } else { "--disallow=bluetooth" }),
        Permission::Usb => Some(if allowed { "--device=all" } else { "--nodevice=all" }),
        _ => None,
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use std::os::unix::net::UnixListener;

    #[test]
    fn grant_check_revoke_and_history_work() {
        let mut mgr = PermissionManager::new(RecordingBackend::default());
        assert_eq!(mgr.check("org.example.Cam", Permission::Network, 1000), Decision::Deny);

        mgr.grant("org.example.Cam", Permission::Network, GrantMode::Allow, 1001)
            .expect("grant");
        assert_eq!(mgr.check("org.example.Cam", Permission::Network, 1002), Decision::Allow);

        mgr.revoke("org.example.Cam", Permission::Network, 1003)
            .expect("revoke");
        assert_eq!(mgr.check("org.example.Cam", Permission::Network, 1004), Decision::Deny);
        assert_eq!(mgr.history().len(), 2);
        assert_eq!(mgr.backend().actions.len(), 2);
    }

    #[test]
    fn unix_socket_ipc_rejects_oversized_and_bad_app_id() {
        let tmp = format!("/tmp/kajal-permd-test-{}.sock", std::process::id());
        let _ = std::fs::remove_file(&tmp);
        let listener = UnixListener::bind(&tmp).expect("bind");
        let mut mgr = PermissionManager::new(RecordingBackend::default());

        let client = UnixStream::connect(&tmp).expect("connect");
        let (server, _) = listener.accept().expect("accept");
        let mut c = client;
        writeln!(c, "GRANT ../evil network allow 1000").expect("write");
        serve_single_connection(&mut mgr, server).expect("serve");
        let mut reply = String::new();
        BufReader::new(c).read_line(&mut reply).expect("read");
        assert_eq!(reply.trim(), "ERR policy_rejected");

        let huge = "A".repeat(MAX_IPC_LINE_BYTES + 10);
        assert_eq!(mgr.handle_ipc_line(&huge), "ERR invalid_frame");
        let _ = std::fs::remove_file(&tmp);
    }
}
