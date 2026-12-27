import { useState } from "react";
import {
  ALLOWED_CUSTOM_FILES,
  createCustomizationPullRequest,
  type AllowedCustomFile,
} from "./githubPr";

const STARTER_TEMPLATES: Record<AllowedCustomFile, string> = {
  "privacy-center/src/custom-theme.css": `:root {
  --kajal-bg: #0f141b;
  --kajal-panel: #141b24;
  --kajal-card: #161e29;
  --kajal-border: #263140;
  --kajal-accent: #3b82f6;
  --kajal-text: #e6edf3;
  --kajal-muted: #93a4b8;
}`,
  "custom/Containerfile.custom": `ARG UPSTREAM_IMAGE=ghcr.io/kajalmia3490/kajal-os:latest
FROM \${UPSTREAM_IMAGE}

# Add your custom packages or workspace tools below:
# RUN dnf install -y neovim tmux htop && dnf clean all

RUN grep -q '^SELINUX=enforcing' /etc/selinux/config`,
  "desktop/accessibility-and-i18n.toml": `[locale]
default_lang = "en_US.UTF-8"
supported_keyboards = ["us", "gb", "de", "fr", "es", "jp", "bd"]
timezone_database = "iana"

[accessibility]
screen_reader = "orca"
at_spi_enabled = true
high_contrast_available = true
keyboard_navigation_required = true
reduced_motion_respected = true

[power]
default_profile = "balanced"
battery_profile = "power-saver"`,
  "desktop/wayland/session-policy.toml": `[session]
wayland_only = true
enable_x11_session = false
enable_xwayland_by_default = false

[portals]
require_portal_for_camera = true
require_portal_for_screencast = true
require_portal_for_filechooser = true
require_portal_for_clipboard = true`,
};

export function CustomizationPanel() {
  const [selectedFile, setSelectedFile] = useState<AllowedCustomFile>(
    "privacy-center/src/custom-theme.css"
  );
  const [code, setCode] = useState<string>(
    STARTER_TEMPLATES["privacy-center/src/custom-theme.css"]
  );
  const [owner, setOwner] = useState("kajalmia3490");
  const [repo, setRepo] = useState("kajalOS");
  const [prTitle, setPrTitle] = useState("[IMP] custom: personalize KAJAL OS workspace");
  // Token is stored strictly in memory for the current action — never persisted to localStorage.
  const [token, setToken] = useState("");
  const [statusMsg, setStatusMsg] = useState<string | null>(null);
  const [prUrl, setPrUrl] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  function handleFileChange(nextFile: AllowedCustomFile) {
    setSelectedFile(nextFile);
    setCode(STARTER_TEMPLATES[nextFile]);
    setStatusMsg(null);
    setPrUrl(null);
  }

  function applyLiveThemePreview() {
    if (selectedFile !== "privacy-center/src/custom-theme.css") {
      setStatusMsg("Live CSS preview applies when editing privacy-center/src/custom-theme.css.");
      return;
    }
    const styleId = "kajal-live-custom-theme";
    let el = document.getElementById(styleId) as HTMLStyleElement | null;
    if (!el) {
      el = document.createElement("style");
      el.id = styleId;
      document.head.appendChild(el);
    }
    el.textContent = code;
    setStatusMsg("Live theme preview applied to current workspace.");
  }

  async function handleSubmitPr() {
    setBusy(true);
    setStatusMsg(null);
    setPrUrl(null);
    try {
      const res = await createCustomizationPullRequest({
        owner,
        repo,
        token,
        filePath: selectedFile,
        content: code,
        prTitle,
      });
      setPrUrl(res.prUrl);
      setStatusMsg(
        `Pull Request created on branch ${res.branchName}. Once merged to main, CI deploys the updated OCI image for bootc upgrade.`
      );
      setToken("");
    } catch (err) {
      setStatusMsg(err instanceof Error ? err.message : "Failed to create Pull Request.");
    } finally {
      setBusy(false);
    }
  }

  const githubWebEditUrl = `https://github.com/${encodeURIComponent(owner)}/${encodeURIComponent(
    repo
  )}/edit/main/${selectedFile}`;

  return (
    <section aria-labelledby="h-custom">
      <h1 id="h-custom">Customization Studio (Workspace &amp; Interface)</h1>
      <p className="muted">
        Edit allowlisted workspace/UI files, preview theme changes live, and open a GitHub Pull
        Request. Merging the PR deploys an updated OCI image for{" "}
        <code>sudo bootc upgrade</code>.
      </p>

      <div className="custom-form">
        <label htmlFor="custom-file-select">
          <strong>Target File (Allowlisted):</strong>
        </label>
        <select
          id="custom-file-select"
          value={selectedFile}
          onChange={(e) => handleFileChange(e.target.value as AllowedCustomFile)}
        >
          {ALLOWED_CUSTOM_FILES.map((f) => (
            <option key={f} value={f}>
              {f}
            </option>
          ))}
        </select>

        <label htmlFor="custom-code-editor">
          <strong>Code / Configuration Editor:</strong>
        </label>
        <textarea
          id="custom-code-editor"
          className="code-editor"
          rows={12}
          value={code}
          onChange={(e) => setCode(e.target.value)}
          spellCheck={false}
        />

        <div className="btn-row">
          <button type="button" className="btn" onClick={applyLiveThemePreview}>
            Preview Theme Live
          </button>
          <a className="btn btn-secondary" href={githubWebEditUrl} target="_blank" rel="noreferrer">
            Open in GitHub Web PR Editor
          </a>
        </div>

        <hr className="divider" />

        <h2>Automated GitHub Pull Request</h2>
        <div className="grid">
          <label>
            Owner
            <input value={owner} onChange={(e) => setOwner(e.target.value)} />
          </label>
          <label>
            Repository
            <input value={repo} onChange={(e) => setRepo(e.target.value)} />
          </label>
          <label>
            Pull Request Title
            <input value={prTitle} onChange={(e) => setPrTitle(e.target.value)} />
          </label>
          <label>
            GitHub Token (memory-only, not saved)
            <input
              type="password"
              value={token}
              onChange={(e) => setToken(e.target.value)}
              placeholder="ghp_... or github_pat_..."
            />
          </label>
        </div>

        <div className="btn-row">
          <button
            type="button"
            className="btn"
            disabled={busy}
            onClick={() => void handleSubmitPr()}
          >
            {busy ? "Creating Pull Request..." : "Submit Auto Pull Request"}
          </button>
        </div>

        {statusMsg && (
          <div className="banner-warn" role="status">
            {statusMsg}
            {prUrl && (
              <div>
                <a href={prUrl} target="_blank" rel="noreferrer">
                  View Pull Request: {prUrl}
                </a>
              </div>
            )}
          </div>
        )}
      </div>
    </section>
  );
}
