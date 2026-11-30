const BASE = (import.meta.env.VITE_API_BASE || '').replace(/\/$/, '')

async function readError(res) {
  try {
    const data = await res.json()
    return data.detail || `请求失败（${res.status}）`
  } catch {
    return `请求失败（${res.status}）`
  }
}

export async function ask(question) {
  const res = await fetch(`${BASE}/api/chat`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ question }),
  })
  if (!res.ok) throw new Error(await readError(res))
  return res.json()
}

export async function streamChat(question, { onSources, onToken, onDone } = {}) {
  const res = await fetch(`${BASE}/api/chat/stream`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ question }),
  })
  if (!res.ok) throw new Error(await readError(res))

  if (!res.body) {
    const data = await ask(question)
    onSources?.(data.sources || [])
    onToken?.(data.answer || '')
    onDone?.()
    return
  }

  const reader = res.body.getReader()
  const decoder = new TextDecoder('utf-8')
  let buffer = ''
  let finished = false

  const consume = (block) => {
    const data = block
      .split('\n')
      .filter((line) => line.startsWith('data:'))
      .map((line) => line.slice(5).trim())
      .join('\n')
    if (!data) return

    const payload = JSON.parse(data)
    if (payload.type === 'sources') onSources?.(payload.sources || [])
    if (payload.type === 'token') onToken?.(payload.content || '')
    if (payload.type === 'error') throw new Error(payload.message || '问答服务异常')
    if (payload.type === 'done' && !finished) {
      finished = true
      onDone?.()
    }
  }

  while (true) {
    const { done, value } = await reader.read()
    if (done) break
    buffer += decoder.decode(value, { stream: true })
    const blocks = buffer.split('\n\n')
    buffer = blocks.pop() || ''
    for (const block of blocks) consume(block)
  }

  buffer += decoder.decode()
  if (buffer.trim()) consume(buffer)
  if (!finished) onDone?.()
}
