const API_BASE = "http://127.0.0.1:8000";
const TOKEN_KEY = "portal_auth_token";

function getToken() {
  return localStorage.getItem(TOKEN_KEY) || "";
}

export function saveToken(token) {
  if (token) {
    localStorage.setItem(TOKEN_KEY, token);
  } else {
    localStorage.removeItem(TOKEN_KEY);
  }
}

async function request(path, options = {}) {
  const hasBody = options.body !== undefined;
  const isForm = typeof FormData !== "undefined" && hasBody && options.body instanceof FormData;
  const headers = isForm ? {} : { "Content-Type": "application/json" };
  const token = getToken();
  if (token) {
    headers.Authorization = `Bearer ${token}`;
  }

  const response = await fetch(`${API_BASE}${path}`, {
    headers,
    ...options,
  });

  if (!response.ok) {
    let detail = "";
    try {
      const payload = await response.json();
      detail = payload.detail ? `: ${payload.detail}` : "";
    } catch {
      detail = "";
    }
    throw new Error(`Request failed: ${response.status}${detail}`);
  }

  return response.json();
}

export function login(email, password) {
  return request("/api/auth/login", {
    method: "POST",
    body: JSON.stringify({ email, password }),
  });
}

export function fetchMe() {
  return request("/api/auth/me");
}

export function fetchProfile(publisherId = "") {
  const suffix = publisherId ? `?publisher_id=${encodeURIComponent(publisherId)}` : "";
  return request(`/api/publisher-profile${suffix}`);
}

export function updateProfile(payload) {
  return request("/api/publisher-profile", {
    method: "PUT",
    body: JSON.stringify(payload),
  });
}

export function fetchPublisherSlack(publisherId = "") {
  const suffix = publisherId ? `?publisher_id=${encodeURIComponent(publisherId)}` : "";
  return request(`/api/publisher-slack${suffix}`);
}

export function createPublisherSlackMessage(publisherId, message) {
  return request(`/api/publisher-slack/messages?publisher_id=${encodeURIComponent(publisherId)}`, {
    method: "POST",
    body: JSON.stringify({ message }),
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

export function createIntegrationUpdate(campaignId, message) {
  return request(`/api/campaigns/${campaignId}/integrations/updates`, {
    method: "POST",
    body: JSON.stringify({ message }),
  });
}

export function createComplianceUpdate(campaignId, message) {
  return request(`/api/campaigns/${campaignId}/compliance/updates`, {
    method: "POST",
    body: JSON.stringify({ message }),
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

export function fetchUsers() {
  return request("/api/admin/users");
}

export function createAdminUser(payload) {
  return request("/api/admin/admin-users", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export function createPortalUser(payload) {
  return request("/api/admin/users", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export function fetchPublishers() {
  return request("/api/admin/publishers");
}

export function createPublisher(payload) {
  return request("/api/admin/publishers", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export function createCampaign(publisherId, payload) {
  return request(`/api/admin/publishers/${publisherId}/campaigns`, {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export function fetchSyncStatus() {
  return request("/api/admin/sync/status");
}

export function runSync() {
  return request("/api/admin/sync/run", {
    method: "POST",
  });
}
