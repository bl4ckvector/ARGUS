/**
 * Centralised API client.
 * Call setUser(username) once after login — every subsequent request
 * automatically includes X-Argus-User so the server can auth the caller.
 */

let _username = null;

export function setUser(username) {
  _username = username;
}

function authHeaders() {
  const h = { "Content-Type": "application/json" };
  if (_username) h["X-Argus-User"] = _username;
  return h;
}

async function checkOk(res) {
  if (!res.ok) {
    let msg = res.statusText;
    try { const b = await res.json(); msg = b.detail || msg; } catch {}
    throw new Error(msg);
  }
  return res.json();
}

export const api = {
  get:    (url)          => fetch(url, { headers: authHeaders() }).then(checkOk),
  post:   (url, body)    => fetch(url, { method: "POST",   headers: authHeaders(), body: JSON.stringify(body) }).then(checkOk),
  patch:  (url, body)    => fetch(url, { method: "PATCH",  headers: authHeaders(), body: JSON.stringify(body) }).then(checkOk),
  del:    (url)          => fetch(url, { method: "DELETE", headers: authHeaders() }).then(checkOk),
  // Multipart upload — browser sets Content-Type with boundary automatically
  upload: (url, formData) => fetch(url, { method: "POST", headers: { "X-Argus-User": _username }, body: formData }).then(checkOk),
};
