import { useEffect, useMemo, useState } from "react";
import {
  createAdminUser,
  createCampaign,
  createComplianceUpdate,
  createIntegrationUpdate,
  createPortalUser,
  createPublisher,
  createPublisherSlackMessage,
  fetchCampaigns,
  fetchMe,
  fetchProfile,
  fetchPublisherSlack,
  fetchPublishers,
  fetchSyncStatus,
  fetchUsers,
  login,
  runSync,
  saveToken,
  toggleChecklist,
  updateProfile,
  uploadComplianceFile,
} from "./api";

const ROUTES = {
  HOME: "home",
  PROFILE: "profile",
  SLACK: "slack",
  ADMIN: "admin",
};

function formatDate(value) {
  return new Date(value).toLocaleString();
}

function formatBytes(bytes) {
  if (bytes < 1024) return `${bytes} B`;
  if (bytes < 1024 * 1024) return `${Math.round(bytes / 1024)} KB`;
  return `${(bytes / (1024 * 1024)).toFixed(1)} MB`;
}

function checklistProgress(checklist) {
  if (!checklist.length) return 0;
  const done = checklist.filter((item) => item.completed).length;
  return Math.round((done / checklist.length) * 100);
}

function parseHash() {
  const raw = window.location.hash.replace(/^#\/?/, "");
  if (!raw) return { page: ROUTES.HOME };

  const parts = raw.split("/").filter(Boolean);

  if (parts[0] === ROUTES.HOME) return { page: ROUTES.HOME };
  if (parts[0] === ROUTES.PROFILE) return { page: ROUTES.PROFILE };
  if (parts[0] === ROUTES.SLACK) return { page: ROUTES.SLACK };
  if (parts[0] === ROUTES.ADMIN) return { page: ROUTES.ADMIN };

  if (parts[0] === "campaign" && parts[1]) {
    if (parts[2] === "integrations" || parts[2] === "compliance") {
      return { page: "ticket", campaignId: parts[1], ticketType: parts[2] };
    }
    return { page: "campaign", campaignId: parts[1] };
  }

  return { page: ROUTES.HOME };
}

function go(path) {
  window.location.hash = path;
}

function statusLabel(status) {
  const map = {
    not_started: "Not Started",
    in_progress: "In Progress",
    requires_response: "Requires Response",
    blocked: "Blocked",
    completed: "Completed",
  };
  return map[status] || status;
}

function MessageComposer({ placeholder, onSend }) {
  const [message, setMessage] = useState("");

  async function handleSubmit(event) {
    event.preventDefault();
    const trimmed = message.trim();
    if (!trimmed) return;
    await onSend(trimmed);
    setMessage("");
  }

  return (
    <form className="composer" onSubmit={handleSubmit}>
      <textarea
        value={message}
        onChange={(event) => setMessage(event.target.value)}
        placeholder={placeholder}
      />
      <button type="submit">Send message</button>
    </form>
  );
}

function LoginPage({ onLogin, error }) {
  const [email, setEmail] = useState("admin@portal.local");
  const [password, setPassword] = useState("admin123");
  const [loading, setLoading] = useState(false);

  async function handleSubmit(event) {
    event.preventDefault();
    setLoading(true);
    await onLogin(email, password);
    setLoading(false);
  }

  return (
    <main className="app-shell auth-shell">
      <section className="card auth-card">
        <h1>Publisher Portal</h1>
        <p className="muted">Sign in with a seeded account (admin or publisher).</p>
        <form className="form-grid single-col" onSubmit={handleSubmit}>
          <label>
            Email
            <input value={email} onChange={(event) => setEmail(event.target.value)} required />
          </label>
          <label>
            Password
            <input type="password" value={password} onChange={(event) => setPassword(event.target.value)} required />
          </label>
          <button type="submit" className="primary" disabled={loading}>{loading ? "Signing in..." : "Sign in"}</button>
        </form>
        <small className="muted">Admin: admin@portal.local / admin123 | Publisher: publisher@acme.local / publisher123</small>
        {error ? <small className="error-text">{error}</small> : null}
      </section>
    </main>
  );
}

function AppNav({ isAdmin, onLogout }) {
  return (
    <header className="topbar">
      <div className="brand">Publisher Portal MVP</div>
      <nav className="navlinks">
        <button onClick={() => go("/home")}>Home</button>
        {isAdmin ? <button onClick={() => go("/profile")}>Profile</button> : null}
        {isAdmin ? <button onClick={() => go("/slack")}>Slack</button> : null}
        {isAdmin ? <button onClick={() => go("/admin")}>Admin</button> : null}
        <button onClick={onLogout}>Logout</button>
      </nav>
    </header>
  );
}

function HomePage({ campaigns }) {
  return (
    <section className="section-stack">
      <div className="hero">
        <h1>Campaign Onboarding Home</h1>
        <p>Open a campaign to review threads and linked external tickets.</p>
      </div>
      <div className="card-grid">
        {campaigns.map((campaign) => (
          <article key={campaign.id} className="card interactive" onClick={() => go(`/campaign/${campaign.id}`)}>
            <h3>{campaign.name}</h3>
            <p className="muted">Checklist: {checklistProgress(campaign.checklist)}% complete</p>
            <div className="status-row">
              <span className="chip">Jira: {campaign.integration.jira_ticket_key}</span>
              <span className="chip">Monday: {campaign.compliance.monday_item_id}</span>
            </div>
            <small className="muted">Click to open campaign</small>
          </article>
        ))}
      </div>
    </section>
  );
}

function ProfilePage({ profile, onSave }) {
  const [draft, setDraft] = useState(profile);
  const [saving, setSaving] = useState(false);

  useEffect(() => {
    setDraft(profile);
  }, [profile]);

  async function handleSubmit(event) {
    event.preventDefault();
    setSaving(true);
    await onSave(draft);
    setSaving(false);
  }

  return (
    <section className="section-stack">
      <div className="hero">
        <h1>{profile.name}</h1>
        <p>Publisher profile managed by admins.</p>
      </div>
      <form className="card form-grid" onSubmit={handleSubmit}>
        <label>
          Legal Name
          <input value={draft.legal_name} onChange={(event) => setDraft({ ...draft, legal_name: event.target.value })} required />
        </label>
        <label>
          DBA
          <input value={draft.dba} onChange={(event) => setDraft({ ...draft, dba: event.target.value })} required />
        </label>
        <label>
          Jornaya Entity Code
          <input
            value={draft.jornaya_entity_code}
            onChange={(event) => setDraft({ ...draft, jornaya_entity_code: event.target.value })}
            required
          />
        </label>
        <label>
          POCs (comma-separated)
          <input
            value={draft.pocs.join(", ")}
            onChange={(event) => setDraft({ ...draft, pocs: event.target.value.split(",").map((item) => item.trim()).filter(Boolean) })}
          />
        </label>
        <label>
          Links (comma-separated)
          <input
            value={draft.links.join(", ")}
            onChange={(event) => setDraft({ ...draft, links: event.target.value.split(",").map((item) => item.trim()).filter(Boolean) })}
          />
        </label>
        <label>
          Info
          <input value={draft.info} onChange={(event) => setDraft({ ...draft, info: event.target.value })} />
        </label>
        <button type="submit" className="primary" disabled={saving}>{saving ? "Saving..." : "Save Changes"}</button>
      </form>
    </section>
  );
}

function CampaignPage({ campaign, isAdmin, onToggleChecklist }) {
  return (
    <section className="section-stack">
      <div className="hero">
        <h1>{campaign.name}</h1>
        <p>Access linked Jira and Monday tickets with synchronized conversation history.</p>
      </div>

      <article className="card">
        <h3>Checklist</h3>
        <div className="checklist">
          {campaign.checklist.map((item) => (
            <label key={item.id}>
              <input
                type="checkbox"
                checked={item.completed}
                disabled={!isAdmin}
                onChange={(event) => onToggleChecklist(campaign.id, item.id, event.target.checked)}
              />
              {item.label}
            </label>
          ))}
        </div>
      </article>

      <div className="card-grid two-up">
        <article className="card interactive" onClick={() => go(`/campaign/${campaign.id}/integrations`)}>
          <h3>Integrations Ticket</h3>
          <p className="muted"><a href={campaign.integration.jira_ticket_url} target="_blank" rel="noreferrer">{campaign.integration.jira_ticket_key}</a></p>
          <span className="chip">{statusLabel(campaign.integration.status)}</span>
        </article>

        <article className="card interactive" onClick={() => go(`/campaign/${campaign.id}/compliance`)}>
          <h3>Compliance Ticket</h3>
          <p className="muted"><a href={campaign.compliance.monday_item_url} target="_blank" rel="noreferrer">{campaign.compliance.monday_item_id}</a></p>
          <span className="chip">{statusLabel(campaign.compliance.status)}</span>
        </article>
      </div>
    </section>
  );
}

function TicketPage({ campaign, ticketType, isAdmin, onSendMessage, onUploadComplianceFile }) {
  const isIntegration = ticketType === "integrations";
  const title = isIntegration ? "Integrations" : "Compliance Approvals";
  const linkedId = isIntegration ? campaign.integration.jira_ticket_key : campaign.compliance.monday_item_id;
  const linkedUrl = isIntegration ? campaign.integration.jira_ticket_url : campaign.compliance.monday_item_url;
  const status = isIntegration ? campaign.integration.status : campaign.compliance.status;
  const messages = isIntegration ? campaign.integration.updates : campaign.compliance.updates;

  return (
    <section className="section-stack">
      <div className="hero hero-slim">
        <button className="back" onClick={() => go(`/campaign/${campaign.id}`)}>Back to campaign</button>
        <h1>{campaign.name} | {title} Ticket</h1>
        <p><a href={linkedUrl} target="_blank" rel="noreferrer">{linkedId}</a> | {statusLabel(status)}</p>
      </div>

      {isIntegration ? (
        <article className="card pinned">
          <h3>Description</h3>
          <p>{campaign.integration.description}</p>
        </article>
      ) : (
        <article className="card">
          <h3>Compliance Files</h3>
          {isAdmin ? (
            <label className="upload-box">
              <input
                type="file"
                onChange={(event) => {
                  const file = event.target.files?.[0];
                  if (file) onUploadComplianceFile(campaign.id, file);
                  event.target.value = "";
                }}
              />
              <span>Upload file</span>
            </label>
          ) : null}
          <div className="file-list">
            {campaign.compliance.attachments.length === 0 ? (
              <p className="muted">No files uploaded yet.</p>
            ) : (
              campaign.compliance.attachments.map((file) => (
                <article key={file.id} className="file-item">
                  <strong>{file.filename}</strong>
                  <small className="muted">{formatBytes(file.size_bytes)} | {formatDate(file.uploaded_at)}</small>
                </article>
              ))
            )}
          </div>
        </article>
      )}

      <article className="card">
        <h3>Messages</h3>
        <div className="thread">
          {messages.length === 0 ? (
            <p className="muted">No messages yet.</p>
          ) : (
            messages.map((item) => (
              <article key={item.id} className="message">
                <div className="message-top">
                  <strong>{item.author}</strong>
                  <span className="chip small">{item.source}</span>
                </div>
                <p>{item.message}</p>
                <small className="muted">{formatDate(item.created_at)}</small>
              </article>
            ))
          )}
        </div>
        <MessageComposer placeholder="Write an update..." onSend={onSendMessage} />
      </article>
    </section>
  );
}

function SlackPage({ slack, onSend }) {
  return (
    <section className="section-stack">
      <div className="hero">
        <h1>Slack</h1>
        <p>Connected channel with synced history.</p>
      </div>

      <article className="card">
        <p>
          Channel: {slack.channel_name} | <a href={slack.channel_url} target="_blank" rel="noreferrer">Open in Slack</a>
        </p>
        <div className="thread">
          {slack.thread.length === 0 ? (
            <p className="muted">No messages yet.</p>
          ) : (
            slack.thread.map((item) => (
              <article key={item.id} className="message">
                <div className="message-top">
                  <strong>{item.author}</strong>
                </div>
                <p>{item.message}</p>
                <small className="muted">{formatDate(item.created_at)}</small>
              </article>
            ))
          )}
        </div>
        <MessageComposer placeholder="Write a Slack update..." onSend={onSend} />
      </article>
    </section>
  );
}

function AdminPage({
  users,
  publishers,
  syncSummary,
  onCreateAdmin,
  onCreatePublisher,
  onCreateCampaign,
  onRunSync,
  onCreatePublisherUser,
}) {
  const [adminForm, setAdminForm] = useState({ email: "", display_name: "", password: "" });
  const [publisherForm, setPublisherForm] = useState({
    id: "",
    name: "",
    legal_name: "",
    dba: "",
    jornaya_entity_code: "",
    pocs: "",
    links: "",
    info: "",
    slack_channel_id: "",
    slack_channel_name: "",
    slack_channel_url: "",
  });
  const [campaignForm, setCampaignForm] = useState({
    publisher_id: "",
    id: "",
    name: "",
    start_date: "",
    jira_ticket_key: "",
    jira_ticket_url: "",
    monday_item_id: "",
    monday_item_url: "",
    integration_description: "",
  });
  const [publisherUserForm, setPublisherUserForm] = useState({
    email: "",
    display_name: "",
    password: "",
    publisher_id: "",
  });

  return (
    <section className="section-stack">
      <div className="hero">
        <h1>Admin Controls</h1>
        <p>Create admins, publishers, campaigns, and sync external systems.</p>
      </div>

      <article className="card">
        <h3>External Sync</h3>
        <div className="status-row">
          {syncSummary?.statuses?.map((item) => (
            <span key={item.provider} className="chip">{item.provider}: {item.status}</span>
          ))}
        </div>
        <small className="muted">Last sync: {syncSummary?.last_sync_at ? formatDate(syncSummary.last_sync_at) : "never"}</small>
        <button className="primary" onClick={onRunSync}>Run Sync Now</button>
      </article>

      <article className="card">
        <h3>Create Admin</h3>
        <form className="form-grid" onSubmit={async (event) => {
          event.preventDefault();
          await onCreateAdmin(adminForm);
          setAdminForm({ email: "", display_name: "", password: "" });
        }}>
          <label>Email<input value={adminForm.email} onChange={(event) => setAdminForm({ ...adminForm, email: event.target.value })} required /></label>
          <label>Name<input value={adminForm.display_name} onChange={(event) => setAdminForm({ ...adminForm, display_name: event.target.value })} required /></label>
          <label>Password<input type="password" value={adminForm.password} onChange={(event) => setAdminForm({ ...adminForm, password: event.target.value })} required /></label>
          <button type="submit" className="primary">Create Admin</button>
        </form>
      </article>

      <article className="card">
        <h3>Create Publisher Page</h3>
        <form className="form-grid" onSubmit={async (event) => {
          event.preventDefault();
          await onCreatePublisher({
            ...publisherForm,
            pocs: publisherForm.pocs.split(",").map((item) => item.trim()).filter(Boolean),
            links: publisherForm.links.split(",").map((item) => item.trim()).filter(Boolean),
          });
        }}>
          <label>Publisher ID<input value={publisherForm.id} onChange={(event) => setPublisherForm({ ...publisherForm, id: event.target.value })} required /></label>
          <label>Name<input value={publisherForm.name} onChange={(event) => setPublisherForm({ ...publisherForm, name: event.target.value })} required /></label>
          <label>Legal Name<input value={publisherForm.legal_name} onChange={(event) => setPublisherForm({ ...publisherForm, legal_name: event.target.value })} required /></label>
          <label>DBA<input value={publisherForm.dba} onChange={(event) => setPublisherForm({ ...publisherForm, dba: event.target.value })} required /></label>
          <label>Jornaya Code<input value={publisherForm.jornaya_entity_code} onChange={(event) => setPublisherForm({ ...publisherForm, jornaya_entity_code: event.target.value })} required /></label>
          <label>POCs<input value={publisherForm.pocs} onChange={(event) => setPublisherForm({ ...publisherForm, pocs: event.target.value })} /></label>
          <label>Links<input value={publisherForm.links} onChange={(event) => setPublisherForm({ ...publisherForm, links: event.target.value })} /></label>
          <label>Info<input value={publisherForm.info} onChange={(event) => setPublisherForm({ ...publisherForm, info: event.target.value })} /></label>
          <label>Slack Channel ID<input value={publisherForm.slack_channel_id} onChange={(event) => setPublisherForm({ ...publisherForm, slack_channel_id: event.target.value })} required /></label>
          <label>Slack Channel Name<input value={publisherForm.slack_channel_name} onChange={(event) => setPublisherForm({ ...publisherForm, slack_channel_name: event.target.value })} required /></label>
          <label>Slack Channel URL<input value={publisherForm.slack_channel_url} onChange={(event) => setPublisherForm({ ...publisherForm, slack_channel_url: event.target.value })} required /></label>
          <button type="submit" className="primary">Create Publisher</button>
        </form>
      </article>

      <article className="card">
        <h3>Create Publisher User</h3>
        <form className="form-grid" onSubmit={async (event) => {
          event.preventDefault();
          await onCreatePublisherUser({ ...publisherUserForm, role: "publisher" });
        }}>
          <label>Email<input value={publisherUserForm.email} onChange={(event) => setPublisherUserForm({ ...publisherUserForm, email: event.target.value })} required /></label>
          <label>Name<input value={publisherUserForm.display_name} onChange={(event) => setPublisherUserForm({ ...publisherUserForm, display_name: event.target.value })} required /></label>
          <label>Password<input type="password" value={publisherUserForm.password} onChange={(event) => setPublisherUserForm({ ...publisherUserForm, password: event.target.value })} required /></label>
          <label>Publisher ID<input value={publisherUserForm.publisher_id} onChange={(event) => setPublisherUserForm({ ...publisherUserForm, publisher_id: event.target.value })} required /></label>
          <button type="submit" className="primary">Create Publisher User</button>
        </form>
      </article>

      <article className="card">
        <h3>Create Campaign</h3>
        <form className="form-grid" onSubmit={async (event) => {
          event.preventDefault();
          await onCreateCampaign(campaignForm.publisher_id, {
            ...campaignForm,
            start_date: new Date(campaignForm.start_date).toISOString(),
          });
        }}>
          <label>Publisher ID<input value={campaignForm.publisher_id} onChange={(event) => setCampaignForm({ ...campaignForm, publisher_id: event.target.value })} required /></label>
          <label>Campaign ID<input value={campaignForm.id} onChange={(event) => setCampaignForm({ ...campaignForm, id: event.target.value })} required /></label>
          <label>Name<input value={campaignForm.name} onChange={(event) => setCampaignForm({ ...campaignForm, name: event.target.value })} required /></label>
          <label>Start Date<input type="date" value={campaignForm.start_date} onChange={(event) => setCampaignForm({ ...campaignForm, start_date: event.target.value })} required /></label>
          <label>Jira Key<input value={campaignForm.jira_ticket_key} onChange={(event) => setCampaignForm({ ...campaignForm, jira_ticket_key: event.target.value })} required /></label>
          <label>Jira URL<input value={campaignForm.jira_ticket_url} onChange={(event) => setCampaignForm({ ...campaignForm, jira_ticket_url: event.target.value })} required /></label>
          <label>Monday Item ID<input value={campaignForm.monday_item_id} onChange={(event) => setCampaignForm({ ...campaignForm, monday_item_id: event.target.value })} required /></label>
          <label>Monday URL<input value={campaignForm.monday_item_url} onChange={(event) => setCampaignForm({ ...campaignForm, monday_item_url: event.target.value })} required /></label>
          <label>Integration Description<input value={campaignForm.integration_description} onChange={(event) => setCampaignForm({ ...campaignForm, integration_description: event.target.value })} required /></label>
          <button type="submit" className="primary">Create Campaign</button>
        </form>
      </article>

      <article className="card">
        <h3>Users</h3>
        <div className="thread">
          {users.map((item) => (
            <article className="message" key={item.id}>
              <strong>{item.display_name}</strong>
              <small className="muted">{item.email} | {item.role} {item.publisher_id ? `| ${item.publisher_id}` : ""}</small>
            </article>
          ))}
        </div>
      </article>

      <article className="card">
        <h3>Publisher Pages</h3>
        <div className="thread">
          {publishers.map((item) => (
            <article className="message" key={item.id}>
              <strong>{item.name}</strong>
              <small className="muted">{item.id} | {item.legal_name} | {item.dba}</small>
            </article>
          ))}
        </div>
      </article>
    </section>
  );
}

function App() {
  const [route, setRoute] = useState(parseHash());
  const [authUser, setAuthUser] = useState(null);
  const [profile, setProfile] = useState(null);
  const [slack, setSlack] = useState(null);
  const [campaigns, setCampaigns] = useState([]);
  const [publishers, setPublishers] = useState([]);
  const [users, setUsers] = useState([]);
  const [syncSummary, setSyncSummary] = useState(null);
  const [selectedPublisherId, setSelectedPublisherId] = useState("");
  const [error, setError] = useState("");
  const [authError, setAuthError] = useState("");
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    const onHashChange = () => setRoute(parseHash());
    window.addEventListener("hashchange", onHashChange);
    return () => window.removeEventListener("hashchange", onHashChange);
  }, []);

  useEffect(() => {
    if (!window.location.hash) {
      go("/home");
    }
  }, []);

  async function loginAndLoad(email, password) {
    try {
      setAuthError("");
      const response = await login(email, password);
      saveToken(response.token);
      setAuthUser(response.user);
    } catch (err) {
      setAuthError(err.message);
    }
  }

  async function loadAdminData() {
    const [publishersResult, usersResult, syncResult] = await Promise.all([
      fetchPublishers(),
      fetchUsers(),
      fetchSyncStatus(),
    ]);
    setPublishers(publishersResult);
    setUsers(usersResult);
    setSyncSummary(syncResult);

    const firstPublisher = selectedPublisherId || publishersResult[0]?.id || "";
    setSelectedPublisherId(firstPublisher);

    if (firstPublisher) {
      const [profileResult, slackResult] = await Promise.all([
        fetchProfile(firstPublisher),
        fetchPublisherSlack(firstPublisher),
      ]);
      setProfile(profileResult);
      setSlack(slackResult);
    }
  }

  async function loadPublisherData() {
    const [profileResult, campaignsResult] = await Promise.all([
      fetchProfile(),
      fetchCampaigns(),
    ]);
    setProfile(profileResult);
    setCampaigns(campaignsResult);
    setSlack(null);
  }

  useEffect(() => {
    async function boot() {
      try {
        const me = await fetchMe();
        setAuthUser(me);
      } catch {
        saveToken("");
        setAuthUser(null);
      }
    }
    boot();
  }, []);

  useEffect(() => {
    async function load() {
      if (!authUser) {
        return;
      }

      try {
        setError("");
        setLoading(true);
        setCampaigns(await fetchCampaigns());
        if (authUser.role === "admin") {
          await loadAdminData();
        } else {
          await loadPublisherData();
        }
      } catch (err) {
        setError(err.message || "Failed to load data");
      } finally {
        setLoading(false);
      }
    }
    load();
  }, [authUser]);

  useEffect(() => {
    async function loadPublisherScope() {
      if (!authUser || authUser.role !== "admin" || !selectedPublisherId) return;
      try {
        const [profileResult, slackResult] = await Promise.all([
          fetchProfile(selectedPublisherId),
          fetchPublisherSlack(selectedPublisherId),
        ]);
        setProfile(profileResult);
        setSlack(slackResult);
      } catch (err) {
        setError(err.message);
      }
    }
    loadPublisherScope();
  }, [selectedPublisherId, authUser]);

  const isAdmin = authUser?.role === "admin";

  const campaign = useMemo(() => {
    if (!route.campaignId) return null;
    return campaigns.find((item) => item.id === route.campaignId) || null;
  }, [campaigns, route.campaignId]);

  function replaceCampaign(updatedCampaign) {
    setCampaigns((current) => current.map((item) => (item.id === updatedCampaign.id ? updatedCampaign : item)));
  }

  async function handleToggleChecklist(campaignId, itemId, completed) {
    if (!isAdmin) return;
    const updated = await toggleChecklist(campaignId, itemId, completed);
    replaceCampaign(updated);
  }

  async function handleSendTicketMessage(message) {
    if (!campaign || !route.ticketType) return;
    const updated = route.ticketType === "integrations"
      ? await createIntegrationUpdate(campaign.id, message)
      : await createComplianceUpdate(campaign.id, message);
    replaceCampaign(updated);
  }

  async function handleUploadComplianceFile(campaignId, file) {
    if (!isAdmin) return;
    const updated = await uploadComplianceFile(campaignId, file);
    replaceCampaign(updated);
  }

  async function handleSaveProfile(nextProfile) {
    const updated = await updateProfile(nextProfile);
    setProfile(updated);
  }

  async function handleSendSlack(message) {
    if (!selectedPublisherId) return;
    const updated = await createPublisherSlackMessage(selectedPublisherId, message);
    setSlack(updated);
  }

  async function refreshAdminLists() {
    const [usersResult, publishersResult, syncResult] = await Promise.all([
      fetchUsers(),
      fetchPublishers(),
      fetchSyncStatus(),
    ]);
    setUsers(usersResult);
    setPublishers(publishersResult);
    setSyncSummary(syncResult);
  }

  function handleLogout() {
    saveToken("");
    setAuthUser(null);
    setProfile(null);
    setSlack(null);
    setCampaigns([]);
    setUsers([]);
    setPublishers([]);
    setSyncSummary(null);
  }

  if (!authUser) {
    return <LoginPage onLogin={loginAndLoad} error={authError} />;
  }

  if (error) {
    return (
      <main className="app-shell">
        <AppNav isAdmin={isAdmin} onLogout={handleLogout} />
        <section className="page"><p className="error-text">{error}</p></section>
      </main>
    );
  }

  if (loading) {
    return <main className="app-shell">Loading...</main>;
  }

  return (
    <main className="app-shell">
      <AppNav isAdmin={isAdmin} onLogout={handleLogout} />
      <section className="page section-stack">
        {isAdmin ? (
          <article className="card">
            <h3>Viewing Publisher Scope</h3>
            <select className="select" value={selectedPublisherId} onChange={(event) => setSelectedPublisherId(event.target.value)}>
              {publishers.map((item) => <option key={item.id} value={item.id}>{item.name} ({item.id})</option>)}
            </select>
          </article>
        ) : null}

        {route.page === ROUTES.HOME && <HomePage campaigns={campaigns} />}
        {route.page === ROUTES.HOME && campaigns.length === 0 ? (
          <article className="card"><p className="muted">No campaigns available yet for this publisher.</p></article>
        ) : null}
        {route.page === ROUTES.PROFILE && isAdmin && profile && <ProfilePage profile={profile} onSave={handleSaveProfile} />}
        {route.page === ROUTES.SLACK && isAdmin && slack && <SlackPage slack={slack} onSend={handleSendSlack} />}
        {route.page === ROUTES.ADMIN && isAdmin && (
          <AdminPage
            users={users}
            publishers={publishers}
            syncSummary={syncSummary}
            onCreateAdmin={async (payload) => { await createAdminUser(payload); await refreshAdminLists(); }}
            onCreatePublisher={async (payload) => { await createPublisher(payload); await refreshAdminLists(); }}
            onCreatePublisherUser={async (payload) => { await createPortalUser(payload); await refreshAdminLists(); }}
            onCreateCampaign={async (publisherId, payload) => { await createCampaign(publisherId, payload); setCampaigns(await fetchCampaigns()); }}
            onRunSync={async () => { setSyncSummary(await runSync()); setCampaigns(await fetchCampaigns()); }}
          />
        )}
        {route.page === "campaign" && campaign && (
          <CampaignPage campaign={campaign} isAdmin={isAdmin} onToggleChecklist={handleToggleChecklist} />
        )}
        {route.page === "ticket" && campaign && (
          <TicketPage
            campaign={campaign}
            ticketType={route.ticketType}
            isAdmin={isAdmin}
            onSendMessage={handleSendTicketMessage}
            onUploadComplianceFile={handleUploadComplianceFile}
          />
        )}
      </section>
    </main>
  );
}

export default App;
