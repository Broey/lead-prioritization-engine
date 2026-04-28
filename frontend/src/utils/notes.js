function normalizePart(value) {
  return String(value || "")
    .trim()
    .toLowerCase()
    .replace(/\s+/g, " ");
}

function leadIdentityParts(lead) {
  const email = normalizePart(lead?.email);
  if (email) {
    return [`email:${email}`];
  }

  const name = normalizePart(lead?.name || `${lead?.first_name || ""} ${lead?.last_name || ""}`);
  const company = normalizePart(lead?.company || lead?.company_name);
  return [`name:${name || "unknown"}`, `company:${company || "unknown"}`];
}

function simpleHash(text) {
  let hash = 0;
  for (let index = 0; index < text.length; index += 1) {
    hash = (hash * 31 + text.charCodeAt(index)) >>> 0;
  }
  return hash.toString(36);
}

function storageAvailable() {
  return typeof window !== "undefined" && typeof window.localStorage !== "undefined";
}

export function buildLeadNoteKey(lead) {
  if (!lead) return "";
  return `bdr-notes:lead:${leadIdentityParts(lead).join("|")}`;
}

export function buildBatchNotesKey({ profile, source, fullWorklist }) {
  const profilePart = normalizePart(profile || "unknown");
  const sourcePart = source?.using_demo_data ? `demo:${profilePart}` : normalizePart(source?.label || "uploaded-batch");
  const identities = (fullWorklist || []).map((lead) => leadIdentityParts(lead).join("|")).join("||");
  const signature = simpleHash(`${sourcePart}:${identities}:${fullWorklist?.length || 0}`);
  return `bdr-notes:batch:${profilePart}:${signature}`;
}

export function loadStoredNote(key) {
  if (!key || !storageAvailable()) return "";
  return window.localStorage.getItem(key) || "";
}

export function persistStoredNote(key, value) {
  if (!key || !storageAvailable()) return;
  const nextValue = String(value || "");
  if (!nextValue.trim()) {
    window.localStorage.removeItem(key);
    return;
  }
  window.localStorage.setItem(key, nextValue);
}

export async function copyText(text) {
  const value = String(text || "");
  if (!value.trim()) return false;

  if (typeof navigator !== "undefined" && navigator.clipboard?.writeText) {
    await navigator.clipboard.writeText(value);
    return true;
  }

  if (typeof document === "undefined") return false;

  const textarea = document.createElement("textarea");
  textarea.value = value;
  textarea.setAttribute("readonly", "");
  textarea.style.position = "absolute";
  textarea.style.left = "-9999px";
  document.body.appendChild(textarea);
  textarea.select();
  const copied = document.execCommand("copy");
  document.body.removeChild(textarea);
  return copied;
}
