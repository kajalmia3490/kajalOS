/**
 * KAJAL OS Privacy & Security Center Types
 * Invariant: Never represent simulated or hardcoded "OK" protection metrics.
 * Unconnected subsystems MUST report status: "unavailable".
 */

export type SubsystemStatus =
  | "enforcing"
  | "not_enforcing"
  | "active"
  | "lockdown"
  | "weak"
  | "immutable_bootc"
  | "enabled"
  | "disabled"
  | "detected"
  | "not_detected"
  | "readonly"
  | "readwrite"
  | "unavailable"
  | "unknown"
  | "parse_error"
  | "unreadable"
  | "not_separate_mount"
  | "inactive_or_unavailable";

export interface PermissionRecord {
  appId: string;
  permission:
    | "camera"
    | "microphone"
    | "location"
    | "filesystem"
    | "network"
    | "bluetooth"
    | "usb"
    | "screen_recording"
    | "clipboard";
  mode: "allow" | "deny" | "ask_every_time" | "temporary";
  expiresAtUtcSec?: number;
}

export interface SecurityEventRecord {
  timestampUtcSec: number;
  source: string;
  severity: "info" | "notice" | "warning" | "critical";
  component: string;
  subject: string;
  summary: string;
}

export interface SystemSnapshot {
  schema_version: string;
  os: string;
  bridgeConnected: boolean;
  selinux: { status: SubsystemStatus; mode: string | null };
  firewall_nft_kajal: {
    status: SubsystemStatus;
    input_drop: boolean | null;
    output_policy: string | null;
  };
  bootc: {
    status: SubsystemStatus;
    image: string | null;
    digest: string | null;
  };
  secure_boot: { status: SubsystemStatus; enabled: boolean | null };
  root_encryption: {
    status: SubsystemStatus;
    encrypted_device_detected: boolean | null;
  };
  usr_mount: { status: SubsystemStatus; readonly: boolean | null };
  usbguard: { status: SubsystemStatus };
  telemetryOptIn: boolean;
  permissions: PermissionRecord[];
  networkEvents: SecurityEventRecord[];
  cameraEvents: SecurityEventRecord[];
  microphoneEvents: SecurityEventRecord[];
  fileAccessEvents: SecurityEventRecord[];
  securityEvents: SecurityEventRecord[];
}

export const EMPTY_UNCONNECTED_SNAPSHOT: SystemSnapshot = {
  schema_version: "1.0.0",
  os: "disconnected",
  bridgeConnected: false,
  selinux: { status: "unavailable", mode: null },
  firewall_nft_kajal: { status: "unavailable", input_drop: null, output_policy: null },
  bootc: { status: "unavailable", image: null, digest: null },
  secure_boot: { status: "unavailable", enabled: null },
  root_encryption: { status: "unavailable", encrypted_device_detected: null },
  usr_mount: { status: "unavailable", readonly: null },
  usbguard: { status: "inactive_or_unavailable" },
  telemetryOptIn: false,
  permissions: [],
  networkEvents: [],
  cameraEvents: [],
  microphoneEvents: [],
  fileAccessEvents: [],
  securityEvents: [],
};

export type DashboardSectionId =
  | "overview"
  | "permissions"
  | "network"
  | "camera"
  | "microphone"
  | "files"
  | "encryption"
  | "firewall"
  | "integrity"
  | "events"
  | "settings"
  | "recommendations"
  | "customize";
