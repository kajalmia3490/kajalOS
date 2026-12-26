//! KAJAL OS — Shared Fail-Closed Permission Policy Engine (Phase 1)
//!
//! Security invariants:
//! - `#![forbid(unsafe_code)]` — pure memory-safe Rust.
//! - Fail closed: missing app grants, expired temporary grants, or invalid IDs never yield `Allow`.
//! - No shell execution, no file I/O, no ambient authority.

#![forbid(unsafe_code)]

use std::collections::BTreeMap;

/// All centralized permission categories supported by KAJAL OS.
#[derive(Debug, Clone, Copy, PartialEq, Eq, PartialOrd, Ord, Hash)]
pub enum Permission {
    Camera,
    Microphone,
    Location,
    Filesystem,
    Network,
    Bluetooth,
    Usb,
    ScreenRecording,
    Clipboard,
}

impl Permission {
    pub const ALL: [Permission; 9] = [
        Permission::Camera,
        Permission::Microphone,
        Permission::Location,
        Permission::Filesystem,
        Permission::Network,
        Permission::Bluetooth,
        Permission::Usb,
        Permission::ScreenRecording,
        Permission::Clipboard,
    ];

    pub fn as_str(self) -> &'static str {
        match self {
            Permission::Camera => "camera",
            Permission::Microphone => "microphone",
            Permission::Location => "location",
            Permission::Filesystem => "filesystem",
            Permission::Network => "network",
            Permission::Bluetooth => "bluetooth",
            Permission::Usb => "usb",
            Permission::ScreenRecording => "screen_recording",
            Permission::Clipboard => "clipboard",
        }
    }
}

/// Configured grant mode for a permission.
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum GrantMode {
    Allow,
    Deny,
    AskEveryTime,
    /// Temporary access valid strictly while `now_epoch_sec < expires_at_epoch_sec`.
    Temporary { expires_at_epoch_sec: u64 },
}

/// Effective decision returned by the policy engine.
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum Decision {
    Allow,
    Deny,
    PromptUser,
}

/// Errors returned when validating untrusted inputs.
#[derive(Debug, Clone, PartialEq, Eq)]
pub enum PolicyError {
    InvalidAppId,
    InvalidDuration,
    RevokedOrMissing,
}

/// Validate an application identifier (Flatpak / reverse-DNS style).
/// Rejects empty strings, whitespace, path separators, or shell metacharacters.
pub fn validate_app_id(app_id: &str) -> Result<(), PolicyError> {
    if app_id.is_empty() || app_id.len() > 128 {
        return Err(PolicyError::InvalidAppId);
    }
    if !app_id
        .bytes()
        .all(|b| b.is_ascii_alphanumeric() || matches!(b, b'.' | b'_' | b'-'))
    {
        return Err(PolicyError::InvalidAppId);
    }
    if app_id.contains("..") {
        return Err(PolicyError::InvalidAppId);
    }
    Ok(())
}

/// In-memory policy store used by daemons (`kajal-permd`) and tests.
/// Default decision is always `Decision::Deny` unless overridden by explicit policy.
#[derive(Debug, Clone)]
pub struct PolicyStore {
    defaults: BTreeMap<Permission, Decision>,
    grants: BTreeMap<(String, Permission), GrantMode>,
}

impl Default for PolicyStore {
    fn default() -> Self {
        let mut defaults = BTreeMap::new();
        // Match system/permissions/default-policy.json (deny or prompt, never ambient allow).
        for perm in Permission::ALL {
            let default = match perm {
                Permission::Location
                | Permission::Network
                | Permission::Bluetooth
                | Permission::Usb => Decision::Deny,
                Permission::Camera
                | Permission::Microphone
                | Permission::Filesystem
                | Permission::ScreenRecording
                | Permission::Clipboard => Decision::PromptUser,
            };
            defaults.insert(perm, default);
        }
        Self {
            defaults,
            grants: BTreeMap::new(),
        }
    }
}

