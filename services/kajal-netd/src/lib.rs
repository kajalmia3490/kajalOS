//! KAJAL OS — Network Security Daemon (`kajal-netd`, Module E / Phase 7)
//!
//! - `#![forbid(unsafe_code)]`
//! - Atomic nftables ruleset switching (default-deny vs emergency lockdown).
//! - Strict IPv4/IPv6, hostname, and WireGuard public-key validation.
//! - Zero shell execution: fixed `Command::new("/usr/sbin/nft")` arg arrays only.

#![forbid(unsafe_code)]

use std::collections::BTreeSet;
use std::net::IpAddr;
use std::process::Command;

pub const DEFAULT_NFT_PATH: &str = "/etc/kajal-os/firewall/kajal-default.nft";
pub const LOCKDOWN_NFT_PATH: &str = "/etc/kajal-os/firewall/kajal-lockdown.nft";
pub const MAX_IPC_LINE_BYTES: usize = 1024;

#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum NetworkMode {
    Normal,
    EmergencyLockdown,
}

#[derive(Debug, Clone, PartialEq, Eq)]
pub enum NetError {
    InvalidIp,
    InvalidDomain,
    InvalidWireGuardKey,
    InvalidPort,
    BackendFailed(String),
}

pub trait NetBackend {
    fn apply_nft_file(&mut self, path: &str) -> Result<(), String>;
}

#[derive(Default)]
pub struct RecordingNetBackend {
    pub applied_files: Vec<String>,
}

impl NetBackend for RecordingNetBackend {
    fn apply_nft_file(&mut self, path: &str) -> Result<(), String> {
        self.applied_files.push(path.to_string());
        Ok(())
    }
}

pub struct NftCliBackend;

impl NetBackend for NftCliBackend {
    fn apply_nft_file(&mut self, path: &str) -> Result<(), String> {
        let status = Command::new("/usr/sbin/nft")
            .args(["-f", path])
            .status()
            .map_err(|e| format!("failed to run nft: {e}"))?;
        if status.success() {
            Ok(())
        } else {
            Err(format!("nft exited with {status}"))
        }
    }
}

pub struct NetworkSecurityManager<B: NetBackend> {
    mode: NetworkMode,
    blocked_ips: BTreeSet<IpAddr>,
    blocked_domains: BTreeSet<String>,
    backend: B,
}

impl<B: NetBackend> NetworkSecurityManager<B> {
    pub fn new(backend: B) -> Self {
        Self {
            mode: NetworkMode::Normal,
            blocked_ips: BTreeSet::new(),
            blocked_domains: BTreeSet::new(),
            backend,
        }
    }

    pub fn mode(&self) -> NetworkMode {
        self.mode
    }

    pub fn set_lockdown(&mut self, enabled: bool) -> Result<(), NetError> {
        let (target_mode, path) = if enabled {
            (NetworkMode::EmergencyLockdown, LOCKDOWN_NFT_PATH)
        } else {
            (NetworkMode::Normal, DEFAULT_NFT_PATH)
        };
        self.backend
            .apply_nft_file(path)
            .map_err(NetError::BackendFailed)?;
        self.mode = target_mode;
        Ok(())
    }

    pub fn block_ip(&mut self, raw: &str) -> Result<IpAddr, NetError> {
        let ip: IpAddr = raw.parse().map_err(|_| NetError::InvalidIp)?;
        if ip.is_loopback() {
            return Err(NetError::InvalidIp);
        }
        self.blocked_ips.insert(ip);
        Ok(ip)
    }

    pub fn block_domain(&mut self, raw: &str) -> Result<String, NetError> {
        let domain = raw.trim().to_ascii_lowercase();
        validate_domain(&domain)?;
        self.blocked_domains.insert(domain.clone());
        Ok(domain)
    }

    pub fn blocked_ips(&self) -> &BTreeSet<IpAddr> {
        &self.blocked_ips
    }

    pub fn blocked_domains(&self) -> &BTreeSet<String> {
        &self.blocked_domains
    }

    pub fn backend(&self) -> &B {
        &self.backend
    }

    /// Render a valid `nftables` drop fragment for blocked IPv4/IPv6 addresses.
    pub fn render_ip_blocklist_nft(&self) -> String {
        let v4: Vec<String> = self
            .blocked_ips
            .iter()
            .filter_map(|ip| match ip {
                IpAddr::V4(a) => Some(a.to_string()),
                IpAddr::V6(_) => None,
            })
            .collect();
        let v6: Vec<String> = self
            .blocked_ips
            .iter()
            .filter_map(|ip| match ip {
                IpAddr::V6(a) => Some(a.to_string()),
                IpAddr::V4(_) => None,
            })
            .collect();

        let mut out = String::from("table inet kajal_blocklist\ndelete table inet kajal_blocklist\ntable inet kajal_blocklist {\n  chain output_block {\n    type filter hook output priority -10; policy accept;\n");
        if !v4.is_empty() {
            out.push_str(&format!("    ip daddr {{ {} }} drop\n", v4.join(", ")));
        }
        if !v6.is_empty() {
            out.push_str(&format!("    ip6 daddr {{ {} }} drop\n", v6.join(", ")));
        }
        out.push_str("  }\n}\n");
        out
    }

