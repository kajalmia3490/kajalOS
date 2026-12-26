import type { SystemSnapshot } from "./types";

export interface Recommendation {
  id: string;
  severity: "info" | "warning" | "critical";
  title: string;
  detail: string;
}

/**
 * Derives security recommendations strictly from verified live state.
 * Never invents scores or claims protection for unverified subsystems.
 */
export function deriveRecommendations(snapshot: SystemSnapshot): Recommendation[] {
  const recs: Recommendation[] = [];

  if (!snapshot.bridgeConnected) {
    recs.push({
      id: "bridge-disconnected",
      severity: "warning",
      title: "Live privileged daemon bridge not connected",
      detail:
        "Displaying unverified/unavailable status only. Launch inside KAJAL OS desktop shell with Unix socket IPC to inspect live telemetry.",
    });
    return recs;
  }

  if (snapshot.selinux.status !== "enforcing") {
    recs.push({
      id: "selinux-not-enforcing",
      severity: "critical",
      title: "SELinux is not in Enforcing mode",
      detail: `Observed SELinux state: ${snapshot.selinux.status}. Mandatory Access Control must be Enforcing.`,
    });
  }

  if (snapshot.firewall_nft_kajal.status === "unavailable" || snapshot.firewall_nft_kajal.status === "weak") {
    recs.push({
      id: "firewall-inactive",
      severity: "critical",
      title: "KAJAL nftables default-deny policy is not active",
      detail: `Observed firewall state: ${snapshot.firewall_nft_kajal.status}. Enable kajal-nftables.service.`,
    });
  }

  if (snapshot.root_encryption.encrypted_device_detected === false) {
    recs.push({
      id: "fde-not-detected",
      severity: "warning",
      title: "LUKS2 full disk encryption not detected on root",
      detail: "Data at rest is not protected by dm-crypt/LUKS2 on this volume.",
    });
  }

  if (snapshot.secure_boot.enabled === false) {
    recs.push({
      id: "secure-boot-disabled",
      severity: "warning",
      title: "UEFI Secure Boot is disabled",
      detail: "Enable Secure Boot and enroll KAJAL OS keys to verify the boot chain.",
    });
  }

  if (recs.length === 0) {
    recs.push({
      id: "verified-baseline",
      severity: "info",
      title: "Verified core controls active",
      detail: "SELinux enforcing, nftables active, and no unmitigated baseline gaps reported.",
    });
  }

  return recs;
}
