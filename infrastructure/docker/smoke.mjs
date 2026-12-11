import assert from 'node:assert/strict'
import { randomUUID } from 'node:crypto'
import { readFile, unlink, writeFile } from 'node:fs/promises'

const [base = 'http://127.0.0.1:8000', stateFile, mode = 'create'] = process.argv.slice(2)
let cookie = ''
async function request(path, { method = 'GET', body, status = 200 } = {}) {
  const headers = { origin: base }
  if (cookie) headers.cookie = cookie
  const form = body instanceof FormData
  if (body && !form) headers['content-type'] = 'application/json'
  const response = await fetch(base + path, {
    method, headers, body: body && !form ? JSON.stringify(body) : body,
    signal: AbortSignal.timeout(30000),
  })
  if (response.headers.has('set-cookie')) cookie = response.headers.get('set-cookie').split(';')[0]
  if (response.status !== status) throw new Error(method + ' ' + path + ' returned ' + response.status + ': ' + (await response.text()).slice(0, 600))
  if (response.headers.get('content-type')?.includes('json')) return response.json()
  return response
}
const post = (path, body) => request(path, { method: 'POST', body })
const health = await request('/api/health')
assert.equal(health.status, 'ok')
assert.match(await (await request('/')).text(), /<title>ACIP/)
if (mode === 'verify') {
  const state = JSON.parse(await readFile(stateFile, 'utf8'))
  await post('/api/auth/login', state.credentials)
  assert.equal((await request('/api/resumes/' + state.resume)).name, 'Deployment Smoke Test')
  assert.equal((await request('/api/twin')).skills.find(skill => skill.name === 'SQL').status, 'Verified')
  assert.equal(await (await request('/api/files/' + state.attachment)).text(), 'ACIP deployment evidence.')
  await request('/api/auth/me', { method: 'DELETE' })
  await request('/api/auth/me', { status: 401 })
  await unlink(stateFile)
  console.log('Restart persistence verified for database records and uploaded files.')
} else {
  const credentials = { email: 'smoke-' + randomUUID() + '@example.test', password: randomUUID() }
  await request('/api/auth/register', { method: 'POST', body: { ...credentials, name: 'Deployment Check' }, status: 201 })
  await request('/api/auth/me', { method: 'PATCH', body: { name: 'Deployment Check', goal: 'Backend Developer' } })
  const resume = await post('/api/resumes', { name: 'Deployment Smoke Test', skills: 'Python, SQL' })
  assert.match(await (await post('/api/resumes/' + resume.id + '/download')).text(), /^%PDF/)
  const comparison = await post('/api/resumes/' + resume.id + '/analyze', { description: 'Python and SQL' })
  assert.equal(comparison.score, 100)
  assert.equal(comparison.required_count, 2)
  assert.match(await (await post('/api/analyses/' + comparison.id + '/download')).text(), /^%PDF/)
  const attempt = await post('/api/verification/generate', { skill: 'SQL', mode: 'Practical' })
  const answer = 'SELECT customers.id AS customer_id, COUNT(orders.id) AS order_count FROM customers LEFT JOIN orders ON customers.id = orders.customer_id GROUP BY customers.id ORDER BY customers.id'
  const result = await post('/api/verification/submit', { id: attempt.id, answer })
  assert.equal(result.status, 'Verified')
  const dataAnswers = {
    Excel: { east_total: 175, west_total: 80, closed_count: 3, closed_average: 85 },
    Python: { valid_rows: 3, rejected_rows: 3, sales_total: 80.5 },
    Statistics: { mean: 5, median: 3, range: 7, sample_size: 5 },
  }
  for (const [skill, values] of Object.entries(dataAnswers)) {
    const exercise = await post('/api/verification/generate', { skill, mode: 'Practical' })
    const assessment = await post('/api/verification/submit', { id: exercise.id, answer: JSON.stringify(values) })
    assert.equal(assessment.score, 100)
    assert.equal(assessment.method, 'Dataset exercise')
  }
  const interview = await post('/api/interviews/start', { role: 'Backend Developer', style: 'HR' })
  assert.ok([5, 6].includes(interview.question_count))
  const session = '/api/interviews/' + interview.id
  const questions = new Set()
  let current = interview
  for (let index = 0; index < interview.question_count; index++) {
    assert.ok(current.question)
    questions.add(current.question)
    current = await post(session + '/answer', { answer: 'I prioritized the work and reviewed the result.' })
  }
  assert.equal(questions.size, interview.question_count)
  assert.equal(current.complete, true)
  assert.deepEqual(await request(session + '/report'), current)
  const original = current.answers[0]
  assert.ok(original.sample_answer)
  const retry = await post(session + '/retry/0', { answer: [...original.covered, ...original.missing].join(', ') })
  assert.equal(retry.score, 100)
  const reopened = await request(session + '/report')
  assert.deepEqual(reopened.answers[0], { ...original, retry })
  const repeat = await post('/api/interviews/start', { role: 'Backend Developer', style: 'HR' })
  assert.notEqual(repeat.question, interview.question)
  const project = await post('/api/projects', { url: 'https://github.com/pallets/flask', explanation: 'Smoke test evidence attachment.' })
  const file = new FormData()
  file.append('file', new Blob(['ACIP deployment evidence.'], { type: 'text/plain' }), 'evidence.txt')
  const attachment = await post('/api/projects/' + project.id + '/file', file)
  assert.equal(await (await request('/api/files/' + attachment.file_id)).text(), 'ACIP deployment evidence.')
  await post('/api/roadmaps/generate', { role: 'Backend Developer' })
  const preparation = await post('/api/companies/microsoft/prepare', { role: 'Backend Developer' })
  assert.ok(preparation.tools.some(tool => tool.name.includes('Azure App Service')))
  await post('/api/applications', { company: 'Smoke Test', role: 'Backend Developer', status: 'Saved' })
  const metrics = await (await request('/api/metrics')).text()
  assert.match(metrics, /acip_http_requests_total/)
  assert.match(metrics, /acip_process_cpu_seconds_total/)
  if (stateFile) await writeFile(stateFile, JSON.stringify({ credentials, resume: resume.id, attachment: attachment.file_id }), { flag: 'wx' })
  else await request('/api/auth/me', { method: 'DELETE' })
  console.log('Frontend, authentication, database, PDF, SQL and dataset assessments, interviews, file storage, roadmaps and metrics passed.')
}
