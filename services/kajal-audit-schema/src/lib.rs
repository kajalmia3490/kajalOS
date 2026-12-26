//! KAJAL OS — Security Event & Audit Schema (Phase 3)
//!
//! Enforces strict length limits and rejects control characters (`\r`, `\n`, `\0`, ANSI escapes)
//! to prevent log-injection and log-flooding attacks from untrusted applications.

#![forbid(unsafe_code)]

pub const MAX_COMPONENT_LEN: usize = 64;
pub const MAX_SUBJECT_LEN: usize = 128;
pub const MAX_SUMMARY_LEN: usize = 512;

#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum Severity {
    Info,
    Notice,
    Warning,
    Critical,
}

#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum EventSource {
    SelinuxAvc,
    NftablesDrop,
    UsbGuard,
    PermissionDecision,
    BootIntegrity,
    Auditd,
}

#[derive(Debug, Clone, PartialEq, Eq)]
pub enum AuditError {
    EmptyField(&'static str),
    FieldTooLong(&'static str),
    ControlCharacterNotAllowed(&'static str),
    InvalidTimestamp,
}

#[derive(Debug, Clone, PartialEq, Eq)]
pub struct SecurityEvent {
    pub timestamp_utc_sec: u64,
    pub source: EventSource,
    pub severity: Severity,
    pub component: String,
    pub subject: String,
    pub summary: String,
}

fn validate_safe_text(field: &'static str, value: &str, max_len: usize) -> Result<(), AuditError> {
    if value.trim().is_empty() {
        return Err(AuditError::EmptyField(field));
    }
    if value.len() > max_len {
        return Err(AuditError::FieldTooLong(field));
    }
    if value.chars().any(|c| c.is_control()) {
        return Err(AuditError::ControlCharacterNotAllowed(field));
    }
    Ok(())
}

impl SecurityEvent {
    pub fn new(
        timestamp_utc_sec: u64,
        source: EventSource,
        severity: Severity,
        component: impl Into<String>,
        subject: impl Into<String>,
        summary: impl Into<String>,
    ) -> Result<Self, AuditError> {
        if timestamp_utc_sec == 0 {
            return Err(AuditError::InvalidTimestamp);
        }
        let component = component.into();
        let subject = subject.into();
        let summary = summary.into();

        validate_safe_text("component", &component, MAX_COMPONENT_LEN)?;
        validate_safe_text("subject", &subject, MAX_SUBJECT_LEN)?;
        validate_safe_text("summary", &summary, MAX_SUMMARY_LEN)?;

        Ok(Self {
            timestamp_utc_sec,
            source,
            severity,
            component,
            subject,
            summary,
        })
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn accepts_valid_security_event() {
        let ev = SecurityEvent::new(
            1_766_660_000,
            EventSource::NftablesDrop,
            Severity::Notice,
            "kajal-netd",
            "org.example.App",
            "Blocked outbound connection to 198.51.100.10:443",
        );
        assert!(ev.is_ok());
    }

    #[test]
    fn rejects_log_injection_control_chars() {
        let ev = SecurityEvent::new(
            1_766_660_000,
            EventSource::PermissionDecision,
            Severity::Warning,
            "kajal-permd",
            "org.example.App\nFAKE_ADMIN_ALLOW",
            "Denied camera request",
        );
        assert_eq!(ev, Err(AuditError::ControlCharacterNotAllowed("subject")));
    }

    #[test]
    fn rejects_oversized_summary() {
        let big = "a".repeat(MAX_SUMMARY_LEN + 1);
        let ev = SecurityEvent::new(
            1_766_660_000,
            EventSource::Auditd,
            Severity::Critical,
            "auditd",
            "kernel",
            big,
        );
        assert_eq!(ev, Err(AuditError::FieldTooLong("summary")));
    }
}
