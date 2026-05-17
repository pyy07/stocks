import axios from 'axios'

export const api = axios.create({ baseURL: '' })

export function wsEvents(onMessage: (data: unknown) => void) {
  const proto = location.protocol === 'https:' ? 'wss' : 'ws'
  const ws = new WebSocket(`${proto}://${location.host}/ws/events`)
  ws.onmessage = (e) => {
    try {
      onMessage(JSON.parse(e.data))
    } catch {
      onMessage(e.data)
    }
  }
  return ws
}
