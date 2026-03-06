import { useEffect, useMemo, useState } from "react";
import {
  createComplianceUpdate,
  createIntegrationUpdate,
  createPublisherSlackMessage,
  fetchCampaigns,
  fetchProfile,
  fetchPublisherSlack,
  toggleChecklist,
  updateProfile,
  uploadComplianceFile,
} from "./api";

const ROUTES = {
  HOME: "home",
  PROFILE: "profile",
  RESOURCES: "resources",
  SLACK: "slack",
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
  if (parts[0] === ROUTES.RESOURCES) return { page: ROUTES.RESOURCES };
  if (parts[0] === ROUTES.SLACK) return { page: ROUTES.SLACK };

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

function AppNav() {
  return (
    <header className="topbar">
      <div className="brand">Publisher Portal MVP</div>
      <nav className="navlinks">
        <button onClick={() => go("/home")}>Home</button>
        <button onClick={() => go("/profile")}>Profile</button>
        <button onClick={() => go("/resources")}>Resources</button>
        <button onClick={() => go("/slack")}>Slack</button>
      </nav>
    </header>
  );
}

function HomePage({ campaigns }) {
  return (
    <section className="section-stack">
      <div className="hero">
        <h1>Campaign Onboarding Home</h1>
        <p>Open a campaign to manage checklist items and ticket threads.</p>
      </div>
      <div className="card-grid">
        {campaigns.map((campaign) => (
          <article key={campaign.id} className="card interactive" onClick={() => go(`/campaign/${campaign.id}`)}>
            <h3>{campaign.name}</h3>
            <p className="muted">Checklist: {checklistProgress(campaign.checklist)}% complete</p>
            <div className="status-row">
              <span className="chip">Integrations: {statusLabel(campaign.integration.status)}</span>
              <span className="chip">Compliance: {statusLabel(campaign.compliance.status)}</span>
            </div>
            <small className="muted">Click to open campaign</small>
          </article>
        ))}
      </div>
    </section>
  );
}

function ProfilePage({ profile, onSave }) {
  const [legalName, setLegalName] = useState(profile.legal_name);
  const [dba, setDba] = useState(profile.dba);
  const [jornayaEntityCode, setJornayaEntityCode] = useState(profile.jornaya_entity_code);
  const [pocText, setPocText] = useState(profile.pocs.join(", "));
  const [saving, setSaving] = useState(false);

  useEffect(() => {
    setLegalName(profile.legal_name);
    setDba(profile.dba);
    setJornayaEntityCode(profile.jornaya_entity_code);
    setPocText(profile.pocs.join(", "));
  }, [profile]);

  async function handleSubmit(event) {
    event.preventDefault();
    setSaving(true);
    const pocs = pocText
      .split(",")
      .map((value) => value.trim())
      .filter(Boolean);

    await onSave({
      legal_name: legalName.trim(),
      dba: dba.trim(),
      jornaya_entity_code: jornayaEntityCode.trim(),
      pocs,
    });
    setSaving(false);
  }

  return (
    <section className="section-stack">
      <div className="hero">
        <h1>Account Settings</h1>
        <p>Edit publisher profile information shared across campaigns.</p>
      </div>
      <form className="card form-grid" onSubmit={handleSubmit}>
        <label>
          Legal Name
          <input value={legalName} onChange={(event) => setLegalName(event.target.value)} required />
        </label>
        <label>
          DBA
          <input value={dba} onChange={(event) => setDba(event.target.value)} required />
        </label>
        <label>
          Jornaya Entity Code
          <input
            value={jornayaEntityCode}
            onChange={(event) => setJornayaEntityCode(event.target.value)}
            required
          />
        </label>
        <label>
          POCs (comma-separated emails)
          <input value={pocText} onChange={(event) => setPocText(event.target.value)} required />
        </label>
        <button type="submit" className="primary" disabled={saving}>{saving ? "Saving..." : "Save Changes"}</button>
      </form>
    </section>
  );
}

function ResourcesPage() {
  return (
    <section className="section-stack">
      <div className="hero">
        <h1>Resources</h1>
        <p>FAQ and reference links for onboarding execution.</p>
      </div>

      <article className="card">
        <h3>FAQ</h3>
        <div className="faq-item">
          <strong>How do I know what needs response first?</strong>
          <p>Prioritize tickets marked as "Requires Response" on the Home page.</p>
        </div>
        <div className="faq-item">
          <strong>Where should implementation questions go?</strong>
          <p>Use the campaign Integration ticket so updates map directly to the linked Jira task.</p>
        </div>
        <div className="faq-item">
          <strong>Where should legal/compliance updates go?</strong>
          <p>Use the campaign Compliance ticket so updates map to the linked Monday item.</p>
        </div>
      </article>

      <article className="card">
        <h3>Specs and Docs</h3>
        <ul className="resource-list">
          <li><a href="https://example.com/postback-spec" target="_blank" rel="noreferrer">Lead Postback API Spec</a></li>
          <li><a href="https://example.com/pixel-spec" target="_blank" rel="noreferrer">Tracking Pixel Setup Guide</a></li>
          <li><a href="https://example.com/compliance-checklist" target="_blank" rel="noreferrer">Compliance Checklist Template</a></li>
        </ul>
      </article>
    </section>
  );
}

function CampaignPage({ campaign, onToggleChecklist }) {
  return (
    <section className="section-stack">
      <div className="hero">
        <h1>{campaign.name}</h1>
        <p>Open a ticket for detailed updates and conversation history.</p>
      </div>

      <article className="card">
        <h3>Checklist</h3>
        <div className="checklist">
          {campaign.checklist.map((item) => (
            <label key={item.id}>
              <input
                type="checkbox"
                checked={item.completed}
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
          <p className="muted">Linked Jira: {campaign.integration.jira_ticket_key}</p>
          <span className="chip">{statusLabel(campaign.integration.status)}</span>
        </article>

        <article className="card interactive" onClick={() => go(`/campaign/${campaign.id}/compliance`)}>
          <h3>Compliance Ticket</h3>
          <p className="muted">Linked Monday: {campaign.compliance.monday_item_id}</p>
          <span className="chip">{statusLabel(campaign.compliance.status)}</span>
        </article>
      </div>
    </section>
  );
}

function TicketPage({ campaign, ticketType, onSendMessage, onUploadComplianceFile }) {
  const isIntegration = ticketType === "integrations";
  const title = isIntegration ? "Integrations" : "Compliance Approvals";
  const linkedId = isIntegration
    ? `Jira ${campaign.integration.jira_ticket_key}`
    : `Monday ${campaign.compliance.monday_item_id}`;
  const status = isIntegration ? campaign.integration.status : campaign.compliance.status;
  const messages = isIntegration ? campaign.integration.updates : campaign.compliance.updates;

  return (
    <section className="section-stack">
      <div className="hero hero-slim">
        <button className="back" onClick={() => go(`/campaign/${campaign.id}`)}>Back to campaign</button>
        <h1>{campaign.name} | {title} Ticket</h1>
        <p>{linkedId} | {statusLabel(status)}</p>
      </div>

      {isIntegration && (
        <article className="card pinned">
          <h3>Description</h3>
          <p>{campaign.integration.description}</p>
        </article>
      )}

      {!isIntegration && (
        <article className="card">
          <h3>Compliance Files</h3>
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
        <p>Publisher-wide communication channel.</p>
      </div>

      <article className="card">
        <p>
          Channel: {slack.channel_name} |{" "}
          <a href={slack.channel_url} target="_blank" rel="noreferrer">Open in Slack</a>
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

function App() {
  const [route, setRoute] = useState(parseHash());
  const [profile, setProfile] = useState(null);
  const [slack, setSlack] = useState(null);
  const [campaigns, setCampaigns] = useState([]);
  const [error, setError] = useState("");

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

  useEffect(() => {
    async function load() {
      try {
        const [profileResult, campaignsResult, slackResult] = await Promise.all([
          fetchProfile(),
          fetchCampaigns(),
          fetchPublisherSlack(),
        ]);
        setProfile(profileResult);
        setCampaigns(campaignsResult);
        setSlack(slackResult);
      } catch {
        setError("Failed to load portal data. Ensure backend is running.");
      }
    }
    load();
  }, []);

  const campaign = useMemo(() => {
    if (!route.campaignId) return null;
    return campaigns.find((item) => item.id === route.campaignId) || null;
  }, [campaigns, route.campaignId]);

  function replaceCampaign(updatedCampaign) {
    setCampaigns((current) => current.map((item) => (item.id === updatedCampaign.id ? updatedCampaign : item)));
  }

  async function handleToggleChecklist(campaignId, itemId, completed) {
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
    const updated = await uploadComplianceFile(campaignId, file);
    replaceCampaign(updated);
  }

  async function handleSaveProfile(nextProfile) {
    const updated = await updateProfile(nextProfile);
    setProfile(updated);
  }

  async function handleSendSlack(message) {
    const updated = await createPublisherSlackMessage(message);
    setSlack(updated);
  }

  if (error) return <main className="app-shell">{error}</main>;
  if (!profile || !slack || campaigns.length === 0) return <main className="app-shell">Loading...</main>;

  return (
    <main className="app-shell">
      <AppNav />
      <section className="page">
        {route.page === ROUTES.HOME && <HomePage campaigns={campaigns} />}
        {route.page === ROUTES.PROFILE && <ProfilePage profile={profile} onSave={handleSaveProfile} />}
        {route.page === ROUTES.RESOURCES && <ResourcesPage />}
        {route.page === ROUTES.SLACK && <SlackPage slack={slack} onSend={handleSendSlack} />}
        {route.page === "campaign" && campaign && (
          <CampaignPage campaign={campaign} onToggleChecklist={handleToggleChecklist} />
        )}
        {route.page === "ticket" && campaign && (
          <TicketPage
            campaign={campaign}
            ticketType={route.ticketType}
            onSendMessage={handleSendTicketMessage}
            onUploadComplianceFile={handleUploadComplianceFile}
          />
        )}
      </section>
    </main>
  );
}

export default App;
