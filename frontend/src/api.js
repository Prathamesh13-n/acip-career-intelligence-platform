export class RequestError extends Error {
  constructor(message, status) {
    super(message)
    this.status = status
  }
}

export async function api(path, { method = 'GET', body } = {}) {
  const form = body instanceof FormData
  const response = await fetch('/api' + path, {
    method,
    headers: body && !form ? { 'Content-Type': 'application/json' } : undefined,
    body: body && !form ? JSON.stringify(body) : body,
  })
  if (response.ok && response.headers.get('content-type')?.includes('application/pdf')) {
    return response.blob()
  }
  const result = await response.json().catch(() => null)
  if (!response.ok) {
    throw new RequestError(result?.error || 'The workspace service is unavailable. Try again shortly.', response.status)
  }
  if (result === null) throw new Error('The server returned an unexpected response.')
  return result
}
