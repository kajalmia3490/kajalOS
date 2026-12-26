//! KAJAL OS — Immutable Update & Rollback Manager (`kajal-updated`, Module G / Phase 9)
//!
//! - `#![forbid(unsafe_code)]`
//! - Requires pinned `@sha256:<64-hex>` OCI image references and verified signatures.
//! - Enforces monotonic version anti-downgrade policy (`allow_downgrade = false`).
//! - Zero shell execution: fixed `Command::new("bootc")` arg arrays only.

#![forbid(unsafe_code)]

use std::process::Command;

#[derive(Debug, Clone, Copy, PartialEq, Eq, PartialOrd, Ord)]
pub struct SemVer {
    pub major: u32,
    pub minor: u32,
    pub patch: u32,
}

impl SemVer {
    pub fn parse(s: &str) -> Result<Self, UpdateError> {
        let parts: Vec<&str> = s.trim().split('.').collect();
        if parts.len() != 3 {
            return Err(UpdateError::InvalidVersion);
        }
        Ok(Self {
            major: parts[0].parse().map_err(|_| UpdateError::InvalidVersion)?,
            minor: parts[1].parse().map_err(|_| UpdateError::InvalidVersion)?,
            patch: parts[2].parse().map_err(|_| UpdateError::InvalidVersion)?,
        })
    }
}

#[derive(Debug, Clone, PartialEq, Eq)]
pub enum UpdateError {
    InvalidImageRef,
    MissingSha256Digest,
    InvalidVersion,
    DowngradeRejected,
    SignatureNotVerified,
    BackendFailed(String),
}

pub fn validate_pinned_image_ref(image_ref: &str) -> Result<(), UpdateError> {
    if image_ref.is_empty()
        || image_ref.len() > 256
        || image_ref.starts_with("http://")
        || image_ref.chars().any(|c| c.is_whitespace() || c.is_control() || matches!(c, ';' | '&' | '|' | '$'))
    {
        return Err(UpdateError::InvalidImageRef);
    }
    let Some((_, digest)) = image_ref.split_once("@sha256:") else {
        return Err(UpdateError::MissingSha256Digest);
    };
    if digest.len() != 64 || !digest.bytes().all(|b| matches!(b, b'0'..=b'9' | b'a'..=b'f')) {
        return Err(UpdateError::MissingSha256Digest);
    }
    Ok(())
}

pub trait UpdateBackend {
    fn stage_switch(&mut self, pinned_image_ref: &str) -> Result<(), String>;
    fn rollback(&mut self) -> Result<(), String>;
}

#[derive(Default)]
pub struct RecordingUpdateBackend {
    pub commands: Vec<Vec<String>>,
}

impl UpdateBackend for RecordingUpdateBackend {
    fn stage_switch(&mut self, pinned_image_ref: &str) -> Result<(), String> {
        self.commands.push(vec![
            "bootc".to_string(),
            "switch".to_string(),
            pinned_image_ref.to_string(),
        ]);
        Ok(())
    }

    fn rollback(&mut self) -> Result<(), String> {
        self.commands.push(vec!["bootc".to_string(), "rollback".to_string()]);
        Ok(())
    }
}

pub struct BootcCliBackend;

impl UpdateBackend for BootcCliBackend {
    fn stage_switch(&mut self, pinned_image_ref: &str) -> Result<(), String> {
        let status = Command::new("bootc")
            .args(["switch", pinned_image_ref])
            .status()
            .map_err(|e| format!("failed to run bootc: {e}"))?;
        if status.success() {
            Ok(())
        } else {
            Err(format!("bootc switch exited with {status}"))
        }
    }

    fn rollback(&mut self) -> Result<(), String> {
        let status = Command::new("bootc")
            .arg("rollback")
            .status()
            .map_err(|e| format!("failed to run bootc: {e}"))?;
        if status.success() {
            Ok(())
        } else {
            Err(format!("bootc rollback exited with {status}"))
        }
    }
}

pub struct UpdateManager<B: UpdateBackend> {
    current_version: SemVer,
    allow_downgrade: bool,
    backend: B,
}

impl<B: UpdateBackend> UpdateManager<B> {
    pub fn new(current_version: SemVer, allow_downgrade: bool, backend: B) -> Self {
        Self {
            current_version,
            allow_downgrade,
            backend,
        }
    }

    pub fn stage_verified_update(
        &mut self,
        image_ref: &str,
        candidate_version: &str,
        signature_verified: bool,
    ) -> Result<(), UpdateError> {
        if !signature_verified {
            return Err(UpdateError::SignatureNotVerified);
        }
        validate_pinned_image_ref(image_ref)?;
        let candidate = SemVer::parse(candidate_version)?;
        if !self.allow_downgrade && candidate <= self.current_version {
            return Err(UpdateError::DowngradeRejected);
        }
        self.backend
            .stage_switch(image_ref)
            .map_err(UpdateError::BackendFailed)?;
        self.current_version = candidate;
        Ok(())
    }

    pub fn trigger_rollback(&mut self) -> Result<(), UpdateError> {
        self.backend.rollback().map_err(UpdateError::BackendFailed)
    }

    pub fn backend(&self) -> &B {
        &self.backend
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    const VALID_REF: &str =
        "ghcr.io/kajal-os/kajal-os@sha256:0123456789abcdef0123456789abcdef0123456789abcdef0123456789abcdef";

    #[test]
    fn rejects_unsigned_unpinned_or_downgrade_updates() {
        let mut mgr = UpdateManager::new(
            SemVer::parse("1.2.0").expect("semver"),
            false,
            RecordingUpdateBackend::default(),
        );

        assert_eq!(
            mgr.stage_verified_update(VALID_REF, "1.3.0", false),
            Err(UpdateError::SignatureNotVerified)
        );
        assert_eq!(
            mgr.stage_verified_update("ghcr.io/kajal-os/kajal-os:latest", "1.3.0", true),
            Err(UpdateError::MissingSha256Digest)
        );
        assert_eq!(
            mgr.stage_verified_update(VALID_REF, "1.1.9", true),
            Err(UpdateError::DowngradeRejected)
        );
        assert!(mgr.backend().commands.is_empty());
    }

    #[test]
    fn stages_valid_upgrade_and_supports_rollback() {
        let mut mgr = UpdateManager::new(
            SemVer::parse("1.2.0").expect("semver"),
            false,
            RecordingUpdateBackend::default(),
        );
        mgr.stage_verified_update(VALID_REF, "1.2.1", true)
            .expect("valid upgrade");
        mgr.trigger_rollback().expect("rollback");
        assert_eq!(mgr.backend().commands.len(), 2);
        assert_eq!(mgr.backend().commands[1], vec!["bootc", "rollback"]);
    }
}