    pub fn handle_ipc_line(&mut self, raw: &str) -> String {
        if raw.len() > MAX_IPC_LINE_BYTES || raw.chars().any(|c| c == '\0') {
            return "ERR invalid_frame".to_string();
        }
        let parts: Vec<&str> = raw.trim().split_whitespace().collect();
        match parts.as_slice() {
            ["STATUS"] => format!("OK {:?} ips={} domains={}", self.mode, self.blocked_ips.len(), self.blocked_domains.len()),
            ["LOCKDOWN_ON"] => match self.set_lockdown(true) {
                Ok(()) => "OK lockdown_on".to_string(),
                Err(_) => "ERR backend_failed".to_string(),
            },
            ["LOCKDOWN_OFF"] => match self.set_lockdown(false) {
                Ok(()) => "OK lockdown_off".to_string(),
                Err(_) => "ERR backend_failed".to_string(),
            },
            ["BLOCK_IP", ip] => match self.block_ip(ip) {
                Ok(parsed) => format!("OK blocked_ip {parsed}"),
                Err(_) => "ERR invalid_ip".to_string(),
            },
            ["BLOCK_DOMAIN", dom] => match self.block_domain(dom) {
                Ok(parsed) => format!("OK blocked_domain {parsed}"),
                Err(_) => "ERR invalid_domain".to_string(),
            },
            _ => "ERR unknown_command".to_string(),
        }
    }
}

pub fn validate_domain(domain: &str) -> Result<(), NetError> {
    if domain.is_empty() || domain.len() > 253 || !domain.contains('.') {
        return Err(NetError::InvalidDomain);
    }
    for label in domain.split('.') {
        if label.is_empty() || label.len() > 63 || label.starts_with('-') || label.ends_with('-') {
            return Err(NetError::InvalidDomain);
        }
        if !label.bytes().all(|b| b.is_ascii_alphanumeric() || b == b'-') {
            return Err(NetError::InvalidDomain);
        }
    }
    Ok(())
}

/// Validate WireGuard 32-byte base64 public key (44 chars ending with '=').
pub fn validate_wireguard_pubkey(key: &str) -> Result<(), NetError> {
    if key.len() != 44 || !key.ends_with('=') {
        return Err(NetError::InvalidWireGuardKey);
    }
    if !key[..43]
        .bytes()
        .all(|b| b.is_ascii_alphanumeric() || matches!(b, b'+' | b'/'))
    {
        return Err(NetError::InvalidWireGuardKey);
    }
    Ok(())
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn emergency_lockdown_toggles_exact_nft_files() {
        let mut mgr = NetworkSecurityManager::new(RecordingNetBackend::default());
        assert_eq!(mgr.mode(), NetworkMode::Normal);
        mgr.set_lockdown(true).expect("lockdown on");
        assert_eq!(mgr.mode(), NetworkMode::EmergencyLockdown);
        mgr.set_lockdown(false).expect("lockdown off");
        assert_eq!(mgr.mode(), NetworkMode::Normal);
        assert_eq!(
            mgr.backend().applied_files,
            vec![LOCKDOWN_NFT_PATH.to_string(), DEFAULT_NFT_PATH.to_string()]
        );
    }

    #[test]
    fn blocks_valid_ips_rejects_loopback_and_injection() {
        let mut mgr = NetworkSecurityManager::new(RecordingNetBackend::default());
        assert!(mgr.block_ip("198.51.100.42").is_ok());
        assert!(mgr.block_ip("2001:db8::1").is_ok());
        assert_eq!(mgr.block_ip("127.0.0.1"), Err(NetError::InvalidIp));
        assert_eq!(mgr.block_ip("1.2.3.4; rm -rf /"), Err(NetError::InvalidIp));

        let nft = mgr.render_ip_blocklist_nft();
        assert!(nft.contains("ip daddr { 198.51.100.42 } drop"));
        assert!(nft.contains("ip6 daddr { 2001:db8::1 } drop"));
    }

    #[test]
    fn domain_and_wireguard_key_validation() {
        let mut mgr = NetworkSecurityManager::new(RecordingNetBackend::default());
        assert!(mgr.block_domain("tracker.example.com").is_ok());
        assert_eq!(mgr.block_domain("-bad.example"), Err(NetError::InvalidDomain));
        assert_eq!(mgr.block_domain("bad;cmd.com"), Err(NetError::InvalidDomain));

        assert!(validate_wireguard_pubkey("AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA=").is_ok());
        assert_eq!(validate_wireguard_pubkey("short"), Err(NetError::InvalidWireGuardKey));
    }
}
