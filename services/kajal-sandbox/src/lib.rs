//! KAJAL OS — Application Sandbox Manager (Module C / Phase 5)
//!
//! Pure memory-safe Rust (`#![forbid(unsafe_code)]`) that constructs deterministic,
//! least-privilege `bubblewrap` (`bwrap`) argument vectors without shell interpolation.

#![forbid(unsafe_code)]

const FORBIDDEN_HOST_PREFIXES: &[&str] = &[
    "/etc/shadow",
    "/etc/gshadow",
    "/etc/sudoers",
    "/etc/kajal-os",
    "/etc/pki",
    "/root",
    "/home",
    "/boot",
    "/var/lib/kajal-os",
];

#[derive(Debug, Clone, PartialEq, Eq)]
pub enum SandboxError {
    InvalidAppId,
    ForbiddenHostPath(String),
    InvalidResourceLimit,
}

#[derive(Debug, Clone, PartialEq, Eq)]
pub struct SandboxProfile {
    pub app_id: String,
    pub allow_network: bool,
    pub allow_wayland: bool,
    pub allow_dri: bool,
    pub read_only_binds: Vec<String>,
    pub memory_max_mb: u32,
    pub tasks_max: u32,
}

impl SandboxProfile {
    /// Strictest default profile: no network, no DRI, no extra host binds.
    pub fn restricted(app_id: impl Into<String>) -> Result<Self, SandboxError> {
        let app_id = app_id.into();
        validate_app_id(&app_id)?;
        Ok(Self {
            app_id,
            allow_network: false,
            allow_wayland: true,
            allow_dri: false,
            read_only_binds: Vec::new(),
            memory_max_mb: 2048,
            tasks_max: 256,
        })
    }

    pub fn validate(&self) -> Result<(), SandboxError> {
        validate_app_id(&self.app_id)?;
        if self.memory_max_mb < 64 || self.memory_max_mb > 32768 {
            return Err(SandboxError::InvalidResourceLimit);
        }
        if self.tasks_max < 8 || self.tasks_max > 4096 {
            return Err(SandboxError::InvalidResourceLimit);
        }
        for path in &self.read_only_binds {
            if !path.starts_with('/') || path.contains("..") || path.chars().any(|c| c.is_control()) {
                return Err(SandboxError::ForbiddenHostPath(path.clone()));
            }
            for forbidden in FORBIDDEN_HOST_PREFIXES {
                if path == forbidden || path.starts_with(&format!("{forbidden}/")) {
                    return Err(SandboxError::ForbiddenHostPath(path.clone()));
                }
            }
        }
        Ok(())
    }

    /// Build deterministic `bwrap` CLI arguments (no shell string concatenation).
    pub fn build_bwrap_args(&self) -> Result<Vec<String>, SandboxError> {
        self.validate()?;
        let mut args = vec![
            "--unshare-user".to_string(),
            "--unshare-pid".to_string(),
            "--unshare-ipc".to_string(),
            "--unshare-uts".to_string(),
            "--unshare-cgroup".to_string(),
            "--die-with-parent".to_string(),
            "--new-session".to_string(),
            "--ro-bind".to_string(),
            "/usr".to_string(),
            "/usr".to_string(),
            "--symlink".to_string(),
            "usr/lib64".to_string(),
            "/lib64".to_string(),
            "--symlink".to_string(),
            "usr/lib".to_string(),
            "/lib".to_string(),
            "--symlink".to_string(),
            "usr/bin".to_string(),
            "/bin".to_string(),
            "--proc".to_string(),
            "/proc".to_string(),
            "--dev".to_string(),
            "/dev".to_string(),
            "--tmpfs".to_string(),
            "/tmp".to_string(),
        ];

        if !self.allow_network {
            args.push("--unshare-net".to_string());
        }
        if self.allow_dri {
            args.extend(["--dev-bind".to_string(), "/dev/dri".to_string(), "/dev/dri".to_string()]);
        }
        for bind in &self.read_only_binds {
            args.extend(["--ro-bind".to_string(), bind.clone(), bind.clone()]);
        }
        Ok(args)
    }
}

fn validate_app_id(app_id: &str) -> Result<(), SandboxError> {
    if app_id.is_empty() || app_id.len() > 128 || app_id.contains("..") {
        return Err(SandboxError::InvalidAppId);
    }
    if !app_id
        .bytes()
        .all(|b| b.is_ascii_alphanumeric() || matches!(b, b'.' | b'_' | b'-'))
    {
        return Err(SandboxError::InvalidAppId);
    }
    Ok(())
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn restricted_profile_unshares_network_and_namespaces() {
        let p = SandboxProfile::restricted("org.example.Reader").expect("valid");
        let args = p.build_bwrap_args().expect("args");
        assert!(args.contains(&"--unshare-net".to_string()));
        assert!(args.contains(&"--unshare-pid".to_string()));
        assert!(args.contains(&"--die-with-parent".to_string()));
    }

    #[test]
    fn rejects_forbidden_sensitive_host_paths() {
        let mut p = SandboxProfile::restricted("org.example.App").expect("valid");
        p.read_only_binds.push("/etc/kajal-os/firewall".to_string());
        assert_eq!(
            p.build_bwrap_args(),
            Err(SandboxError::ForbiddenHostPath("/etc/kajal-os/firewall".to_string()))
        );
    }

    #[test]
    fn rejects_invalid_app_id() {
        assert_eq!(
            SandboxProfile::restricted("../escape"),
            Err(SandboxError::InvalidAppId)
        );
    }
}
