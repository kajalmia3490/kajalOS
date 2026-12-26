//! KAJAL OS — Threat, USB & Vulnerability Monitoring (`kajal-threatd`, Modules H & I / Phase 10)
//!
//! - `#![forbid(unsafe_code)]`
//! - Evaluates USB peripheral connection requests (deny-by-default for post-boot HID/Mass Storage).
//! - Detects suspicious execution paths (`/tmp/`, `/dev/shm/`, `/var/tmp/`).
//! - Matches installed package versions against advisory records.

#![forbid(unsafe_code)]

use std::collections::BTreeSet;
use kajal_audit_schema::{EventSource, SecurityEvent, Severity};

#[derive(Debug, Clone, PartialEq, Eq)]
pub enum UsbDecision {
    Allow,
    RejectAndNotify,
}

#[derive(Debug, Clone, PartialEq, Eq)]
pub struct UsbDevice {
    pub vid_pid: String,
    pub interface_class: String,
    pub is_boot_present: bool,
}

#[derive(Default)]
pub struct UsbPolicyEngine {
    allowlisted_vid_pids: BTreeSet<String>,
}

impl UsbPolicyEngine {
    pub fn allowlist(&mut self, vid_pid: impl Into<String>) {
        self.allowlisted_vid_pids.insert(vid_pid.into());
    }

    pub fn evaluate(&self, dev: &UsbDevice) -> UsbDecision {
        if self.allowlisted_vid_pids.contains(&dev.vid_pid) {
            return UsbDecision::Allow;
        }
        // Hubs (09:*) initialize topology; newly attached HID (03:*) or Mass Storage (08:*) are rejected.
        if dev.interface_class.starts_with("09:") && dev.is_boot_present {
            return UsbDecision::Allow;
        }
        UsbDecision::RejectAndNotify
    }
}

const SUSPICIOUS_EXEC_PREFIXES: &[&str] = &["/tmp/", "/dev/shm/", "/var/tmp/"];

pub fn check_suspicious_exec_path(
    timestamp_utc_sec: u64,
    subject: &str,
    exe_path: &str,
) -> Option<SecurityEvent> {
    if SUSPICIOUS_EXEC_PREFIXES
        .iter()
        .any(|prefix| exe_path.starts_with(prefix))
    {
        SecurityEvent::new(
            timestamp_utc_sec,
            EventSource::Auditd,
            Severity::Warning,
            "kajal-threatd",
            subject,
            format!("Execution from volatile path detected: {exe_path}"),
        )
        .ok()
    } else {
        None
    }
}

#[derive(Debug, Clone, PartialEq, Eq)]
pub struct Advisory {
    pub cve_id: String,
    pub package: String,
    pub affected_version: String,
}

pub fn find_vulnerable_packages<'a>(
    installed: &[(&str, &str)],
    advisories: &'a [Advisory],
) -> Vec<&'a Advisory> {
    advisories
        .iter()
        .filter(|adv| {
            installed
                .iter()
                .any(|(pkg, ver)| *pkg == adv.package && *ver == adv.affected_version)
        })
        .collect()
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn usb_engine_blocks_unlisted_post_boot_hid_and_storage() {
        let mut engine = UsbPolicyEngine::default();
        engine.allowlist("1234:5678");

        let bad_usb = UsbDevice {
            vid_pid: "dead:beef".to_string(),
            interface_class: "03:01:01".to_string(),
            is_boot_present: false,
        };
        assert_eq!(engine.evaluate(&bad_usb), UsbDecision::RejectAndNotify);

        let allowed = UsbDevice {
            vid_pid: "1234:5678".to_string(),
            interface_class: "08:06:50".to_string(),
            is_boot_present: false,
        };
        assert_eq!(engine.evaluate(&allowed), UsbDecision::Allow);
    }

    #[test]
    fn flags_execution_from_dev_shm_and_allows_usr_bin() {
        assert!(check_suspicious_exec_path(1_766_700_000, "proc1", "/dev/shm/payload").is_some());
        assert!(check_suspicious_exec_path(1_766_700_000, "proc2", "/usr/bin/ls").is_none());
    }

    #[test]
    fn matches_vulnerable_installed_package() {
        let installed = [("openssl", "3.5.5-1.fc44"), ("nftables", "1.1.1-1.fc44")];
        let advs = [Advisory {
            cve_id: "CVE-2026-0001".to_string(),
            package: "openssl".to_string(),
            affected_version: "3.5.5-1.fc44".to_string(),
        }];
        let hits = find_vulnerable_packages(&installed, &advs);
        assert_eq!(hits.len(), 1);
        assert_eq!(hits[0].cve_id, "CVE-2026-0001");
    }
}
