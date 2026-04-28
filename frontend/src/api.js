const API_BASE = import.meta.env.VITE_API_BASE || "http://127.0.0.1:8000";

async function readJson(response) {
  if (!response.ok) {
    let message = `Request failed with status ${response.status}`;
    try {
      const body = await response.json();
      message = body.detail || message;
    } catch {
      // Keep the generic message when the response is not JSON.
    }
    throw new Error(message);
  }
  return response.json();
}

export async function getDemo(profile) {
  const response = await fetch(`${API_BASE}/api/demo?profile=${encodeURIComponent(profile)}`);
  return readJson(response);
}

export async function scoreBatch({ profile, file, assumptions }) {
  const form = new FormData();
  form.append("profile", profile);
  Object.entries(assumptions || {}).forEach(([key, value]) => {
    if (value !== "" && value !== null && value !== undefined) {
      form.append(key, value);
    }
  });
  if (file) {
    form.append("file", file);
  }

  const response = await fetch(`${API_BASE}/api/score`, {
    method: "POST",
    body: form,
  });
  return readJson(response);
}

export async function generateCallPlan(fullWorklist) {
  const response = await fetch(`${API_BASE}/api/call-plan`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ full_worklist: fullWorklist }),
  });
  return readJson(response);
}
