import React, { useState, useMemo, useEffect } from "react";
import ReactDOM from "react-dom/client";
import { api, setUser as setApiUser } from "./api.js";

// ── Design tokens ──────────────────────────────────────────────────────
const C = {
  bg: "#080808", surface: "#111", surface2: "#1a1a1a", border: "#222",
  borderHover: "#444", text: "#d4d4d4", textMuted: "#666", textDim: "#444",
  white: "#fff", black: "#000", accent: "#fff",
  critical: "#ff3333", high: "#ff8800", medium: "#cccc00", low: "#44aa44",
  bug: "#ff3333", feature: "#6688ff", enhancement: "#44cc88", task: "#888",
  backlog: "#555", inProgress: "#fff", review: "#cc88ff", done: "#44cc88",
};

const STATUSES   = ["Backlog", "In Progress", "Review", "Done"];
const PRIORITIES = ["Critical", "High", "Medium", "Low"];
const TYPES      = ["Bug", "Feature Request", "Enhancement", "Task"];
const PRIO_COLOR   = { Critical: C.critical, High: C.high, Medium: C.medium, Low: C.low };
const TYPE_COLOR   = { Bug: C.bug, "Feature Request": C.feature, Enhancement: C.enhancement, Task: C.task };
const STATUS_COLOR = { Backlog: C.backlog, "In Progress": C.inProgress, Review: C.review, Done: C.done };

// ── Base styles ────────────────────────────────────────────────────────
const mono      = { fontFamily: "'Space Mono', monospace" };
const inputS    = { width: "100%", padding: "10px 12px", border: `1px solid ${C.border}`, background: C.bg, color: C.white, fontSize: 13, ...mono, outline: "none", boxSizing: "border-box" };
const selectS   = { ...inputS, cursor: "pointer" };
const textareaS = { ...inputS, resize: "vertical", minHeight: 80 };
const labelS    = { display: "block", fontSize: 10, fontWeight: 700, textTransform: "uppercase", letterSpacing: "0.1em", color: C.textMuted, marginBottom: 6, ...mono };
const btnS      = { padding: "8px 16px", border: `1px solid ${C.border}`, background: C.bg, color: C.text, cursor: "pointer", fontSize: 12, fontWeight: 600, ...mono, textTransform: "uppercase", letterSpacing: "0.05em", transition: "all .1s" };
const btnWhite  = { ...btnS, background: C.white, color: C.black, border: `1px solid ${C.white}` };
const btnDanger = { ...btnS, border: `1px solid ${C.critical}`, color: C.critical };

// ── Shared components ──────────────────────────────────────────────────
function Tag({ color, children }) {
  return <span style={{ fontSize: 10, fontWeight: 700, padding: "2px 6px", border: `1px solid ${color}`, color, ...mono, textTransform: "uppercase", letterSpacing: "0.05em", whiteSpace: "nowrap" }}>{children}</span>;
}
function StatusDot({ status }) {
  return <span style={{ display: "inline-block", width: 6, height: 6, background: STATUS_COLOR[status], marginRight: 6 }} />;
}
function StatusTag({ status })     { return <Tag color={STATUS_COLOR[status]}>{status}</Tag>; }
function PriorityTag({ priority }) { return <Tag color={PRIO_COLOR[priority]}>{priority}</Tag>; }
function TypeTag({ type })         { return <Tag color={TYPE_COLOR[type]}>{type}</Tag>; }
function Avatar({ name, size = 20 }) {
  if (!name || name === "Unassigned") return null;
  const initials = name.split(" ").map(w => w[0]).join("").toUpperCase();
  return <div style={{ width: size, height: size, border: `1px solid ${C.border}`, display: "flex", alignItems: "center", justifyContent: "center", fontSize: size * 0.4, fontWeight: 700, color: C.textMuted, ...mono, flexShrink: 0 }} title={name}>{initials}</div>;
}
function Divider() { return <div style={{ height: 1, background: C.border, margin: "16px 0" }} />; }

// ═══════════════════════════════════════════════════════════════════════
// PROFILE TAB
// ═══════════════════════════════════════════════════════════════════════
function ProfileTab({ user, onUpdate }) {
  const [discordId, setDiscordId] = useState(user?.discord_id || "");
  const [saving, setSaving] = useState(false);
  const [msg, setMsg] = useState(null);

  const handleSave = async () => {
    if (discordId && !/^\d{17,20}$/.test(discordId)) {
      setMsg({ ok: false, text: "Must be a 17–20 digit number (or empty to remove)." });
      return;
    }
    setSaving(true); setMsg(null);
    try {
      const updated = await api.patch(`/api/users/${user.username}`, { discord_id: discordId });
      onUpdate(updated);
      setMsg({ ok: true, text: "Saved." });
      setTimeout(() => setMsg(null), 3000);
    } catch (e) { setMsg({ ok: false, text: e.message }); }
    setSaving(false);
  };

  const idValid = discordId && /^\d{17,20}$/.test(discordId);

  return (
    <div>
      <div style={{ marginBottom: 32 }}>
        <div style={{ ...labelS, marginBottom: 16 }}>ACCOUNT</div>
        <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 16 }}>
          {[["Username", user.username], ["Display Name", user.display_name], ["Department", user.department || "—"], ["Role", user.role.toUpperCase()]].map(([l, v]) => (
            <div key={l}>
              <div style={labelS}>{l}</div>
              <div style={{ fontSize: 13, color: C.text, ...mono, padding: "6px 0" }}>{v}</div>
            </div>
          ))}
        </div>
      </div>
      <Divider />
      <div>
        <div style={{ ...labelS, marginBottom: 6 }}>DISCORD NOTIFICATIONS</div>
        <div style={{ fontSize: 11, color: C.textDim, ...mono, marginBottom: 16, lineHeight: 1.7 }}>
          Paste your Discord User ID to receive DM notifications for ticket events.<br />
          To find it: Discord Settings → Advanced → enable Developer Mode,<br />
          then right-click your name anywhere → Copy User ID.
        </div>
        <div style={{ display: "flex", gap: 8, marginBottom: 8 }}>
          <input
            style={{ ...inputS, flex: 1 }}
            value={discordId}
            onChange={e => { setDiscordId(e.target.value); setMsg(null); }}
            placeholder="e.g. 123456789012345678"
          />
          <button style={btnWhite} onClick={handleSave} disabled={saving}>{saving ? "..." : "SAVE"}</button>
        </div>
        {msg && <div style={{ fontSize: 11, ...mono, color: msg.ok ? C.done : C.critical, marginTop: 4 }}>{msg.text}</div>}
        {!msg && !discordId && <div style={{ fontSize: 11, ...mono, color: C.textDim, marginTop: 4 }}>Not set — notifications disabled.</div>}
        {!msg && idValid && <div style={{ fontSize: 11, ...mono, color: C.done, marginTop: 4 }}>Notifications active.</div>}
      </div>
    </div>
  );
}

