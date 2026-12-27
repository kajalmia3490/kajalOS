import { useState } from "react";
import { CustomizationPanel } from "./CustomizationPanel";
import { deriveRecommendations } from "./recommendations";
import {
  EMPTY_UNCONNECTED_SNAPSHOT,
  type DashboardSectionId,
  type SecurityEventRecord,
  type SystemSnapshot,
} from "./types";

const SECTIONS: { id: DashboardSectionId; label: string }[] = [
  { id: "overview", label: "1. Security Overview" },
  { id: "permissions", label: "2. Application Permissions" },
  { id: "network", label: "3. Network Activity" },
  { id: "camera", label: "4. Camera Activity" },
  { id: "microphone", label: "5. Microphone Activity" },
  { id: "files", label: "6. File Access History" },
  { id: "encryption", label: "7. Encryption Status" },
  { id: "firewall", label: "8. Firewall Status" },
  { id: "integrity", label: "9. System Integrity" },
  { id: "events", label: "10. Security Events" },
  { id: "settings", label: "11. Privacy Settings" },
  { id: "recommendations", label: "12. Security Recommendations" },
  { id: "customize", label: "13. Customization Studio" },
];

declare global {
  interface Window {
    __KAJAL_SNAPSHOT__?: SystemSnapshot;
  }
}

function EventTable({
  events,
  emptyMessage,
}: {
  events: SecurityEventRecord[];
  emptyMessage: string;
}) {
  if (events.length === 0) {
    return <p className="muted">{emptyMessage}</p>;
  }
  return (
    <table className="data-table">
      <thead>
        <tr>
          <th>UTC</th>
          <th>Severity</th>
          <th>Component</th>
          <th>Subject</th>
          <th>Summary</th>
        </tr>
      </thead>
      <tbody>
        {events.map((ev, idx) => (
          <tr key={`${ev.timestampUtcSec}-${idx}`}>
            <td>{new Date(ev.timestampUtcSec * 1000).toISOString()}</td>
            <td>{ev.severity}</td>
            <td>{ev.component}</td>
            <td>{ev.subject}</td>
            <td>{ev.summary}</td>
          </tr>
        ))}
      </tbody>
    </table>
  );
}