impl PolicyStore {
    /// Set or replace a permission grant for a validated application ID.
    pub fn set_grant(
        &mut self,
        app_id: &str,
        permission: Permission,
        mode: GrantMode,
        now_epoch_sec: u64,
        max_temporary_seconds: u64,
    ) -> Result<(), PolicyError> {
        validate_app_id(app_id)?;
        if let GrantMode::Temporary { expires_at_epoch_sec } = mode {
            if expires_at_epoch_sec <= now_epoch_sec {
                return Err(PolicyError::InvalidDuration);
            }
            if expires_at_epoch_sec.saturating_sub(now_epoch_sec) > max_temporary_seconds {
                return Err(PolicyError::InvalidDuration);
            }
        }
        self.grants.insert((app_id.to_string(), permission), mode);
        Ok(())
    }

    /// Immediately revoke any grant for `(app_id, permission)` and force Deny.
    pub fn revoke(&mut self, app_id: &str, permission: Permission) -> Result<(), PolicyError> {
        validate_app_id(app_id)?;
        self.grants
            .insert((app_id.to_string(), permission), GrantMode::Deny);
        Ok(())
    }

    /// Evaluate the effective decision at `now_epoch_sec`.
    /// Fails closed to `Decision::Deny` on invalid app IDs or expired temporary grants.
    pub fn evaluate(&self, app_id: &str, permission: Permission, now_epoch_sec: u64) -> Decision {
        if validate_app_id(app_id).is_err() {
            return Decision::Deny;
        }
        match self.grants.get(&(app_id.to_string(), permission)) {
            Some(GrantMode::Allow) => Decision::Allow,
            Some(GrantMode::Deny) => Decision::Deny,
            Some(GrantMode::AskEveryTime) => Decision::PromptUser,
            Some(GrantMode::Temporary { expires_at_epoch_sec }) => {
                if now_epoch_sec < *expires_at_epoch_sec {
                    Decision::Allow
                } else {
                    // Expired temporary grants fail closed to Deny until re-authorized.
                    Decision::Deny
                }
            }
            None => *self.defaults.get(&permission).unwrap_or(&Decision::Deny),
        }
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn defaults_never_ambiently_allow() {
        let store = PolicyStore::default();
        for perm in Permission::ALL {
            assert_ne!(store.evaluate("org.example.App", perm, 1000), Decision::Allow);
        }
    }

    #[test]
    fn invalid_app_id_fails_closed() {
        let store = PolicyStore::default();
        assert_eq!(store.evaluate("../evil", Permission::Camera, 1000), Decision::Deny);
        assert_eq!(store.evaluate("app;rm -rf /", Permission::Network, 1000), Decision::Deny);
        assert_eq!(store.evaluate("", Permission::Filesystem, 1000), Decision::Deny);
    }

    #[test]
    fn temporary_grant_expires_to_deny() {
        let mut store = PolicyStore::default();
        store
            .set_grant(
                "org.example.VideoCall",
                Permission::Camera,
                GrantMode::Temporary { expires_at_epoch_sec: 1600 },
                1000,
                3600,
            )
            .expect("valid temporary grant");

        assert_eq!(store.evaluate("org.example.VideoCall", Permission::Camera, 1599), Decision::Allow);
        assert_eq!(store.evaluate("org.example.VideoCall", Permission::Camera, 1600), Decision::Deny);
    }

    #[test]
    fn temporary_grant_rejects_excessive_duration() {
        let mut store = PolicyStore::default();
        let err = store.set_grant(
            "org.example.App",
            Permission::Microphone,
            GrantMode::Temporary { expires_at_epoch_sec: 10_000 },
            1000,
            3600,
        );
        assert_eq!(err, Err(PolicyError::InvalidDuration));
    }

    #[test]
    fn immediate_revocation_overrides_allow() {
        let mut store = PolicyStore::default();
        store
            .set_grant("org.example.App", Permission::Network, GrantMode::Allow, 1000, 3600)
            .expect("allow grant");
        assert_eq!(store.evaluate("org.example.App", Permission::Network, 1001), Decision::Allow);

        store.revoke("org.example.App", Permission::Network).expect("revoke");
        assert_eq!(store.evaluate("org.example.App", Permission::Network, 1002), Decision::Deny);
    }
}
