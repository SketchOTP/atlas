import { getApiOrigin } from '../../lib/atlasEnv'

/** Return `/api/architect` base URL (no trailing slash). */
function architectBase() {
  return `${getApiOrigin()}/api/architect`
}

/** Fetch all Architect projects (newest first from API). */
export async function fetchProjects() {
  const res = await fetch(`${architectBase()}/projects`)
  if (!res.ok) throw new Error((await res.text()) || res.statusText)
  return res.json()
}

/** Create a project and return the created row. */
export async function createProject(name, description) {
  const res = await fetch(`${architectBase()}/projects`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ name, description: description || null }),
  })
  if (!res.ok) throw new Error((await res.text()) || res.statusText)
  return res.json()
}

/** Delete a project by id. */
export async function deleteProject(projectId) {
  const res = await fetch(`${architectBase()}/projects/${projectId}`, { method: 'DELETE' })
  if (!res.ok) throw new Error((await res.text()) || res.statusText)
  return res.json()
}

/** Load messages for a project (oldest first). */
export async function fetchMessages(projectId) {
  const res = await fetch(`${architectBase()}/projects/${projectId}/messages`)
  if (!res.ok) throw new Error((await res.text()) || res.statusText)
  return res.json()
}

/** Send a user turn; server runs Architect LM pass and returns assistant text. */
export async function sendArchitectChat(projectId, content, model) {
  const body = { content }
  if (model) body.model = model
  const res = await fetch(`${architectBase()}/projects/${projectId}/chat`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(body),
  })
  if (!res.ok) throw new Error((await res.text()) || res.statusText)
  return res.json()
}
