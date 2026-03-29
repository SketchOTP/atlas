/**
 * Opens a WebSocket connection to the Atlas real-time stream.
 * @param url — full `ws://` or `wss://` URL (caller supplies host + path).
 * @returns Browser WebSocket; caller handles `onopen` / `onmessage` / `close`.
 */
export function openDashboardSocket(url: string): WebSocket {
  return new WebSocket(url)
}