// ═══════════════════════════════════════════════════════════════════════
// ARTIST PORTAL
// ═══════════════════════════════════════════════════════════════════════
function ArtistPortal({ tickets, currentUser, config, onRefresh, user, onUserUpdate }) {
  const [tab, setTab] = useState(() => window.location.hash.slice(1).startsWith("VFX-") ? "all-tickets" : "submit");
  const [showDetail, setShowDetail] = useState(() => { const h = window.location.hash.slice(1); return h.startsWith("VFX-") ? h : null; });
  const [submitted, setSubmitted] = useState(false);
  const [saving, setSaving] = useState(false);
  const [detailFull, setDetailFull] = useState(null);
  const empty = { title: "", type: "Bug", priority: "Medium", department: "Pipeline", description: "", shot: "", dcc: "N/A", stepsToReproduce: "" };
  const [form, setForm] = useState(empty);
  const set = (k, v) => setForm(f => ({ ...f, [k]: v }));

  const openTicket  = (id) => { window.location.hash = id; setShowDetail(id); };
  const closeTicket = ()   => { history.pushState(null, "", window.location.pathname); setShowDetail(null); };

  useEffect(() => {
    const onHash = () => { const id = window.location.hash.slice(1); if (id.startsWith("VFX-")) { setShowDetail(id); setTab(t => (t === "submit" || t === "profile") ? "all-tickets" : t); } else setShowDetail(null); };
    window.addEventListener("hashchange", onHash);
    return () => window.removeEventListener("hashchange", onHash);
  }, []);

  useEffect(() => {
    if (!showDetail) { setDetailFull(null); return; }
    api.get(`/api/tickets/${showDetail}`).then(setDetailFull).catch(() => {});
  }, [showDetail]);

  const myTickets = useMemo(() => tickets.filter(t => t.reporter === currentUser).sort((a, b) => b.created.localeCompare(a.created)), [tickets, currentUser]);
  const assignedTickets = useMemo(() => tickets.filter(t => t.assignee === (user?.display_name || currentUser)).sort((a, b) => b.created.localeCompare(a.created)), [tickets, currentUser, user]);
  const detailTicket = detailFull || (showDetail ? tickets.find(t => t.id === showDetail) : null);

  const [allFilter, setAllFilter] = useState({ dept: "All", priority: "All", dcc: "All", user: "" });
  const setAF = (k, v) => setAllFilter(f => ({ ...f, [k]: v }));
  const allTickets = useMemo(() => tickets.filter(t => {
    if (allFilter.dept !== "All" && t.department !== allFilter.dept) return false;
    if (allFilter.priority !== "All" && t.priority !== allFilter.priority) return false;
    if (allFilter.dcc !== "All" && t.dcc !== allFilter.dcc) return false;
    if (allFilter.user.trim() && !t.reporter.toLowerCase().includes(allFilter.user.trim().toLowerCase())) return false;
    return true;
  }).sort((a, b) => b.created.localeCompare(a.created)), [tickets, allFilter]);

  const handleSubmit = async () => {
    if (!form.title.trim() || saving) return;
    setSaving(true);
    try {
      await api.post("/api/tickets", form);
      setForm(empty); setSubmitted(true); setTimeout(() => setSubmitted(false), 3000); onRefresh();
    } catch (e) { alert("Failed: " + e.message); }
    setSaving(false);
  };

  const handleComment = async (ticketId, text) => {
    await api.post(`/api/tickets/${ticketId}/comments`, { text });
    api.get(`/api/tickets/${ticketId}`).then(setDetailFull).catch(() => {});
    onRefresh();
  };

  const handleStatusChange = async (ticketId, status) => {
    try {
      await api.patch(`/api/tickets/${ticketId}`, { status });
      onRefresh();
      api.get(`/api/tickets/${ticketId}`).then(setDetailFull).catch(() => {});
    } catch (e) { alert("Failed: " + e.message); }
  };

  return (
    <div style={{ maxWidth: 720, margin: "0 auto", padding: "40px 20px" }}>
      {/* Tabs */}
      <div style={{ display: "flex", gap: 0, marginBottom: 32, borderBottom: `1px solid ${C.border}` }}>
        {[["submit", "REPORT ISSUE"], ["my-tickets", `MY TICKETS [${myTickets.length}]`], ["assigned", `ASSIGNED [${assignedTickets.length}]`], ["all-tickets", `ALL TICKETS [${tickets.length}]`], ["profile", "PROFILE"]].map(([k, l]) => (
          <button key={k} onClick={() => { setTab(k); closeTicket(); }} style={{ padding: "12px 20px", border: "none", borderBottom: tab === k ? "2px solid #fff" : "2px solid transparent", cursor: "pointer", fontSize: 11, fontWeight: 700, letterSpacing: "0.1em", ...mono, background: "transparent", color: tab === k ? C.white : C.textMuted, transition: "all .1s" }}>{l}</button>
        ))}
      </div>

      {/* Submit */}
      {tab === "submit" && (
        <div>
          <div style={{ fontSize: 11, color: C.textMuted, ...mono, textTransform: "uppercase", letterSpacing: "0.1em", marginBottom: 24 }}>New ticket &mdash; describe the problem below</div>
          {submitted && (
            <div style={{ border: `1px solid ${C.done}`, padding: "12px 16px", marginBottom: 24 }}>
              <span style={{ color: C.done, fontWeight: 700, ...mono, fontSize: 12 }}>SUBMITTED</span>
              <span style={{ color: C.textMuted, fontSize: 13, marginLeft: 12 }}>Check "My Tickets" to track it.</span>
            </div>
          )}
          <div style={{ marginBottom: 20 }}><label style={labelS}>Title *</label><input style={inputS} value={form.title} onChange={e => set("title", e.target.value)} placeholder="Short description of the issue" /></div>
          <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 12, marginBottom: 20 }}>
            <div><label style={labelS}>Type</label><select style={selectS} value={form.type} onChange={e => set("type", e.target.value)}>{TYPES.map(t => <option key={t}>{t}</option>)}</select></div>
            <div><label style={labelS}>Urgency</label><select style={selectS} value={form.priority} onChange={e => set("priority", e.target.value)}><option value="Critical">CRITICAL — blocking work</option><option value="High">HIGH — major issue</option><option value="Medium">MEDIUM — should fix</option><option value="Low">LOW — minor</option></select></div>
          </div>
          <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 12, marginBottom: 20 }}>
            <div><label style={labelS}>Department</label><select style={selectS} value={form.department} onChange={e => set("department", e.target.value)}>{(config.departments || []).map(d => <option key={d}>{d}</option>)}</select></div>
            <div><label style={labelS}>DCC / Tool</label><select style={selectS} value={form.dcc} onChange={e => set("dcc", e.target.value)}>{(config.dccTools || []).map(d => <option key={d}>{d}</option>)}</select></div>
          </div>
          <div style={{ marginBottom: 20 }}><label style={labelS}>Shot / Asset</label><input style={inputS} value={form.shot} onChange={e => set("shot", e.target.value)} placeholder="SH0120, hero_cape_v3" /></div>
          <div style={{ marginBottom: 20 }}><label style={labelS}>Description</label><textarea style={textareaS} value={form.description} onChange={e => set("description", e.target.value)} placeholder="What happened? What did you expect?" /></div>
          <div style={{ marginBottom: 28 }}><label style={labelS}>Steps to reproduce</label><textarea style={{ ...textareaS, minHeight: 60 }} value={form.stepsToReproduce} onChange={e => set("stepsToReproduce", e.target.value)} placeholder={"1. Open scene\n2. Do this\n3. Breaks here"} /></div>
          <button style={{ ...btnWhite, width: "100%", textAlign: "center", padding: "14px", fontSize: 13 }} onClick={handleSubmit} disabled={saving}>{saving ? "SUBMITTING..." : "SUBMIT TICKET"}</button>
        </div>
      )}

      {/* My Tickets list */}
      {tab === "my-tickets" && !showDetail && (
        <div>
          {myTickets.length === 0 ? (
            <div style={{ textAlign: "center", padding: 60, color: C.textDim, ...mono, fontSize: 13 }}>NO TICKETS YET</div>
          ) : (
            <div>
              {myTickets.map((t) => (
                <div key={t.id} onClick={() => openTicket(t.id)} style={{ borderBottom: `1px solid ${C.border}`, padding: "14px 0", cursor: "pointer", transition: "all .1s" }} onMouseEnter={e => e.currentTarget.style.paddingLeft = "8px"} onMouseLeave={e => e.currentTarget.style.paddingLeft = "0"}>
                  <div style={{ display: "flex", justifyContent: "space-between", alignItems: "flex-start", marginBottom: 6 }}>
                    <div style={{ display: "flex", alignItems: "baseline", gap: 10 }}>
                      <span style={{ fontSize: 11, color: C.textMuted, ...mono }}>{t.id}</span>
                      <span style={{ fontSize: 14, fontWeight: 600, color: C.white }}>{t.title}</span>
                    </div>
                    <StatusTag status={t.status} />
                  </div>
                  <div style={{ display: "flex", gap: 8, alignItems: "center" }}>
                    <PriorityTag priority={t.priority} /><TypeTag type={t.type} />
                    <span style={{ fontSize: 11, color: C.textDim, ...mono }}>{t.department}</span>
                    <span style={{ flex: 1 }} />
                    <span style={{ fontSize: 11, color: C.textDim, ...mono }}>{t.created}</span>
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>
      )}

      {/* Assigned to me */}
      {tab === "assigned" && !showDetail && (
        <div>
          {assignedTickets.length === 0 ? (
            <div style={{ textAlign: "center", padding: 60, color: C.textDim, ...mono, fontSize: 13 }}>NO TICKETS ASSIGNED TO YOU</div>
          ) : (
            <div>
              {assignedTickets.map((t) => (
                <div key={t.id} onClick={() => openTicket(t.id)} style={{ borderBottom: `1px solid ${C.border}`, padding: "14px 0", cursor: "pointer", transition: "all .1s" }} onMouseEnter={e => e.currentTarget.style.paddingLeft = "8px"} onMouseLeave={e => e.currentTarget.style.paddingLeft = "0"}>
                  <div style={{ display: "flex", justifyContent: "space-between", alignItems: "flex-start", marginBottom: 6 }}>
                    <div style={{ display: "flex", alignItems: "baseline", gap: 10 }}>
                      <span style={{ fontSize: 11, color: C.textMuted, ...mono }}>{t.id}</span>
                      <span style={{ fontSize: 14, fontWeight: 600, color: C.white }}>{t.title}</span>
                    </div>
                    <StatusTag status={t.status} />
                  </div>
                  <div style={{ display: "flex", gap: 8, alignItems: "center" }}>
                    <PriorityTag priority={t.priority} /><TypeTag type={t.type} />
                    <span style={{ fontSize: 11, color: C.textDim, ...mono }}>{t.department}</span>
                    {t.dcc && t.dcc !== "N/A" && <span style={{ fontSize: 11, color: C.textDim, ...mono }}>{t.dcc}</span>}
                    <span style={{ flex: 1 }} />
                    <span style={{ fontSize: 11, color: C.textDim, ...mono }}>by {t.reporter}</span>
                    {t.due && <span style={{ fontSize: 11, color: C.textDim, ...mono }}>due {t.due}</span>}
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>
      )}

      {/* All Tickets */}
      {tab === "all-tickets" && !showDetail && (
        <div>
          <div style={{ display: "flex", gap: 8, marginBottom: 20, flexWrap: "wrap" }}>
            <select style={{ ...selectS, flex: 1 }} value={allFilter.dept} onChange={e => setAF("dept", e.target.value)}>
              <option value="All">All Departments</option>
              {(config.departments || []).map(d => <option key={d}>{d}</option>)}
            </select>
            <select style={{ ...selectS, flex: 1 }} value={allFilter.priority} onChange={e => setAF("priority", e.target.value)}>
              <option value="All">All Priorities</option>
              {PRIORITIES.map(p => <option key={p}>{p}</option>)}
            </select>
            <select style={{ ...selectS, flex: 1 }} value={allFilter.dcc} onChange={e => setAF("dcc", e.target.value)}>
              <option value="All">All Tools</option>
              {(config.dccTools || []).map(d => <option key={d}>{d}</option>)}
            </select>
            <input style={{ ...inputS, flex: 1 }} value={allFilter.user} onChange={e => setAF("user", e.target.value)} placeholder="Search by user..." />
          </div>
          {allTickets.length === 0 ? (
            <div style={{ textAlign: "center", padding: 60, color: C.textDim, ...mono, fontSize: 13 }}>NO TICKETS</div>
          ) : allTickets.map(t => (
            <div key={t.id} onClick={() => openTicket(t.id)} style={{ borderBottom: `1px solid ${C.border}`, padding: "14px 0", cursor: "pointer", transition: "all .1s" }} onMouseEnter={e => e.currentTarget.style.paddingLeft = "8px"} onMouseLeave={e => e.currentTarget.style.paddingLeft = "0"}>
              <div style={{ display: "flex", justifyContent: "space-between", alignItems: "flex-start", marginBottom: 6 }}>
                <div style={{ display: "flex", alignItems: "baseline", gap: 10 }}>
                  <span style={{ fontSize: 11, color: C.textMuted, ...mono }}>{t.id}</span>
                  <span style={{ fontSize: 14, fontWeight: 600, color: C.white }}>{t.title}</span>
                </div>
                <StatusTag status={t.status} />
              </div>
              <div style={{ display: "flex", gap: 8, alignItems: "center" }}>
                <PriorityTag priority={t.priority} /><TypeTag type={t.type} />
                <span style={{ fontSize: 11, color: C.textDim, ...mono }}>{t.department}</span>
                {t.dcc && t.dcc !== "N/A" && <span style={{ fontSize: 11, color: C.textDim, ...mono }}>{t.dcc}</span>}
                <span style={{ flex: 1 }} />
                <span style={{ fontSize: 11, color: C.textDim, ...mono }}>{t.reporter}</span>
                <span style={{ fontSize: 11, color: C.textDim, ...mono }}>{t.created}</span>
              </div>
            </div>
          ))}
        </div>
      )}

      {/* Profile */}
      {tab === "profile" && <ProfileTab user={user} onUpdate={onUserUpdate} />}

      {/* Ticket detail */}
      {(tab === "my-tickets" || tab === "all-tickets" || tab === "assigned") && showDetail && detailTicket && (
        <div>
          <button style={{ ...btnS, marginBottom: 24, fontSize: 11 }} onClick={() => closeTicket()}>&larr; BACK</button>
          <div style={{ borderBottom: `1px solid ${C.border}`, paddingBottom: 16, marginBottom: 20 }}>
            <div style={{ display: "flex", justifyContent: "space-between", alignItems: "flex-start" }}>
              <div><div style={{ fontSize: 12, color: C.textMuted, ...mono }}>{detailTicket.id}</div><div style={{ fontSize: 22, fontWeight: 800, color: C.white, marginTop: 4, lineHeight: 1.2 }}>{detailTicket.title}</div></div>
              <StatusTag status={detailTicket.status} />
            </div>
          </div>
          {tab === "assigned" && (
            <div style={{ display: "flex", gap: 6, alignItems: "center", marginBottom: 20, flexWrap: "wrap" }}>
              <span style={{ ...labelS, lineHeight: "28px", marginBottom: 0, marginRight: 4 }}>UPDATE STATUS:</span>
              {STATUSES.filter(s => s !== detailTicket.status).map(s => (
                <button key={s} style={{ ...btnS, fontSize: 10, padding: "4px 10px" }} onClick={() => handleStatusChange(detailTicket.id, s)}><StatusDot status={s} />{s.toUpperCase()}</button>
              ))}
            </div>
          )}
          <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr 1fr", gap: 20, marginBottom: 24 }}>
            {[["PRIORITY", <PriorityTag priority={detailTicket.priority} />], ["TYPE", <TypeTag type={detailTicket.type} />], ["DEPT", detailTicket.department], ["DCC", detailTicket.dcc || "—"], ["SHOT", detailTicket.shot || "—"], ["ASSIGNED", detailTicket.assignee !== "Unassigned" ? <span style={{ display: "flex", alignItems: "center", gap: 6 }}><Avatar name={detailTicket.assignee} />{detailTicket.assignee}</span> : <span style={{ color: C.textDim }}>—</span>], ["SUBMITTED", detailTicket.created], ["DUE", detailTicket.due || "—"]].map(([l, v], i) => (
              <div key={i}><div style={{ ...labelS, marginBottom: 4 }}>{l}</div><div style={{ fontSize: 13, color: C.text }}>{v}</div></div>
            ))}
          </div>
          {detailTicket.description && <><div style={labelS}>DESCRIPTION</div><div style={{ fontSize: 13, color: C.text, lineHeight: 1.7, whiteSpace: "pre-wrap", padding: "12px", border: `1px solid ${C.border}`, background: C.bg, marginBottom: 20, ...mono, fontSize: 12 }}>{detailTicket.description}</div></>}
          {detailTicket.stepsToReproduce && <><div style={labelS}>STEPS TO REPRODUCE</div><div style={{ fontSize: 12, color: C.text, lineHeight: 1.7, whiteSpace: "pre-wrap", padding: "12px", border: `1px solid ${C.border}`, background: C.bg, marginBottom: 20, ...mono }}>{detailTicket.stepsToReproduce}</div></>}
          <Divider />
          <div style={labelS}>COMMENTS [{detailTicket.comments ? detailTicket.comments.length : 0}]</div>
          {(detailTicket.comments || []).map((c, i) => (
            <div key={i} style={{ borderLeft: `2px solid ${C.border}`, paddingLeft: 12, marginBottom: 12, marginTop: 8 }}>
              <div style={{ display: "flex", alignItems: "center", gap: 8, marginBottom: 4 }}><span style={{ fontSize: 12, fontWeight: 700, color: C.text, ...mono }}>{c.author}</span><span style={{ fontSize: 10, color: C.textDim, ...mono }}>{c.date}</span></div>
              <div style={{ fontSize: 13, color: C.text }}>{c.text}</div>
            </div>
          ))}
          <CommentBox ticketId={detailTicket.id} onSubmit={handleComment} />
          <AttachmentSection ticketId={detailTicket.id} />
        </div>
      )}
    </div>
  );
}

function fmtBytes(b) {
  if (b < 1024) return b + " B";
  if (b < 1024 * 1024) return (b / 1024).toFixed(1) + " KB";
  return (b / (1024 * 1024)).toFixed(1) + " MB";
}

function AttachmentSection({ ticketId }) {
  const [attachments, setAttachments] = useState([]);
  const [uploading, setUploading] = useState(false);

  useEffect(() => {
    api.get(`/api/tickets/${ticketId}/attachments`).then(setAttachments).catch(() => {});
  }, [ticketId]);

  const handleUpload = async (e) => {
    const file = e.target.files[0];
    if (!file) return;
    setUploading(true);
    try {
      const fd = new FormData();
      fd.append("file", file);
      const att = await api.upload(`/api/tickets/${ticketId}/attachments`, fd);
      setAttachments(prev => [...prev, att]);
    } catch (err) { alert("Upload failed: " + err.message); }
    setUploading(false);
    e.target.value = "";
  };

  const handleDelete = async (id) => {
    if (!confirm("Delete attachment?")) return;
    await api.del(`/api/attachments/${id}`);
    setAttachments(prev => prev.filter(a => a.id !== id));
  };

  return (
    <div style={{ marginTop: 20 }}>
      <Divider />
      <div style={labelS}>ATTACHMENTS [{attachments.length}]</div>
      {attachments.length > 0 && (
        <div style={{ display: "flex", flexWrap: "wrap", gap: 10, marginTop: 10, marginBottom: 12 }}>
          {attachments.map(a => (
            <div key={a.id} style={{ position: "relative" }}>
              <a href={`/api/attachments/${a.id}`} target="_blank" rel="noopener noreferrer">
                <img src={`/api/attachments/${a.id}`} alt={a.orig_name}
                  style={{ width: 90, height: 90, objectFit: "cover", border: `1px solid ${C.border}`, display: "block", cursor: "pointer" }} />
              </a>
              <div style={{ fontSize: 9, color: C.textMuted, ...mono, marginTop: 3, width: 90, overflow: "hidden", textOverflow: "ellipsis", whiteSpace: "nowrap" }} title={a.orig_name}>{a.orig_name}</div>
              <div style={{ fontSize: 9, color: C.textDim, ...mono }}>{fmtBytes(a.size)}</div>
              <button onClick={() => handleDelete(a.id)}
                style={{ position: "absolute", top: 3, right: 3, background: "rgba(0,0,0,.75)", border: "none", color: C.white, cursor: "pointer", fontSize: 11, lineHeight: 1, padding: "2px 5px" }}>×</button>
            </div>
          ))}
        </div>
      )}
      <label style={{ ...btnS, display: "inline-block", cursor: "pointer", marginTop: 8, opacity: uploading ? 0.5 : 1 }}>
        {uploading ? "UPLOADING..." : "+ ATTACH IMAGE"}
        <input type="file" accept="image/jpeg,image/png,image/gif,image/webp" style={{ display: "none" }} onChange={handleUpload} disabled={uploading} />
      </label>
    </div>
  );
}

function CommentBox({ ticketId, onSubmit }) {
  const [text, setText] = useState("");
  const submit = async () => {
    if (!text.trim()) return;
    await onSubmit(ticketId, text);
    setText("");
  };
  return (
    <div style={{ display: "flex", gap: 8, marginTop: 12 }}>
      <input style={{ ...inputS, flex: 1 }} placeholder="Comment..." value={text} onChange={e => setText(e.target.value)} onKeyDown={e => { if (e.key === "Enter") submit(); }} />
      <button style={btnWhite} onClick={submit}>SEND</button>
    </div>
  );
}

// ═══════════════════════════════════════════════════════════════════════
// TD DASHBOARD
// ═══════════════════════════════════════════════════════════════════════
function TDDashboard({ tickets, config, currentUser, onRefresh }) {
  const [view, setView] = useState("kanban");
  const [modal, setModal] = useState(null);
  const [detail, setDetail] = useState(() => { const h = window.location.hash.slice(1); return h.startsWith("VFX-") ? { id: h } : null; });
  const [editTarget, setEditTarget] = useState(null);
  const [search, setSearch] = useState("");
  const [filterDept, setFilterDept] = useState("All");
  const [filterPriority, setFilterPriority] = useState("All");
  const [filterType, setFilterType] = useState("All");
  const [detailFull, setDetailFull] = useState(null);
  const [teamEditUser, setTeamEditUser]           = useState(null);
  const [teamEditDiscordId, setTeamEditDiscordId] = useState("");
  const [teamEditMsg, setTeamEditMsg]             = useState(null);
  const [teamEditSaving, setTeamEditSaving]       = useState(false);

  const team        = config.team        || ["Unassigned"];
  const departments = config.departments || [];

  const openTicketTD  = (t) => { window.location.hash = t.id; setDetail(t); };
  const closeTicketTD = ()  => { history.pushState(null, "", window.location.pathname); setDetail(null); };

  useEffect(() => {
    const onHash = () => { const id = window.location.hash.slice(1); if (id.startsWith("VFX-")) { const t = tickets.find(x => x.id === id); setDetail(t || { id }); } else setDetail(null); };
    window.addEventListener("hashchange", onHash);
    return () => window.removeEventListener("hashchange", onHash);
  }, [tickets]);

  useEffect(() => {
    if (!detail) { setDetailFull(null); return; }
    api.get(`/api/tickets/${detail.id}`).then(setDetailFull).catch(() => {});
  }, [detail?.id]);

  const filtered = useMemo(() => {
    return tickets.filter(t => {
      if (filterDept !== "All" && t.department !== filterDept) return false;
      if (filterPriority !== "All" && t.priority !== filterPriority) return false;
      if (filterType !== "All" && t.type !== filterType) return false;
      if (search) { const q = search.toLowerCase(); return t.title.toLowerCase().includes(q) || t.id.toLowerCase().includes(q) || t.description.toLowerCase().includes(q) || (t.shot || "").toLowerCase().includes(q); }
      return true;
    });
  }, [tickets, filterDept, filterPriority, filterType, search]);

  const deptCounts = useMemo(() => { const c = {}; tickets.forEach(t => { c[t.department] = (c[t.department] || 0) + 1; }); return c; }, [tickets]);
  const stats = useMemo(() => {
    const byStatus = {}, byPriority = {}, byDept = {}, byType = {};
    tickets.forEach(t => { byStatus[t.status] = (byStatus[t.status] || 0) + 1; byPriority[t.priority] = (byPriority[t.priority] || 0) + 1; byDept[t.department] = (byDept[t.department] || 0) + 1; byType[t.type] = (byType[t.type] || 0) + 1; });
    const overdue = tickets.filter(t => t.due && t.status !== "Done" && t.due < new Date().toISOString().slice(0, 10)).length;
    return { byStatus, byPriority, byDept, byType, total: tickets.length, overdue };
  }, [tickets]);

  const saveTicket = async (data) => {
    try {
      if (editTarget) await api.patch(`/api/tickets/${editTarget.id}`, data);
      else await api.post("/api/tickets", data);
      setModal(null); setEditTarget(null); closeTicketTD(); onRefresh();
    } catch (e) { alert("Error: " + e.message); }
  };
  const changeStatus  = async (id, status) => { await api.patch(`/api/tickets/${id}`, { status }); onRefresh(); setDetail(d => d && d.id === id ? { ...d, status } : d); };
  const handleDelete  = async (id) => { if (!confirm("Delete?")) return; await api.del(`/api/tickets/${id}`); closeTicketTD(); onRefresh(); };
  const handleComment = async (tid, text) => {
    await api.post(`/api/tickets/${tid}/comments`, { text });
    api.get(`/api/tickets/${tid}`).then(setDetailFull).catch(() => {});
    onRefresh();
  };
  const handleExport  = async () => { const d = await api.get("/api/export"); const b = new Blob([JSON.stringify(d, null, 2)], { type: "application/json" }); const u = URL.createObjectURL(b); const a = document.createElement("a"); a.href = u; a.download = "argus-export.json"; a.click(); URL.revokeObjectURL(u); };
  const handleSyncDir = async () => {
    try {
      const r = await api.post("/api/admin/sync-directory", {});
      alert(`Directory sync complete — ${r.added} new users added, ${r.skipped} already existed.`);
      loadData();
    } catch (e) { alert("Sync failed: " + e.message); }
  };

  // ── Card ──
  const Card = ({ ticket: t }) => (
    <div onClick={() => openTicketTD(t)} style={{ borderBottom: `1px solid ${C.border}`, padding: "10px 12px", cursor: "pointer", transition: "all .1s" }} onMouseEnter={e => e.currentTarget.style.background = C.surface2} onMouseLeave={e => e.currentTarget.style.background = "transparent"}>
      <div style={{ fontSize: 10, color: C.textDim, ...mono, marginBottom: 3 }}>{t.id}</div>
      <div style={{ fontSize: 13, fontWeight: 600, color: C.white, marginBottom: 6, lineHeight: 1.3 }}>{t.title}</div>
      <div style={{ display: "flex", flexWrap: "wrap", gap: 6, alignItems: "center" }}>
        <PriorityTag priority={t.priority} /><TypeTag type={t.type} />
        <span style={{ flex: 1 }} /><Avatar name={t.assignee} />
      </div>
      {t.reporter && <div style={{ marginTop: 4, fontSize: 10, color: C.textDim, ...mono }}>{t.reporter}</div>}
    </div>
  );

  // ── Edit Modal ──
  const EditModal = () => {
    const isNew = !editTarget;
    const [f, sF] = useState(editTarget || { title: "", type: "Bug", priority: "Medium", department: "Pipeline", status: "Backlog", assignee: "Unassigned", description: "", shot: "", dcc: "N/A", stepsToReproduce: "", due: "" });
    const s = (k, v) => sF(x => ({ ...x, [k]: v }));
    return (
      <div style={{ position: "fixed", inset: 0, background: "rgba(0,0,0,.8)", display: "flex", alignItems: "center", justifyContent: "center", zIndex: 100 }} onClick={() => { setModal(null); setEditTarget(null); }}>
        <div style={{ background: C.surface, border: `1px solid ${C.border}`, width: "90%", maxWidth: 580, maxHeight: "90vh", overflow: "auto", padding: 28 }} onClick={e => e.stopPropagation()}>
          <div style={{ fontSize: 14, fontWeight: 700, ...mono, textTransform: "uppercase", letterSpacing: "0.1em", marginBottom: 24 }}>{isNew ? "NEW TICKET" : "EDIT TICKET"}</div>
          <div style={{ marginBottom: 16 }}><label style={labelS}>Title</label><input style={inputS} value={f.title} onChange={e => s("title", e.target.value)} /></div>
          <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 12, marginBottom: 16 }}>
            <div><label style={labelS}>Type</label><select style={selectS} value={f.type} onChange={e => s("type", e.target.value)}>{TYPES.map(t => <option key={t}>{t}</option>)}</select></div>
            <div><label style={labelS}>Priority</label><select style={selectS} value={f.priority} onChange={e => s("priority", e.target.value)}>{PRIORITIES.map(p => <option key={p}>{p}</option>)}</select></div>
          </div>
          <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 12, marginBottom: 16 }}>
            <div><label style={labelS}>Department</label><select style={selectS} value={f.department} onChange={e => s("department", e.target.value)}>{departments.map(d => <option key={d}>{d}</option>)}</select></div>
            <div><label style={labelS}>Status</label><select style={selectS} value={f.status} onChange={e => s("status", e.target.value)}>{STATUSES.map(st => <option key={st}>{st}</option>)}</select></div>
          </div>
          <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 12, marginBottom: 16 }}>
            <div><label style={labelS}>Assignee</label><select style={selectS} value={f.assignee} onChange={e => s("assignee", e.target.value)}>{team.map(t => <option key={t}>{t}</option>)}</select></div>
            <div><label style={labelS}>Due</label><input style={inputS} type="date" value={f.due} onChange={e => s("due", e.target.value)} /></div>
          </div>
          <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 12, marginBottom: 16 }}>
            <div><label style={labelS}>Shot / Asset</label><input style={inputS} value={f.shot} onChange={e => s("shot", e.target.value)} /></div>
            <div><label style={labelS}>DCC</label><select style={selectS} value={f.dcc} onChange={e => s("dcc", e.target.value)}>{(config.dccTools || []).map(d => <option key={d}>{d}</option>)}</select></div>
          </div>
          <div style={{ marginBottom: 16 }}><label style={labelS}>Description</label><textarea style={textareaS} value={f.description} onChange={e => s("description", e.target.value)} /></div>
          <div style={{ marginBottom: 24 }}><label style={labelS}>Steps to reproduce</label><textarea style={{ ...textareaS, minHeight: 50 }} value={f.stepsToReproduce} onChange={e => s("stepsToReproduce", e.target.value)} /></div>
          <div style={{ display: "flex", justifyContent: "flex-end", gap: 8 }}>
            <button style={btnS} onClick={() => { setModal(null); setEditTarget(null); }}>CANCEL</button>
            <button style={btnWhite} onClick={() => { if (!f.title.trim()) return; saveTicket(f); }}>{isNew ? "CREATE" : "SAVE"}</button>
          </div>
        </div>
      </div>
    );
  };

  // ── Detail Modal ──
  const DetailView = () => {
    const t = detailFull || tickets.find(x => x.id === detail.id) || detail;
    return (
      <div style={{ position: "fixed", inset: 0, background: "rgba(0,0,0,.8)", display: "flex", alignItems: "center", justifyContent: "center", zIndex: 100 }} onClick={() => closeTicketTD()}>
        <div style={{ background: C.surface, border: `1px solid ${C.border}`, width: "90%", maxWidth: 680, maxHeight: "90vh", overflow: "auto", padding: 28 }} onClick={e => e.stopPropagation()}>
          <div style={{ display: "flex", justifyContent: "space-between", alignItems: "flex-start", marginBottom: 20 }}>
            <div><div style={{ fontSize: 11, ...mono, color: C.textMuted }}>{t.id}</div><div style={{ fontSize: 22, fontWeight: 800, color: C.white, marginTop: 2, lineHeight: 1.2 }}>{t.title}</div>{t.reporter && <div style={{ fontSize: 11, ...mono, color: C.textDim, marginTop: 6 }}>REPORTED BY {t.reporter.toUpperCase()}</div>}</div>
            <div style={{ display: "flex", gap: 6 }}>
              <button style={btnS} onClick={() => { setEditTarget(t); setModal("edit"); closeTicketTD(); }}>EDIT</button>
              <button style={btnDanger} onClick={() => handleDelete(t.id)}>DEL</button>
              <button style={btnS} onClick={() => closeTicketTD()}>CLOSE</button>
            </div>
          </div>
          <div style={{ display: "grid", gridTemplateColumns: "repeat(4, 1fr)", gap: 16, marginBottom: 24 }}>
            {[["STATUS", <StatusTag status={t.status} />], ["PRIORITY", <PriorityTag priority={t.priority} />], ["TYPE", <TypeTag type={t.type} />], ["DEPT", t.department], ["REPORTER", t.reporter || "—"], ["ASSIGNEE", t.assignee], ["DCC", t.dcc || "—"], ["SHOT", t.shot || "—"], ["DUE", t.due || "—"]].map(([l, v], i) => (
              <div key={i}><div style={{ ...labelS, marginBottom: 3 }}>{l}</div><div style={{ fontSize: 13, color: C.text }}>{v}</div></div>
            ))}
          </div>
          <div style={{ display: "flex", gap: 6, marginBottom: 24 }}>
            <span style={{ ...labelS, lineHeight: "28px", marginBottom: 0, marginRight: 4 }}>MOVE:</span>
            {STATUSES.filter(s => s !== t.status).map(s => (
              <button key={s} style={{ ...btnS, fontSize: 10, padding: "4px 10px" }} onClick={() => changeStatus(t.id, s)}><StatusDot status={s} />{s.toUpperCase()}</button>
            ))}
          </div>
          {t.description && <><div style={labelS}>DESCRIPTION</div><div style={{ fontSize: 12, color: C.text, whiteSpace: "pre-wrap", padding: 12, border: `1px solid ${C.border}`, background: C.bg, marginBottom: 16, ...mono, lineHeight: 1.7 }}>{t.description}</div></>}
          {t.stepsToReproduce && <><div style={labelS}>REPRO STEPS</div><div style={{ fontSize: 12, color: C.text, whiteSpace: "pre-wrap", padding: 12, border: `1px solid ${C.border}`, background: C.bg, marginBottom: 16, ...mono, lineHeight: 1.7 }}>{t.stepsToReproduce}</div></>}
          <Divider />
          <div style={labelS}>COMMENTS [{(t.comments || []).length}]</div>
          {(t.comments || []).map((c, i) => (
            <div key={i} style={{ borderLeft: `2px solid ${C.border}`, paddingLeft: 12, marginBottom: 10, marginTop: 8 }}>
              <div style={{ display: "flex", gap: 8, marginBottom: 2 }}><span style={{ fontSize: 11, fontWeight: 700, ...mono, color: C.text }}>{c.author}</span><span style={{ fontSize: 10, color: C.textDim, ...mono }}>{c.date}</span></div>
              <div style={{ fontSize: 13, color: C.text }}>{c.text}</div>
            </div>
          ))}
          <CommentBox ticketId={t.id} onSubmit={handleComment} />
          <AttachmentSection ticketId={t.id} />
        </div>
      </div>
    );
  };

  return (
    <div style={{ display: "flex", flex: 1, overflow: "hidden" }}>
      {/* Sidebar */}
      <div style={{ width: 200, background: C.surface, borderRight: `1px solid ${C.border}`, padding: "20px 0", overflowY: "auto", flexShrink: 0 }}>
        <div style={{ padding: "0 16px", marginBottom: 24 }}>
          <div style={{ ...labelS, marginBottom: 10 }}>VIEW</div>
          {[["kanban", "BOARD"], ["list", "LIST"], ["stats", "STATS"], ["team", "TEAM"]].map(([k, l]) => (
            <div key={k} onClick={() => setView(k)} style={{ padding: "5px 8px", cursor: "pointer", fontSize: 12, ...mono, fontWeight: 600, borderLeft: view === k ? "2px solid #fff" : "2px solid transparent", color: view === k ? C.white : C.textMuted, marginBottom: 2 }}>{l}</div>
          ))}
        </div>
        <div style={{ padding: "0 16px", marginBottom: 24 }}>
          <div style={{ ...labelS, marginBottom: 10 }}>DEPT</div>
          <div onClick={() => setFilterDept("All")} style={{ padding: "4px 8px", cursor: "pointer", fontSize: 11, ...mono, display: "flex", justifyContent: "space-between", borderLeft: filterDept === "All" ? "2px solid #fff" : "2px solid transparent", color: filterDept === "All" ? C.white : C.textMuted, marginBottom: 2 }}>ALL <span>{tickets.length}</span></div>
          {departments.filter(d => deptCounts[d]).map(d => (
            <div key={d} onClick={() => setFilterDept(d)} style={{ padding: "4px 8px", cursor: "pointer", fontSize: 11, ...mono, display: "flex", justifyContent: "space-between", borderLeft: filterDept === d ? "2px solid #fff" : "2px solid transparent", color: filterDept === d ? C.white : C.textMuted, marginBottom: 2 }}>{d.toUpperCase().slice(0, 12)} <span>{deptCounts[d]}</span></div>
          ))}
        </div>
        <div style={{ padding: "0 16px", marginBottom: 24 }}>
          <div style={{ ...labelS, marginBottom: 10 }}>PRIORITY</div>
          <div onClick={() => setFilterPriority("All")} style={{ padding: "4px 8px", cursor: "pointer", fontSize: 11, ...mono, borderLeft: filterPriority === "All" ? "2px solid #fff" : "2px solid transparent", color: filterPriority === "All" ? C.white : C.textMuted, marginBottom: 2 }}>ALL</div>
          {PRIORITIES.map(p => (
            <div key={p} onClick={() => setFilterPriority(p)} style={{ padding: "4px 8px", cursor: "pointer", fontSize: 11, ...mono, borderLeft: filterPriority === p ? `2px solid ${PRIO_COLOR[p]}` : "2px solid transparent", color: filterPriority === p ? C.white : C.textMuted, marginBottom: 2 }}>{p.toUpperCase()}</div>
          ))}
        </div>
        <div style={{ padding: "0 16px" }}>
          <div style={{ ...labelS, marginBottom: 10 }}>TYPE</div>
          <div onClick={() => setFilterType("All")} style={{ padding: "4px 8px", cursor: "pointer", fontSize: 11, ...mono, borderLeft: filterType === "All" ? "2px solid #fff" : "2px solid transparent", color: filterType === "All" ? C.white : C.textMuted, marginBottom: 2 }}>ALL</div>
          {TYPES.map(t => (
            <div key={t} onClick={() => setFilterType(t)} style={{ padding: "4px 8px", cursor: "pointer", fontSize: 11, ...mono, borderLeft: filterType === t ? `2px solid ${TYPE_COLOR[t]}` : "2px solid transparent", color: filterType === t ? C.white : C.textMuted, marginBottom: 2 }}>{t.toUpperCase()}</div>
          ))}
        </div>
      </div>

      {/* Main */}
      <div style={{ flex: 1, overflow: "auto", padding: 20 }}>
        {/* Toolbar */}
        <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: 16 }}>
          <input style={{ ...inputS, width: 280 }} placeholder="SEARCH..." value={search} onChange={e => setSearch(e.target.value)} />
          <div style={{ display: "flex", gap: 8 }}>
            <button style={btnS} onClick={handleSyncDir}>SYNC DIR</button>
            <button style={btnS} onClick={handleExport}>EXPORT</button>
            <button style={btnWhite} onClick={() => { setEditTarget(null); setModal("create"); }}>+ NEW</button>
          </div>
        </div>

        {/* Kanban */}
        {view === "kanban" && (
          <div style={{ display: "flex", gap: 1, overflowX: "auto" }}>
            {STATUSES.map(status => {
              const col = filtered.filter(t => t.status === status);
              return (
                <div key={status} style={{ minWidth: 260, flex: 1, background: C.surface, display: "flex", flexDirection: "column", maxHeight: "calc(100vh - 180px)" }}>
                  <div style={{ padding: "10px 12px", borderBottom: `2px solid ${STATUS_COLOR[status]}`, display: "flex", justifyContent: "space-between", alignItems: "center" }}>
                    <span style={{ fontWeight: 700, fontSize: 11, ...mono, textTransform: "uppercase", letterSpacing: "0.1em" }}>{status}</span>
                    <span style={{ fontSize: 11, ...mono, color: C.textMuted }}>{col.length}</span>
                  </div>
                  <div style={{ overflowY: "auto", flex: 1 }}>
                    {col.map(t => <Card key={t.id} ticket={t} />)}
                    {col.length === 0 && <div style={{ textAlign: "center", padding: 24, color: C.textDim, fontSize: 11, ...mono }}>EMPTY</div>}
                  </div>
                </div>
              );
            })}
          </div>
        )}

        {/* List */}
        {view === "list" && (
          <div style={{ overflowX: "auto" }}>
            <table style={{ width: "100%", borderCollapse: "collapse" }}>
              <thead><tr>
                {["ID", "TITLE", "REPORTER", "TYPE", "PRI", "STATUS", "DEPT", "ASSIGNEE", "DUE"].map(h => (
                  <th key={h} style={{ textAlign: "left", padding: "8px 10px", ...labelS, borderBottom: `1px solid ${C.border}`, background: C.surface, position: "sticky", top: 0, zIndex: 1, marginBottom: 0 }}>{h}</th>
                ))}
              </tr></thead>
              <tbody>
                {filtered.map(t => (
                  <tr key={t.id} style={{ cursor: "pointer" }} onClick={() => openTicketTD(t)} onMouseEnter={e => e.currentTarget.style.background = C.surface2} onMouseLeave={e => e.currentTarget.style.background = ""}>
                    <td style={{ padding: "8px 10px", fontSize: 11, ...mono, color: C.textMuted, borderBottom: `1px solid ${C.border}` }}>{t.id}</td>
                    <td style={{ padding: "8px 10px", fontSize: 13, fontWeight: 600, color: C.white, borderBottom: `1px solid ${C.border}`, maxWidth: 240, overflow: "hidden", textOverflow: "ellipsis", whiteSpace: "nowrap" }}>{t.title}</td>
                    <td style={{ padding: "8px 10px", fontSize: 11, ...mono, color: C.textDim, borderBottom: `1px solid ${C.border}` }}>{t.reporter || "—"}</td>
                    <td style={{ padding: "8px 10px", borderBottom: `1px solid ${C.border}` }}><TypeTag type={t.type} /></td>
                    <td style={{ padding: "8px 10px", borderBottom: `1px solid ${C.border}` }}><PriorityTag priority={t.priority} /></td>
                    <td style={{ padding: "8px 10px", borderBottom: `1px solid ${C.border}` }}><StatusDot status={t.status} /><span style={{ fontSize: 11, ...mono, color: C.textMuted }}>{t.status}</span></td>
                    <td style={{ padding: "8px 10px", fontSize: 11, ...mono, color: C.textMuted, borderBottom: `1px solid ${C.border}` }}>{t.department}</td>
                    <td style={{ padding: "8px 10px", borderBottom: `1px solid ${C.border}` }}><span style={{ display: "flex", alignItems: "center", gap: 4, fontSize: 11, color: C.textMuted }}><Avatar name={t.assignee} size={16} />{t.assignee}</span></td>
                    <td style={{ padding: "8px 10px", fontSize: 11, ...mono, borderBottom: `1px solid ${C.border}`, color: t.due && t.status !== "Done" && t.due < new Date().toISOString().slice(0, 10) ? C.critical : C.textDim }}>{t.due || "—"}</td>
                  </tr>
                ))}
              </tbody>
            </table>
            {filtered.length === 0 && <div style={{ textAlign: "center", padding: 40, color: C.textDim, ...mono, fontSize: 11 }}>NO RESULTS</div>}
          </div>
        )}

        {/* Stats */}
        {view === "stats" && (
          <div>
            <div style={{ display: "grid", gridTemplateColumns: "repeat(5, 1fr)", gap: 1, marginBottom: 20 }}>
              {[[stats.total, "TOTAL", C.white], [stats.byStatus["In Progress"] || 0, "ACTIVE", C.inProgress], [stats.byPriority["Critical"] || 0, "CRITICAL", C.critical], [stats.byStatus["Done"] || 0, "DONE", C.done], [stats.overdue, "OVERDUE", C.high]].map(([n, l, c], i) => (
                <div key={i} style={{ background: C.surface, padding: 20, textAlign: "center" }}>
                  <div style={{ fontSize: 32, fontWeight: 800, color: c, ...mono }}>{n}</div>
                  <div style={{ fontSize: 10, color: C.textDim, ...mono, letterSpacing: "0.1em", marginTop: 4 }}>{l}</div>
                </div>
              ))}
            </div>
            <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 1 }}>
              {[
                ["STATUS",     STATUSES.map(s   => [s, stats.byStatus[s]   || 0, STATUS_COLOR[s]])],
                ["DEPARTMENT", Object.entries(stats.byDept).sort((a, b) => b[1] - a[1]).map(([d, c]) => [d, c, C.white])],
                ["PRIORITY",   PRIORITIES.map(p => [p, stats.byPriority[p] || 0, PRIO_COLOR[p]])],
                ["TYPE",       TYPES.map(t      => [t, stats.byType[t]     || 0, TYPE_COLOR[t]])],
              ].map(([title, items], idx) => (
                <div key={idx} style={{ background: C.surface, padding: 20 }}>
                  <div style={{ ...labelS, marginBottom: 16 }}>{title}</div>
                  {items.map(([name, count, color]) => {
                    const pct = stats.total ? (count / stats.total) * 100 : 0;
                    return (
                      <div key={name} style={{ marginBottom: 10 }}>
                        <div style={{ display: "flex", justifyContent: "space-between", fontSize: 11, ...mono, marginBottom: 4 }}><span style={{ color: C.textMuted }}>{name.toUpperCase()}</span><span style={{ color: C.textDim }}>{count}</span></div>
                        <div style={{ height: 2, background: C.border }}><div style={{ height: "100%", width: `${pct}%`, background: color }} /></div>
                      </div>
                    );
                  })}
                </div>
              ))}
            </div>
          </div>
        )}
        {/* Team */}
        {view === "team" && (
          <div>
            <div style={{ marginBottom: 16, fontSize: 11, color: C.textMuted, ...mono }}>{(config.users || []).length} MEMBERS</div>
            <table style={{ width: "100%", borderCollapse: "collapse" }}>
              <thead><tr>
                {["USERNAME", "NAME", "DEPARTMENT", "ROLE", "DISCORD ID", ""].map(h => (
                  <th key={h} style={{ textAlign: "left", padding: "8px 10px", ...labelS, borderBottom: `1px solid ${C.border}`, background: C.surface, position: "sticky", top: 0, zIndex: 1, marginBottom: 0 }}>{h}</th>
                ))}
              </tr></thead>
              <tbody>
                {(config.users || []).map(u => (
                  <tr key={u.username} style={{ borderBottom: `1px solid ${C.border}` }} onMouseEnter={e => e.currentTarget.style.background = C.surface2} onMouseLeave={e => e.currentTarget.style.background = ""}>
                    <td style={{ padding: "8px 10px", fontSize: 11, ...mono, color: C.textMuted }}>{u.username}</td>
                    <td style={{ padding: "8px 10px", fontSize: 13, color: C.white }}>{u.display_name}</td>
                    <td style={{ padding: "8px 10px", fontSize: 11, ...mono, color: C.textMuted }}>{u.department || "—"}</td>
                    <td style={{ padding: "8px 10px", fontSize: 11, ...mono }}><span style={{ color: u.role === "td" ? C.medium : C.textMuted }}>{u.role.toUpperCase()}</span></td>
                    <td style={{ padding: "8px 10px", fontSize: 11, ...mono, color: u.discord_id ? C.done : C.textDim }}>{u.discord_id || "—"}</td>
                    <td style={{ padding: "8px 10px" }}>
                      <button style={{ ...btnS, fontSize: 10, padding: "3px 10px" }} onClick={() => { setTeamEditUser(u); setTeamEditDiscordId(u.discord_id || ""); setTeamEditMsg(null); }}>EDIT</button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>
      {(modal === "create" || modal === "edit") && <EditModal />}
      {detail && !modal && DetailView()}
      {teamEditUser && (
        <div style={{ position: "fixed", inset: 0, background: "rgba(0,0,0,.85)", display: "flex", alignItems: "center", justifyContent: "center", zIndex: 200 }} onClick={() => setTeamEditUser(null)}>
          <div style={{ background: C.surface, border: `1px solid ${C.border}`, padding: 28, width: 440 }} onClick={e => e.stopPropagation()}>
            <div style={{ fontSize: 12, fontWeight: 700, ...mono, textTransform: "uppercase", letterSpacing: "0.1em", marginBottom: 6 }}>Edit Discord ID</div>
            <div style={{ fontSize: 11, color: C.textMuted, ...mono, marginBottom: 20 }}>{teamEditUser.display_name} · {teamEditUser.username}</div>
            <div style={{ fontSize: 11, color: C.textDim, ...mono, marginBottom: 12, lineHeight: 1.7 }}>
              Paste the user's Discord User ID (17–20 digits).<br />
              Leave empty to clear and disable notifications for this user.
            </div>
            <div style={{ marginBottom: 12 }}>
              <input
                style={inputS}
                value={teamEditDiscordId}
                onChange={e => { setTeamEditDiscordId(e.target.value); setTeamEditMsg(null); }}
                placeholder="e.g. 123456789012345678"
                autoFocus
              />
            </div>
            {teamEditMsg && <div style={{ fontSize: 11, ...mono, color: teamEditMsg.ok ? C.done : C.critical, marginBottom: 12 }}>{teamEditMsg.text}</div>}
            <div style={{ display: "flex", justifyContent: "flex-end", gap: 8 }}>
              <button style={btnS} onClick={() => setTeamEditUser(null)}>CANCEL</button>
              <button style={btnWhite} disabled={teamEditSaving} onClick={async () => {
                if (teamEditDiscordId && !/^\d{17,20}$/.test(teamEditDiscordId)) {
                  setTeamEditMsg({ ok: false, text: "Must be 17–20 digits, or empty to clear." });
                  return;
                }
                setTeamEditSaving(true); setTeamEditMsg(null);
                try {
                  await api.patch(`/api/users/${teamEditUser.username}`, { discord_id: teamEditDiscordId });
                  onRefresh();
                  setTeamEditMsg({ ok: true, text: "Saved." });
                  setTimeout(() => setTeamEditUser(null), 1000);
                } catch (e) { setTeamEditMsg({ ok: false, text: e.message }); }
                setTeamEditSaving(false);
              }}>{teamEditSaving ? "..." : "SAVE"}</button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}

// ═══════════════════════════════════════════════════════════════════════
// LOGIN
// ═══════════════════════════════════════════════════════════════════════
function LoginScreen({ onLogin }) {
  const [username, setUsername]               = useState("");
  const [lookupState, setLookupState]         = useState("idle"); // idle | loading | found | not_found | offline
  const [employee, setEmployee]               = useState(null);
  const [requiresPassword, setRequiresPassword] = useState(false);
  const [password, setPassword]               = useState("");
  const [saving, setSaving]                   = useState(false);
  const [error, setError]                     = useState("");

  const handleLookup = async () => {
    const uname = username.trim().toLowerCase();
    if (!uname) return;
    setLookupState("loading"); setEmployee(null); setRequiresPassword(false); setPassword("");
    const [empResult, preflightResult] = await Promise.allSettled([
      api.get(`/api/auth/lookup/${encodeURIComponent(uname)}`),
      api.get(`/api/auth/preflight/${encodeURIComponent(uname)}`),
    ]);
    if (empResult.status === "fulfilled") {
      setEmployee(empResult.value); setLookupState("found");
    } else {
      const msg = (empResult.reason?.message || "").toLowerCase();
      setLookupState(msg.includes("not found") ? "not_found" : "offline");
    }
    if (preflightResult.status === "fulfilled") {
      setRequiresPassword(preflightResult.value.requires_password);
    }
  };

  const handleLogin = async () => {
    const uname = username.trim().toLowerCase();
    if (!uname) { setError("Username required"); return; }
    if (requiresPassword && !password) { setError("Password required"); return; }
    setSaving(true); setError("");
    const payload = { username: uname, ...(requiresPassword ? { password } : {}) };
    try {
      const user = await api.post("/api/auth/login", payload);
      localStorage.setItem("argus_user", JSON.stringify(user));
      onLogin(user);
    } catch (e) {
      const msg = (e.message || "").toLowerCase();
      if (msg.includes("invalid password")) setError("Invalid password.");
      else if (msg.includes("not registered")) setError("You are not registered in ZFX Directory — contact your supervisor.");
      else if (msg.includes("unreachable")) setError("ZFX Directory is offline — contact IT.");
      else setError("Connection failed: " + e.message);
    }
    setSaving(false);
  };

  const canSignIn = lookupState === "found" || lookupState === "offline";

  return (
    <div style={{ background: C.bg, minHeight: "100vh", display: "flex", alignItems: "center", justifyContent: "center" }}>
      <div style={{ border: `1px solid ${C.border}`, padding: 40, width: "100%", maxWidth: 420 }}>
        <div style={{ marginBottom: 36 }}>
          <div style={{ fontSize: 28, fontWeight: 900, color: C.white, letterSpacing: "-0.02em" }}>ARGUS</div>
          <div style={{ fontSize: 11, ...mono, color: C.textDim, textTransform: "uppercase", letterSpacing: "0.15em", marginTop: 4 }}>Ticketing System</div>
        </div>

        {error && <div style={{ border: `1px solid ${C.critical}`, padding: "10px 12px", marginBottom: 20, fontSize: 12, color: C.critical, ...mono }}>{error}</div>}

        {/* Step 1 — username + look up */}
        <div style={{ marginBottom: 16 }}>
          <label style={labelS}>Username *</label>
          <div style={{ display: "flex", gap: 8 }}>
            <input
              style={{ ...inputS, flex: 1 }}
              value={username}
              onChange={e => { setUsername(e.target.value); setLookupState("idle"); setEmployee(null); }}
              placeholder="your.login"
              onKeyDown={e => { if (e.key === "Enter") handleLookup(); }}
              autoFocus
            />
            <button
              style={{ ...btnS, flexShrink: 0 }}
              onClick={handleLookup}
              disabled={lookupState === "loading" || !username.trim()}
            >{lookupState === "loading" ? "..." : "LOOK UP"}</button>
          </div>
          <div style={{ fontSize: 10, color: C.textDim, ...mono, marginTop: 6 }}>$ whoami</div>
        </div>

        {/* Found in directory */}
        {lookupState === "found" && employee && (
          <div style={{ border: `1px solid #44cc88`, padding: "14px 16px", marginBottom: 20 }}>
            <div style={{ fontSize: 10, color: "#44cc88", ...mono, fontWeight: 700, letterSpacing: "0.1em", marginBottom: 8 }}>FOUND IN DIRECTORY</div>
            <div style={{ fontSize: 15, fontWeight: 700, color: C.white }}>{employee.display_name}</div>
            <div style={{ fontSize: 11, color: C.textMuted, ...mono, marginTop: 5 }}>
              {[employee.designation, employee.department, employee.email].filter(Boolean).join("  ·  ")}
            </div>
          </div>
        )}

        {/* Not in directory — hard block */}
        {lookupState === "not_found" && (
          <div style={{ border: `1px solid ${C.critical}`, padding: "14px 16px", marginBottom: 20 }}>
            <div style={{ fontSize: 10, color: C.critical, ...mono, fontWeight: 700, letterSpacing: "0.1em", marginBottom: 6 }}>ACCESS DENIED</div>
            <div style={{ fontSize: 12, color: C.text, lineHeight: 1.6 }}>
              <strong>{username.trim()}</strong> is not registered in ZFX Directory.<br />
              Contact your supervisor or IT to have your account set up.
            </div>
          </div>
        )}

        {/* Directory offline */}
        {lookupState === "offline" && (
          <div style={{ border: `1px solid ${C.border}`, padding: "14px 16px", marginBottom: 20 }}>
            <div style={{ fontSize: 10, color: C.textMuted, ...mono, fontWeight: 700, letterSpacing: "0.1em", marginBottom: 6 }}>DIRECTORY OFFLINE</div>
            <div style={{ fontSize: 12, color: C.textMuted, lineHeight: 1.6 }}>
              ZFX Directory is unreachable. If you already have an Argus account, you can still sign in.
            </div>
          </div>
        )}

        {/* Idle prompt */}
        {lookupState === "idle" && (
          <div style={{ marginBottom: 24, fontSize: 11, color: C.textDim, ...mono }}>
            Enter your OS username and click LOOK UP to continue.
          </div>
        )}

        {/* Password field — shown for TD users */}
        {requiresPassword && canSignIn && (
          <div style={{ marginBottom: 24 }}>
            <label style={labelS}>Password *</label>
            <input
              type="password"
              style={inputS}
              value={password}
              onChange={e => setPassword(e.target.value)}
              placeholder="Enter your password"
              onKeyDown={e => { if (e.key === "Enter") handleLogin(); }}
              autoFocus
            />
          </div>
        )}

        {canSignIn && (
          <button style={{ ...btnWhite, width: "100%", textAlign: "center", padding: 14, fontSize: 13 }} onClick={handleLogin} disabled={saving}>
            {saving ? "CONNECTING..." : "SIGN IN"}
          </button>
        )}
      </div>
    </div>
  );
}

// ═══════════════════════════════════════════════════════════════════════
// APP
// ═══════════════════════════════════════════════════════════════════════
function App() {
  const stored = (() => { try { return JSON.parse(localStorage.getItem("argus_user")); } catch { return null; } })();
  const [user, setUser]       = useState(stored);
  const [tickets, setTickets] = useState([]);
  const [config, setConfig]   = useState({ team: ["Unassigned"], departments: [], dccTools: [], users: [] });
  const [role, setRole]       = useState(localStorage.getItem("argus_view") || stored?.role || "artist");
  const [loading, setLoading] = useState(!!stored);

  const currentUser = user?.username || "";

  const loadData = async () => {
    try {
      const [td, cd] = await Promise.all([api.get("/api/tickets"), api.get("/api/config")]);
      setTickets(td.items || []);
      setConfig(cd);
    } catch (e) { console.error(e); }
    setLoading(false);
  };

  useEffect(() => {
    if (user) {
      setApiUser(user.username);
      api.post("/api/auth/login", { username: user.username, display_name: user.display_name, department: user.department || "" })
        .then(u => { setUser(u); setApiUser(u.username); localStorage.setItem("argus_user", JSON.stringify(u)); if (u.role === "artist") { setRole("artist"); localStorage.setItem("argus_view", "artist"); } })
        .catch(() => {});
      loadData();
    }
  }, []);

  useEffect(() => {
    if (!user) return;
    const iv = setInterval(loadData, 15000);
    return () => clearInterval(iv);
  }, [user]);

  const handleLogin      = (u) => { setApiUser(u.username); setUser(u); setRole(u.role); localStorage.setItem("argus_view", u.role); setLoading(true); loadData(); };
  const handleLogout     = ()  => { localStorage.removeItem("argus_user"); localStorage.removeItem("argus_view"); setUser(null); setTickets([]); };
  const handleUserUpdate = (u) => { setUser(u); setRole(u.role); localStorage.setItem("argus_user", JSON.stringify(u)); };

  if (!user) return <LoginScreen onLogin={handleLogin} />;
  if (loading) return <div style={{ display: "flex", alignItems: "center", justifyContent: "center", height: "100vh", background: C.bg, color: C.textDim, ...mono, fontSize: 12, textTransform: "uppercase", letterSpacing: "0.1em" }}>LOADING...</div>;

  return (
    <div style={{ background: C.bg, color: C.text, minHeight: "100vh", display: "flex", flexDirection: "column" }}>
      {/* Header */}
      <div style={{ background: C.surface, borderBottom: `1px solid ${C.border}`, padding: "0 20px", height: 48, display: "flex", alignItems: "center", justifyContent: "space-between" }}>
        <div style={{ display: "flex", alignItems: "center", gap: 16 }}>
          <div style={{ fontWeight: 900, fontSize: 16, color: C.white, letterSpacing: "-0.02em" }}>ARGUS</div>
          <div style={{ width: 1, height: 20, background: C.border }} />
          <div style={{ fontSize: 10, ...mono, color: C.textDim, textTransform: "uppercase", letterSpacing: "0.15em" }}>{role === "artist" ? "Artist" : "Pipeline TD"}</div>
        </div>
        <div style={{ display: "flex", alignItems: "center", gap: 12 }}>
          {user.role === "td" && (
            <div style={{ display: "flex", border: `1px solid ${C.border}` }}>
              {[["artist", "ART"], ["td", "TD"]].map(([k, l]) => (
                <button key={k} onClick={() => { setRole(k); localStorage.setItem("argus_view", k); }} style={{ padding: "4px 14px", border: "none", cursor: "pointer", fontSize: 10, fontWeight: 700, ...mono, letterSpacing: "0.1em", background: role === k ? C.white : "transparent", color: role === k ? C.black : C.textDim }}>{l}</button>
              ))}
            </div>
          )}
          <div style={{ display: "flex", alignItems: "center", gap: 8 }}>
            <div style={{ fontSize: 11, ...mono, color: C.textMuted }}>{user.username}</div>
            <div style={{ width: 1, height: 14, background: C.border }} />
            <button onClick={handleLogout} style={{ background: "none", border: "none", cursor: "pointer", fontSize: 10, ...mono, color: C.textDim, textTransform: "uppercase", letterSpacing: "0.05em" }}>OUT</button>
          </div>
        </div>
      </div>
      <div style={{ flex: 1, display: "flex", flexDirection: "column", overflow: "hidden" }}>
        {role === "artist" || user.role === "artist"
          ? <ArtistPortal tickets={tickets} currentUser={currentUser} config={config} onRefresh={loadData} user={user} onUserUpdate={handleUserUpdate} />
          : <TDDashboard  tickets={tickets} config={config} currentUser={currentUser} onRefresh={loadData} />
        }
      </div>
    </div>
  );
}

ReactDOM.createRoot(document.getElementById("root")).render(<App />);
