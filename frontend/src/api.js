const API_BASE = "http://127.0.0.1:8000";

async function request(path, options = {}) {
  const hasBody = options.body !== undefined;
  const isForm = typeof FormData !== "undefined" && hasBody && options.body instanceof FormData;
  const headers = isForm ? {} : { "Content-Type": "application/json" };

  const response = await fetch(`${API_BASE}${path}`, {
    headers,
    ...options,
  });

  if (!response.ok) {
    throw new Error(`Request failed: ${response.status}`);
  }

  return response.json();
}

export function fetchProfile() {
  return request("/api/publisher-profile");
}

export function updateProfile(payload) {
  return request("/api/publisher-profile", {
    method: "PUT",
    body: JSON.stringify(payload),
  });
}

export function fetchPublisherSlack() {
  return request("/api/publisher-slack");
}

export function createPublisherSlackMessage(message, author = "Publisher") {
  return request("/api/publisher-slack/messages", {
    method: "POST",
    body: JSON.stringify({ message, author }),
  });
}

export function fetchCampaigns() {
  return request("/api/campaigns");
}

export function toggleChecklist(campaignId, itemId, completed) {
  return request(`/api/campaigns/${campaignId}/checklist`, {
    method: "PATCH",
    body: JSON.stringify({ item_id: itemId, completed }),
  });
}

export function createIntegrationUpdate(campaignId, message, author = "Publisher") {
  return request(`/api/campaigns/${campaignId}/integrations/updates`, {
    method: "POST",
    body: JSON.stringify({ message, author }),
  });
}

export function createComplianceUpdate(campaignId, message, author = "Publisher") {
  return request(`/api/campaigns/${campaignId}/compliance/updates`, {
    method: "POST",
    body: JSON.stringify({ message, author }),
  });
}

export function uploadComplianceFile(campaignId, file) {
  const body = new FormData();
  body.append("file", file);
  return request(`/api/campaigns/${campaignId}/compliance/files`, {
    method: "POST",
    body,
  });
}
