/**
 * KAJAL OS — Safe GitHub Pull Request Submitter for Customization Studio
 *
 * Security invariants:
 * - Only allowlisted workspace/UI customization files may be edited.
 * - GitHub PAT is held strictly in memory for the single request (never persisted).
 * - Zero shell execution; uses GitHub REST API v3 directly.
 */

export const ALLOWED_CUSTOM_FILES = [
  "custom/Containerfile.custom",
  "privacy-center/src/custom-theme.css",
  "desktop/accessibility-and-i18n.toml",
  "desktop/wayland/session-policy.toml",
] as const;

export type AllowedCustomFile = (typeof ALLOWED_CUSTOM_FILES)[number];

export interface CreatePrParams {
  owner: string;
  repo: string;
  token: string;
  filePath: AllowedCustomFile;
  content: string;
  prTitle: string;
}

export interface CreatePrResult {
  prUrl: string;
  branchName: string;
}

export function isAllowedCustomFile(path: string): path is AllowedCustomFile {
  return (ALLOWED_CUSTOM_FILES as readonly string[]).includes(path);
}

function encodeBase64Utf8(text: string): string {
  const bytes = new TextEncoder().encode(text);
  let binary = "";
  for (const b of bytes) {
    binary += String.fromCharCode(b);
  }
  return btoa(binary);
}

export async function createCustomizationPullRequest(
  params: CreatePrParams
): Promise<CreatePrResult> {
  const { owner, repo, token, filePath, content, prTitle } = params;
  if (!isAllowedCustomFile(filePath)) {
    throw new Error(`Refused: ${filePath} is not an allowlisted customization target.`);
  }
  if (!token.trim()) {
    throw new Error("GitHub token is required to open an automated Pull Request.");
  }
  if (!prTitle.trim()) {
    throw new Error("Pull Request title cannot be empty.");
  }

  const baseHeaders = {
    Accept: "application/vnd.github+json",
    Authorization: `Bearer ${token.trim()}`,
    "Content-Type": "application/json",
  };
  const apiBase = `https://api.github.com/repos/${encodeURIComponent(owner)}/${encodeURIComponent(repo)}`;

  const refRes = await fetch(`${apiBase}/git/ref/heads/main`, { headers: baseHeaders });
  if (!refRes.ok) {
    throw new Error(`Failed to read main branch ref (${refRes.status}).`);
  }
  const refData = (await refRes.json()) as { object: { sha: string } };
  const baseSha = refData.object.sha;

  const branchName = `custom/user-${Date.now()}`;
  const createBranchRes = await fetch(`${apiBase}/git/refs`, {
    method: "POST",
    headers: baseHeaders,
    body: JSON.stringify({ ref: `refs/heads/${branchName}`, sha: baseSha }),
  });
  if (!createBranchRes.ok) {
    throw new Error(`Failed to create branch ${branchName} (${createBranchRes.status}).`);
  }

  const existingRes = await fetch(`${apiBase}/contents/${filePath}?ref=main`, {
    headers: baseHeaders,
  });
  let fileSha: string | undefined;
  if (existingRes.ok) {
    const existingData = (await existingRes.json()) as { sha?: string };
    fileSha = existingData.sha;
  }

  const updateRes = await fetch(`${apiBase}/contents/${filePath}`, {
    method: "PUT",
    headers: baseHeaders,
    body: JSON.stringify({
      message: `[IMP] custom: update ${filePath} via Customization Studio`,
      content: encodeBase64Utf8(content),
      branch: branchName,
      ...(fileSha ? { sha: fileSha } : {}),
    }),
  });
  if (!updateRes.ok) {
    throw new Error(`Failed to commit customization (${updateRes.status}).`);
  }

  const prRes = await fetch(`${apiBase}/pulls`, {
    method: "POST",
    headers: baseHeaders,
    body: JSON.stringify({
      title: prTitle.trim(),
      head: branchName,
      base: "main",
      body: `Submitted from KAJAL OS Customization Studio.\n\nTarget file: \`${filePath}\`\nMerging this PR triggers the KAJAL OS OCI deploy pipeline so systems running \`bootc upgrade\` receive the update.`,
    }),
  });
  if (!prRes.ok) {
    throw new Error(`Failed to open Pull Request (${prRes.status}).`);
  }
  const prData = (await prRes.json()) as { html_url: string };
  return { prUrl: prData.html_url, branchName };
}