export function App() {
  const [active, setActive] = useState<DashboardSectionId>("overview");
  const snapshot: SystemSnapshot = window.__KAJAL_SNAPSHOT__ ?? EMPTY_UNCONNECTED_SNAPSHOT;
  const recommendations = deriveRecommendations(snapshot);

  return (
    <div className="shell">
      <aside className="sidebar" aria-label="Privacy Center Navigation">
        <div className="brand">
          <strong>KAJAL OS</strong>
          <span className="subtitle">Privacy &amp; Security Center</span>
        </div>
        <nav>
          {SECTIONS.map((s) => (
            <button
              key={s.id}
              type="button"
              className={active === s.id ? "nav-item active" : "nav-item"}
              aria-current={active === s.id ? "page" : undefined}
              onClick={() => setActive(s.id)}
            >
              {s.label}
            </button>
          ))}
        </nav>
      </aside>

      <main className="content" tabIndex={-1}>
        {!snapshot.bridgeConnected && (
          <div className="banner-warn" role="status">
            Live privileged daemon bridge is not connected. Showing real{" "}
            <code>unavailable</code> states only — no simulated metrics.
          </div>
        )}

        {active === "overview" && (
          <section aria-labelledby="h-overview">
            <h1 id="h-overview">Security Overview</h1>
            <div className="grid">
              <div className="card">
                <h2>SELinux MAC</h2>
                <p className="stat">{snapshot.selinux.status}</p>
              </div>
              <div className="card">
                <h2>Firewall (nftables)</h2>
                <p className="stat">{snapshot.firewall_nft_kajal.status}</p>
              </div>
              <div className="card">
                <h2>Immutable Base (bootc)</h2>
                <p className="stat">{snapshot.bootc.status}</p>
              </div>
              <div className="card">
                <h2>Root Encryption</h2>
                <p className="stat">{snapshot.root_encryption.status}</p>
              </div>
              <div className="card">
                <h2>UEFI Secure Boot</h2>
                <p className="stat">{snapshot.secure_boot.status}</p>
              </div>
              <div className="card">
                <h2>USBGuard</h2>
                <p className="stat">{snapshot.usbguard.status}</p>
              </div>
            </div>
          </section>
        )}

        {active === "permissions" && (
          <section aria-labelledby="h-perm">
            <h1 id="h-perm">Application Permissions</h1>
            {snapshot.permissions.length === 0 ? (
              <p className="muted">
                No active per-app overrides loaded from kajal-permd (default posture: deny / ask every time).
              </p>
            ) : (
              <table className="data-table">
                <thead>
                  <tr>
                    <th>Application</th>
                    <th>Permission</th>
                    <th>Mode</th>
                  </tr>
                </thead>
                <tbody>
                  {snapshot.permissions.map((p, idx) => (
                    <tr key={`${p.appId}-${p.permission}-${idx}`}>
                      <td>{p.appId}</td>
                      <td>{p.permission}</td>
                      <td>{p.mode}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            )}
          </section>
        )}

        {active === "network" && (
          <section aria-labelledby="h-net">
            <h1 id="h-net">Network Activity</h1>
            <EventTable
              events={snapshot.networkEvents}
              emptyMessage="No live network events available (requires kajal-netd / nftables log feed)."
            />
          </section>
        )}

        {active === "camera" && (
          <section aria-labelledby="h-cam">
            <h1 id="h-cam">Camera Activity</h1>
            <EventTable
              events={snapshot.cameraEvents}
              emptyMessage="No live camera portal events recorded."
            />
          </section>
        )}

        {active === "microphone" && (
          <section aria-labelledby="h-mic">
            <h1 id="h-mic">Microphone Activity</h1>
            <EventTable
              events={snapshot.microphoneEvents}
              emptyMessage="No live PipeWire microphone events recorded."
            />
          </section>
        )}

        {active === "files" && (
          <section aria-labelledby="h-files">
            <h1 id="h-files">File Access History</h1>
            <EventTable
              events={snapshot.fileAccessEvents}
              emptyMessage="No portal file-chooser grants recorded."
            />
          </section>
        )}

        {active === "encryption" && (
          <section aria-labelledby="h-enc">
            <h1 id="h-enc">Encryption Status</h1>
            <p>Status: <strong>{snapshot.root_encryption.status}</strong></p>
            <p className="muted">
              Encrypted block device detected:{" "}
              {snapshot.root_encryption.encrypted_device_detected === null
                ? "unavailable"
                : String(snapshot.root_encryption.encrypted_device_detected)}
            </p>
          </section>
        )}

        {active === "firewall" && (
          <section aria-labelledby="h-fw">
            <h1 id="h-fw">Firewall Status</h1>
            <p>Policy status: <strong>{snapshot.firewall_nft_kajal.status}</strong></p>
            <p>Input drop policy: {String(snapshot.firewall_nft_kajal.input_drop ?? "unavailable")}</p>
            <p>Output policy: {snapshot.firewall_nft_kajal.output_policy ?? "unavailable"}</p>
          </section>
        )}

        {active === "integrity" && (
          <section aria-labelledby="h-int">
            <h1 id="h-int">System Integrity</h1>
            <p>Bootc image: {snapshot.bootc.image ?? "unavailable"}</p>
            <p>Digest: <code>{snapshot.bootc.digest ?? "unavailable"}</code></p>
            <p>Secure Boot: {snapshot.secure_boot.status}</p>
            <p>SELinux mode: {snapshot.selinux.mode ?? "unavailable"}</p>
          </section>
        )}

        {active === "events" && (
          <section aria-labelledby="h-ev">
            <h1 id="h-ev">Security Events</h1>
            <EventTable
              events={snapshot.securityEvents}
              emptyMessage="No security events recorded from kajal-auditd."
            />
          </section>
        )}

        {active === "settings" && (
          <section aria-labelledby="h-set">
            <h1 id="h-set">Privacy Settings</h1>
            <p>
              Optional Telemetry:{" "}
              <strong>{snapshot.telemetryOptIn ? "Opted In" : "Disabled (Default)"}</strong>
            </p>
            <p className="muted">
              KAJAL OS disables telemetry by default. Privileged settings require Polkit authentication.
            </p>
          </section>
        )}

        {active === "recommendations" && (
          <section aria-labelledby="h-rec">
            <h1 id="h-rec">Security Recommendations</h1>
            <ul className="rec-list">
              {recommendations.map((r) => (
                <li key={r.id} className={`rec-item rec-${r.severity}`}>
                  <strong>{r.title}</strong>
                  <p>{r.detail}</p>
                </li>
              ))}
            </ul>
          </section>
        )}

        {active === "customize" && <CustomizationPanel />}
      </main>
    </div>
  );
}
export default App;
