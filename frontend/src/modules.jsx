import React, { lazy, Suspense, useCallback, useEffect, useRef, useState } from 'react'
import { Link, useSearchParams } from 'react-router-dom'
import { ArrowRight, CircleCheck, CircleMinus, Download, ExternalLink, Info } from 'lucide-react'
import { api } from './api'

const AssessmentChart = lazy(() => import('./AssessmentChart'))

const fieldNames = {
  name: 'Full name', contact: 'Contact details', summary: 'Professional summary', objective: 'Career objective',
  experience: 'Experience', education: 'Education', skills: 'Skills (comma separated)', projects: 'Projects',
  certifications: 'Certifications', achievements: 'Achievements',
}
const emptyResume = { ...Object.fromEntries(Object.keys(fieldNames).map(key => [key, ''])), template: 'Classic' }
const statuses = ['Saved', 'Applied', 'Interview', 'Offer', 'Closed']

function useResource(path) {
  const [revision, setRevision] = useState(0)
  const [result, setResult] = useState({ path: null, revision: -1, value: null, error: '' })
  useEffect(() => {
    let active = true
    api(path).then(value => { if (active) setResult({ path, revision, value, error: '' }) })
      .catch(err => { if (active) setResult({ path, revision, value: null, error: err.message }) })
    return () => { active = false }
  }, [path, revision])
  const setValue = useCallback(update => {
    setResult(current => ({ path, revision, error: '', value: typeof update === 'function' ? update(current.value) : update }))
  }, [path, revision])
  const refresh = () => setRevision(current => current + 1)
  return result.path === path && result.revision === revision
    ? { ...result, setValue, refresh }
    : { path, value: null, error: '', setValue, refresh }
}

function useAction() {
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  const [message, setMessage] = useState('')
  const run = useCallback(async (operation, success = '') => {
    setBusy(true)
    setError('')
    setMessage('')
    try {
      await operation()
      setMessage(success)
    } catch (err) { setError(err.message) } finally { setBusy(false) }
  }, [])
  return { busy, error, message, run }
}

function Header({ title, description }) {
  return <div className="page-heading"><div><h1>{title}</h1><p>{description}</p></div></div>
}

function State({ action, resource }) {
  const error = action?.error || resource?.error
  return <>{error && <p className="notice error" role="alert">{error}</p>}
    {action?.message && <p className="notice success" role="status">{action.message}</p>}
    {resource && !resource.value && !resource.error && <p role="status">Loading…</p>}</>
}

function Submit({ busy, children }) {
  return <button className="button primary" disabled={busy}>{busy ? 'Working…' : children} <ArrowRight size={16} /></button>
}

function Select({ label, name, options, initial, onChange }) {
  return <label>{label}<select name={name} value={initial} required onChange={onChange}>
    {!initial && <option value="">Select {label.toLowerCase()}</option>}
    {options.map(option => <option key={option}>{option}</option>)}
  </select></label>
}

function formData(event) {
  event.preventDefault()
  return Object.fromEntries(new FormData(event.currentTarget))
}

function append(resource, record) {
  resource.setValue(current => [record, ...(current || [])])
}

function replace(resource, record) {
  resource.setValue(current => (current || []).map(item => item.id === record.id ? record : item))
}

function downloadPdf(blob, filename) {
  const url = URL.createObjectURL(blob)
  const link = document.createElement('a')
  link.href = url
  link.download = filename
  link.click()
  setTimeout(() => URL.revokeObjectURL(url), 1000)
}

function Tasks({ tasks, busy, toggle }) {
  return <ul className="task-list">{tasks.map((task, index) => <li key={task.skill}>
    <label><input type="checkbox" checked={task.done} disabled={busy} onChange={event => toggle(index, event.target.checked)} />
      <span><strong>Week {task.week} · {task.skill}</strong><small>{task.task}</small></span></label>
    {task.resource && <a className="text-link" href={task.resource} target="_blank" rel="noreferrer">Learning resource <ExternalLink size={14} /></a>}
  </li>)}</ul>
}

export function Resume() {
  const resource = useResource('/resumes')
  const action = useAction()
  const [draft, setDraft] = useState(emptyResume)
  const [id, setId] = useState(null)
  function save(event) {
    event.preventDefault()
    action.run(async () => {
      const record = await api(id ? '/resumes/' + id : '/resumes', { method: id ? 'PUT' : 'POST', body: draft })
      if (id) replace(resource, record)
      else append(resource, record)
      setId(record.id)
    }, 'Resume saved.')
  }
  function download() {
    action.run(async () => {
      const blob = await api('/resumes/' + id + '/download', { method: 'POST' })
      downloadPdf(blob, 'resume.pdf')
    })
  }
  return <><Header title="Resume Studio" description="Write, preview and export a professional resume." />
    <State action={action} resource={resource} />
    <div className="toolbar">
      <select aria-label="Choose a saved resume" value={id || ''} onChange={event => {
        const record = resource.value?.find(item => item.id === event.target.value)
        setId(record?.id || null)
        setDraft(record ? { ...emptyResume, ...record } : emptyResume)
      }}><option value="">New resume</option>{resource.value?.map(record => <option key={record.id} value={record.id}>{record.name} · {new Date(record.created).toLocaleDateString()}</option>)}</select>
      <button className="button outline" type="button" disabled={!id || action.busy} onClick={download}><Download size={17} /> Download saved PDF</button>
      <Link className="text-link" to="/ats">Check against a job description</Link>
    </div>
    <div className="two-columns">
      <form className="panel" onSubmit={save}><h2>Resume details</h2>
        <Select label="Template" options={['Classic', 'Modern']} initial={draft.template} onChange={event => setDraft({ ...draft, template: event.target.value })} />
        {Object.entries(fieldNames).map(([key, title]) => {
          const props = { value: draft[key], maxLength: 5000, onChange: event => setDraft({ ...draft, [key]: event.target.value }) }
          return <label key={key}>{title}{['name', 'contact'].includes(key) ? <input {...props} required={key === 'name'} /> : <textarea {...props} rows={3} />}</label>
        })}
        <Submit busy={action.busy}>Save resume</Submit>
      </form>
      <article className={'panel resume-preview ' + draft.template.toLowerCase()}><p className="eyebrow">LIVE PREVIEW</p>
        <h2>{draft.name || 'Your name'}</h2><p>{draft.contact}</p>
        {Object.keys(fieldNames).slice(2).map(key => draft[key] && <section key={key}><h3>{key === 'skills' ? 'Skills' : fieldNames[key]}</h3><p>{draft[key]}</p></section>)}
      </article>
    </div></>
}

function AtsEvidence({ report }) {
  if (!report.details) return null
  const { priorities, evidence } = report.details
  const all = [...report.matched, ...report.missing]
  return <div className="subsection">
    <h3>Requirement priorities</h3>
    {['required', 'preferred', 'unclassified'].map(priority => {
      const terms = all.filter(term => priorities[term] === priority)
      const missing = terms.filter(term => report.missing.includes(term))
      return <p key={priority}><strong>{priority[0].toUpperCase() + priority.slice(1)}:</strong>{' '}
        {terms.length - missing.length} of {terms.length} matched.{missing.length > 0 && ' Missing: ' + missing.join(', ')}</p>
    })}
    {Object.keys(evidence).length > 0 && <details className="score-method">
      <summary>Show resume evidence</summary>
      {report.matched.length > Object.keys(evidence).length && <p>Showing evidence for the first 60 matched terms.</p>}
      {Object.entries(evidence).map(([term, snippet]) => <p key={term}><strong>{term}:</strong>{' '}
        “{snippet.before}<mark>{snippet.match}</mark>{snippet.after}”</p>)}
    </details>}
  </div>
}

export function Ats() {
  const resumes = useResource('/resumes')
  const history = useResource('/analyses')
  const action = useAction()
  const [resume, setResume] = useState('')
  const [description, setDescription] = useState('')
  const [savedId, setSavedId] = useState('')
  const [secondId, setSecondId] = useState('')
  const [secondResume, setSecondResume] = useState('')
  const [mode, setMode] = useState('friendliness')
  const [friendliness, setFriendliness] = useState(null)
  const [sideBySide, setSideBySide] = useState(false)
  const [comparison, setComparison] = useState(null)
  const [previews, setPreviews] = useState({})
  function compare(event) {
    const body = { ...formData(event), resume }
    if (mode === 'friendliness') {
      setFriendliness(null)
      const path = savedId ? '/resumes/' + savedId + '/friendliness' : '/resumes/friendliness'
      action.run(async () => setFriendliness(await api(path, { method: 'POST', body })))
      return
    }
    setComparison(null)
    if (sideBySide) {
      action.run(async () => setComparison(await api('/analyses/compare', { method: 'POST', body: {
        description, first: { id: savedId, resume }, second: { id: secondId, resume: secondResume },
      } })))
      return
    }
    action.run(async () => append(history, await api(savedId ? '/resumes/' + savedId + '/analyze' : '/resumes/analyze', { method: 'POST', body })))
  }
  function upload(event, target = 'first') {
    const file = event.target.files[0]
    if (!file) return
    const body = new FormData()
    body.set('file', file)
    action.run(async () => {
      const result = await api(target === 'description' ? '/descriptions/upload' : '/resumes/upload', { method: 'POST', body })
      setPreviews(current => ({ ...current, [target]: { name: file.name, ...result } }))
      if (target === 'description') setDescription(result.text)
      else if (target === 'second') setSecondResume(result.text)
      else {
        setSavedId('')
        setResume(result.text)
      }
    }, 'Text extracted. Review the preview before submitting.')
    event.target.value = ''
  }
  function preview(target) {
    const result = previews[target]
    if (!result) return null
    const headings = ['experience', 'education', 'skills'].filter(section =>
      new RegExp('^\\s*' + section + '\\s*[:\\n]|^\\s*(?:work|professional|technical) ' + section + '\\b', 'im').test(result.text))
    return <p className="cell-note">Extraction preview from {result.name}: {result.text.length} characters.
      {result.truncated && ' Only the first 30,000 characters are included.'}
      {target !== 'description' && (headings.length ? ' Headings detected: ' + headings.join(', ') + '.'
        : ' No standard Experience, Education, or Skills heading was detected. Check the extracted text below.')}</p>
  }
  return <><Header title="ATS Analyzer" description="Check your resume for ATS readability or compare it with a job description." />
    <div className="two-columns"><form className="panel" onSubmit={compare} onChange={() => setFriendliness(null)}>
      <State action={action} resource={resumes} />
      <label>Check type<select value={mode} disabled={action.busy} onChange={event => setMode(event.target.value)}>
        <option value="friendliness">ATS friendliness (resume only)</option>
        <option value="match">Job match</option>
      </select></label>
      <label>Use a saved resume<select value={savedId} onChange={event => setSavedId(event.target.value)}><option value="">Use pasted or uploaded text</option>{resumes.value?.map(item => <option key={item.id} value={item.id}>{item.name}</option>)}</select></label>
      {!savedId && <><label>Upload a PDF or DOCX<input type="file" accept=".pdf,.docx" onChange={event => upload(event)} disabled={action.busy} /></label>
        {preview('first')}
        <label>Resume text<textarea rows={7} maxLength={30000} required value={resume} onChange={event => setResume(event.target.value)} /></label></>}
      {mode === 'match' && <><label className="check-label"><input type="checkbox" checked={sideBySide} disabled={action.busy} onChange={event => { setSideBySide(event.target.checked); setComparison(null) }} /> Compare two resume versions</label>
      {sideBySide && <div className="subsection"><label>Resume B<select value={secondId} onChange={event => setSecondId(event.target.value)}><option value="">Use pasted or uploaded text</option>{resumes.value?.map(item => <option key={item.id} value={item.id}>{item.name}</option>)}</select></label>
        {!secondId && <><label>Upload resume B<input type="file" accept=".pdf,.docx" onChange={event => upload(event, 'second')} disabled={action.busy} /></label>{preview('second')}
          <label>Resume B text<textarea rows={5} maxLength={30000} required value={secondResume} onChange={event => setSecondResume(event.target.value)} /></label></>}
      </div>}
      <label>Upload job description<input type="file" accept=".pdf,.docx" onChange={event => upload(event, 'description')} disabled={action.busy} /></label>
      {preview('description')}
      <label>Job description<textarea name="description" required maxLength={30000} rows={8} value={description} onChange={event => setDescription(event.target.value)} /></label></>}
      <Submit busy={action.busy}>{mode === 'friendliness' ? 'Check ATS friendliness' : sideBySide ? 'Compare both resumes' : 'Compare resume'}</Submit>
    </form><div className="stack">{mode === 'friendliness' ? <article className="panel">
      <h2>ATS friendliness report</h2>
      {friendliness ? <><p className="score"><strong>{friendliness.score}/100</strong></p>
        <p>This estimate checks the available resume text. It cannot verify visual layout or predict how an employer's ATS will process the file.</p>
        <ul className="plain-list">{friendliness.checks.map(check => <li key={check.label}>
          <div><strong>{check.label}</strong>{!check.passed && <span>{check.tip}</span>}</div>
          <span>{check.passed ? check.points : 0}/{check.points} points</span>
        </li>)}</ul>
      </> : <p>Upload, paste, or select a saved resume to see your score and checklist.</p>}
    </article> : <><State resource={history} />
      {comparison && <article className="panel"><h2>Resume comparison</h2><p>Both resumes were checked against the same job description. This comparison is displayed here for the current session.</p>
        <div className="two-columns">{[comparison.first, comparison.second].map((report, index) => <div key={index}><h3>{index === 0 ? 'A' : 'B'} · {report.name}</h3>
          <p><strong>{report.score == null ? 'Unavailable' : report.score + '%'}</strong> · {report.matched.length} of {report.required_count} matched</p>
          <p><strong>Matched:</strong> {report.matched.join(', ') || 'None'}</p><p><strong>Missing:</strong> {report.missing.join(', ') || 'None'}</p>
          <AtsEvidence report={report} /></div>)}</div>
        <div className="subsection"><p><strong>Gained in B:</strong> {comparison.gained.join(', ') || 'None'}</p><p><strong>Lost in B:</strong> {comparison.lost.join(', ') || 'None'}</p></div>
      </article>}
      {!comparison && history.value?.length === 0 && <article className="panel"><h2>Comparison report</h2><p>Your report will appear after you submit a comparison.</p></article>}
      {history.value?.map(item => <article className="panel" key={item.id}>
        <p className="eyebrow">{new Date(item.created).toLocaleDateString()} · ATS COMPARISON REPORT</p><h2 className="score">{item.score == null ? 'Unavailable' : item.score + '%'}</h2>
        {item.resume_id && <p><strong>Saved resume:</strong> {resumes.value?.find(resume => resume.id === item.resume_id)?.name || 'Saved resume'}</p>}
        <p>{item.required_count ? <><strong>{item.matched.length} of {item.required_count} job description terms matched.</strong> {item.missing.length} missing.</> : 'The job description contained no comparison terms.'}</p>
        <details className="score-method"><summary><Info size={16} /> How this score is calculated</summary>
          <p>Matched terms ÷ extracted terms × 100, rounded to the nearest whole percent. For example, 3 of 4 terms is 75%.</p>
          <p>New comparisons check known skills and skills explicitly listed in the job description. If none are found, ACIP uses distinct keywords. Common aliases like Postgres and PostgreSQL count as one skill. Optional semantic similarity is shown separately.</p>
          <p>This measures keyword overlap. It does not predict how an employer will screen or rank your application.</p>
          <p>Different resumes can tie when they match the same number of terms. Compare the matched and missing lists to see the differences.</p>
        </details>
        {item.semantic != null && <p>Local semantic similarity: <strong>{item.semantic}%</strong></p>}
        <div className="subsection"><h3 className="icon-heading"><CircleCheck size={17} /> Matched terms</h3><p>{item.matched.join(', ') || 'None found'}</p><h3 className="icon-heading"><CircleMinus size={17} /> Missing terms</h3><p>{item.missing.join(', ') || 'None identified'}</p></div>
        <AtsEvidence report={item} />
        {item.suggestions.length > 0 && <div className="subsection"><h3>Resume review</h3><ul>{item.suggestions.map(suggestion => <li key={suggestion}>{suggestion}</li>)}</ul></div>}
        {!!item.next_steps?.length && <div className="subsection"><h3>Practice and evidence checklist</h3><p>After practicing, add evidence only for skills you can demonstrate.</p>
          <ul className="plain-list">{item.next_steps.map(step => <li key={step.term}><div><strong>{step.term}</strong><span>{step.practice}</span></div></li>)}</ul>
        </div>}
        <button type="button" className="button outline" disabled={action.busy} onClick={() => action.run(async () => downloadPdf(await api('/analyses/' + item.id + '/download', { method: 'POST' }), 'ats-report.pdf'))}><Download size={16} /> Download report</button></article>)}
    </>}
    </div></div></>
}

export function Twin() {
  const resource = useResource('/twin')
  const evidence = useResource('/twin/evidence')
  const [selected, setSelected] = useState('')
  const evaluated = (evidence.value || []).filter(item => item.score != null)
  const skillOptions = [...new Set(evaluated.map(item => item.skill))]
  const series = evaluated.filter(item => item.skill === (selected || skillOptions[0])).reverse()
  return <><Header title="My Digital Twin" description="See your self-reported skills and the assessment evidence you’ve collected." />
    <article className="panel"><h2>Skill profile</h2><State resource={resource} />
      {resource.value?.skills.length === 0 && <p>Add skills in <Link to="/resumes">Resume Studio</Link> or complete a <Link to="/verification">skill assessment</Link>.</p>}
      {!!resource.value?.skills.length && <div className="table-scroll"><table><thead><tr><th>Skill</th><th>Evidence status</th><th>Rubric score</th><th>Last evaluated</th></tr></thead>
        <tbody>{resource.value.skills.map(skill => <tr key={skill.name}><td>{skill.name}</td><td><span className="badge">{skill.status}</span><small className="cell-note">{skill.source ? skill.source + ' · ' + skill.confidence + ' confidence' : 'Self-reported or awaiting evidence'}</small></td><td>{skill.score == null ? '—' : skill.score + '%'}</td><td>{skill.evaluated ? new Date(skill.evaluated).toLocaleDateString() : '—'}</td></tr>)}</tbody>
      </table></div>}
    </article><article className="panel spaced"><h2>Assessment history</h2><State resource={evidence} />
      {evidence.value?.length === 0 && <p>Your assessment attempts will appear here.</p>}
      {!!skillOptions.length && <div className="progress-chart">
        <Select label="Skill to chart" options={skillOptions} initial={selected || skillOptions[0]} onChange={event => setSelected(event.target.value)} />
        {series.length > 1 ? <Suspense fallback={<p role="status">Loading chart…</p>}><AssessmentChart series={series} /></Suspense>
          : <p>Complete another assessment for this skill to see how your score changes.</p>}
      </div>}
      <ul className="plain-list">{evidence.value?.map(item => <li key={item.id}><strong>{item.skill}</strong><span>{new Date(item.created).toLocaleDateString()} · {item.status}{item.score == null ? '' : ' · ' + item.score + '%'}</span></li>)}</ul>
    </article>
    {resource.value && <article className="panel spaced"><h2>Other career evidence</h2>
      {!resource.value.interviews.length && !resource.value.projects.length && <p>Answered interviews and reviewed projects will appear here.</p>}
      <ul className="plain-list">
        {resource.value.interviews.map(item => <li key={item.id}><strong>{item.type} interview · {item.role}</strong><Link to="/interviews">{item.answers} answers</Link></li>)}
        {resource.value.projects.map(item => <li key={item.id}><strong>{item.name}{item.language && ' · ' + item.language}</strong><Link to="/projects">{item.reflected ? 'Candidate reflection' : 'Repository review'}</Link></li>)}
      </ul>
    </article>}</>
}

export function Verification() {
  const catalog = useResource('/catalog')
  const resource = useResource('/twin/evidence')
  const skillProfile = useResource('/twin')
  const action = useAction()
  const [active, setActive] = useState(null)
  const [answer, setAnswer] = useState('')
  const [mode, setMode] = useState('Practical')
  const options = (mode === 'Practical' ? catalog.value?.practical : catalog.value?.skills) || []
  const claimed = new Set(skillProfile.value?.skills.map(item => item.name.toLowerCase()))
  const relevant = options.filter(name => claimed.has(name.toLowerCase()))
  const assessmentOptions = [...relevant, ...options.filter(name => !relevant.includes(name))]
  function start(event) {
    const body = formData(event)
    action.run(async () => {
      const item = await api('/verification/generate', { method: 'POST', body })
      setActive(item)
      setAnswer('')
      append(resource, item)
    })
  }
  function submit(event) {
    event.preventDefault()
    action.run(async () => {
      const result = await api('/verification/submit', { method: 'POST', body: { id: active.id, answer } })
      replace(resource, result)
      setActive(result)
    }, 'Assessment recorded in your Digital Twin.')
  }
  return <><Header title="Skill Verification" description="Practice applying a skill and collect preliminary rubric feedback." />
    <div className="two-columns"><article className="panel"><h2>Start an assessment</h2><State action={action} resource={catalog} /><form onSubmit={start}>
      <Select label="Assessment type" name="mode" initial={mode} options={['Practical', 'Written rubric']} onChange={event => setMode(event.target.value)} />
      {mode === 'Practical' && <p>SQL checks your query. Python, Excel and Statistics check the results you calculate from a sample dataset.</p>}
      {!!relevant.length && <p>Skills in your profile with practice available: {relevant.join(', ')}.</p>}
      <Select key={mode} label="Skill" name="skill" options={assessmentOptions} /><Submit busy={action.busy || !resource.value}>Generate question</Submit>
    </form>
    {active && <div className="subsection"><h3>{active.skill}</h3><p>{active.question}</p>
      {active.score == null ? <form onSubmit={submit}><label>{active.exercise === 'order-count' ? 'Your SQL query' : active.exercise ? 'Your results (JSON)' : 'Your explanation'}<textarea className={active.exercise ? 'code-entry' : undefined} required rows={6} maxLength={10000} value={answer} onChange={event => setAnswer(event.target.value)} /></label><Submit busy={action.busy}>Submit answer</Submit></form> :
        <><p><strong>{active.score}% {active.exercise ? 'of practical checks passed' : 'rubric coverage'}</strong> · {active.status}</p><p>{active.missing.length ? 'Revisit: ' + active.missing.join(', ') : active.exercise ? 'All practical checks passed.' : 'All rubric topics mentioned.'}</p><Link to="/digital-twin">Open Digital Twin</Link></>}
    </div>}</article>
    <article className="panel"><h2>Past attempts</h2><State resource={resource} />
      {resource.value?.length === 0 && <p>Start an assessment to see it here.</p>}
      <ul className="plain-list">{resource.value?.map(item => <li key={item.id}><strong>{item.skill}</strong><button type="button" className="text-button" onClick={() => { setAnswer(''); setActive(item) }}>{item.score == null ? 'Resume assessment' : 'View feedback'}</button></li>)}</ul>
    </article></div></>
}

export function Interviews() {
  const catalog = useResource('/catalog')
  const history = useResource('/interviews')
  const action = useAction()
  const [active, setActive] = useState(null)
  const [answer, setAnswer] = useState('')
  const report = useRef(null)
  const reportId = active?.complete ? active.id : null
  useEffect(() => {
    if (reportId) report.current?.focus()
  }, [reportId])
  function openSession(item) {
    action.run(async () => {
      setActive(await api('/interviews/' + item.id + (item.complete ? '/report' : '/question')))
      setAnswer('')
    })
  }
  function start(event) {
    const body = formData(event)
    action.run(async () => {
      const item = await api('/interviews/start', { method: 'POST', body })
      append(history, item)
      setActive(item)
      setAnswer('')
    })
  }
  function respond(event) {
    event.preventDefault()
    action.run(async () => {
      const item = await api('/interviews/' + active.id + '/answer', { method: 'POST', body: { answer } })
      replace(history, item)
      setActive(item)
      setAnswer('')
    })
  }
  function retry(event, index) {
    const body = formData(event)
    const form = event.currentTarget
    action.run(async () => {
      const result = await api('/interviews/' + active.id + '/retry/' + index, { method: 'POST', body })
      setActive(current => ({ ...current, answers: current.answers.map((item, position) =>
        index === position ? { ...item, retry: result } : item) }))
      form.reset()
    })
  }
  return <><Header title="Mock Interviews" description="Practice five or six questions in a technical or HR interview and review your scores afterward." />
    <div className="two-columns"><article className="panel"><h2>Start an interview</h2><State resource={catalog} /><form onSubmit={start}>
      <Select label="Target role" name="role" options={catalog.value?.roles || []} />
      <Select label="Interview type" name="style" options={['Technical', 'HR']} />
      <Select label="Experience level" name="level" options={['Entry level', 'Experienced']} />
      <Select label="Difficulty" name="difficulty" options={['Standard', 'Advanced']} />
      <Submit busy={action.busy || !history.value}>Start interview</Submit>
    </form>
    <section className="subsection"><h2>Interview history</h2><State resource={history} />
      {history.value?.length === 0 && <p>Your practice sessions will appear here.</p>}
      <ul className="plain-list">{history.value?.map(item => <li key={item.id}><strong>{item.role} · {item.style}</strong><button type="button" className="text-button" disabled={action.busy} onClick={() => openSession(item)}>{item.complete ? 'View report' : 'Continue'}</button></li>)}</ul>
    </section></article>
    <article className="panel">
      <State action={action} />
      {!active && <><h2>Interview session</h2><p>Start an interview or open one from your history.</p></>}
      {active && <div><h3>{active.role} · {active.style}</h3>
      {!active.complete && <form onSubmit={respond}><p>Question {active.answers.length + 1} of {active.question_count ?? 3}</p><p><strong>{active.question}</strong></p>
        <label>Your answer<textarea required rows={6} maxLength={10000} value={answer} onChange={event => setAnswer(event.target.value)} /></label><Submit busy={action.busy}>Submit answer</Submit></form>}
      {active.complete && <div><h2 ref={report} tabIndex={-1}>Interview report</h2>
        <p>{active.answers.length ? <><strong>{Math.round(active.answers.reduce((total, item) => total + item.score, 0) / active.answers.length)}% average rubric coverage.</strong> {active.answers.length} of {active.question_count ?? 3} questions answered.</> : 'No questions were answered.'}</p>
        <p>Use the rubric topics below to practice more specific examples for your next session.</p>
      </div>}
      {active.complete && active.answers.map((item, index) => <div className="subsection" key={active.id + '-' + index}><strong>{index + 1}. {item.question}</strong><p>{item.score}% rubric coverage</p>
        <p><strong>Covered:</strong> {item.covered?.join(', ') || 'No rubric topics detected'}</p>
        <p><strong>Practice next:</strong> {item.missing?.length ? item.missing.join(', ') : 'All rubric topics were mentioned'}</p>
        <details><summary>Review your answer</summary><p className="preserve">{item.answer}</p></details>
        <details><summary>{item.sample_answer ? 'View sample answer' : 'View answer outline'}</summary>
          {item.sample_answer ? <p>{item.sample_answer}</p> :
            <p>Describe the situation, explain your decision, and show how you would verify the result.</p>}
          {Boolean(item.covered?.length || item.missing?.length) && <p><strong>Rubric topics:</strong> {[...(item.covered ?? []), ...(item.missing ?? [])].join(', ')}</p>}
        </details>
        {Boolean(item.covered?.length || item.missing?.length) && <details>
          <summary>Retry this question</summary>
          <form onSubmit={event => retry(event, index)}>
            <label>New answer<textarea name="answer" required rows={4} maxLength={10000} /></label>
            <Submit busy={action.busy}>Score retry</Submit>
          </form>
        </details>}
        {item.retry && <div className="subsection" aria-live="polite">
          <p><strong>Latest retry: {item.retry.score}% rubric coverage</strong></p>
          <p><strong>Covered:</strong> {item.retry.covered.join(', ') || 'No rubric topics detected'}</p>
          <p><strong>Practice next:</strong> {item.retry.missing.join(', ') || 'All rubric topics were mentioned'}</p>
          <details><summary>Review your retry answer</summary><p className="preserve">{item.retry.answer}</p></details>
        </div>}
        {item.feedback && <p><strong>AI coaching</strong> {item.feedback}</p>}
      </div>)}
    </div>}</article></div></>
}

export function Projects() {
  const resource = useResource('/projects')
  const identity = useResource('/github/status')
  const action = useAction()
  const [searchParams] = useSearchParams()
  function submit(event) {
    const body = formData(event)
    const form = event.currentTarget
    action.run(async () => {
      append(resource, await api('/projects', { method: 'POST', body }))
      form.reset()
    }, 'Project added to your portfolio.')
  }
  function analyze(id) {
    action.run(async () => replace(resource, await api('/projects/' + id + '/analyze', { method: 'POST' })), 'Repository review updated.')
  }
  function reflect(event, id) {
    const body = formData(event)
    action.run(async () => replace(resource, await api('/projects/' + id + '/reflection', { method: 'POST', body })), 'Project reflection saved.')
  }
  function attach(event, id) {
    const file = event.target.files[0]
    if (!file) return
    const body = new FormData()
    body.set('file', file)
    event.target.value = ''
    action.run(async () => replace(resource, await api('/projects/' + id + '/file', { method: 'POST', body })), 'Project evidence uploaded.')
  }
  return <><Header title="Project Portfolio" description="Document your contribution and inspect public GitHub repository evidence." />
    {searchParams.get('github') === 'failed' && <p className="notice error" role="alert">GitHub could not complete the connection. You can try again.</p>}
    <article className="panel spaced"><div className="section-head"><h2>GitHub account</h2>
      {identity.value?.login ? <button className="button outline" disabled={action.busy} onClick={() => action.run(async () => identity.setValue(await api('/github/status', { method: 'DELETE' })))}>Disconnect</button>
        : identity.value?.configured && <a className="button outline" href="/api/github/connect">Connect GitHub</a>}</div>
      <State resource={identity} />
      {identity.value && <p>{identity.value.login ? 'Connected as @' + identity.value.login : identity.value.configured ? 'Connect your account to confirm your GitHub identity.' : 'GitHub OAuth needs server configuration. Public repositories can be reviewed by URL.'}</p>}
    </article>
    <div className="two-columns spaced"><form className="panel" onSubmit={submit}><h2>Add a project</h2><State action={action} />
      <label>GitHub URL<input name="url" type="url" placeholder="https://github.com/owner/repository" required maxLength={200} /></label>
      <label>Your contribution<textarea name="explanation" rows={6} required maxLength={3000} /></label>
      <Submit busy={action.busy || !resource.value}>Save project</Submit>
    </form><div className="stack"><State resource={resource} />
      {resource.value?.length === 0 && <article className="panel"><h2>Your projects</h2><p>Submitted repositories will appear here.</p></article>}
      {resource.value?.map(item => <article className="panel" key={item.id}><h2>{item.name}</h2><p className="preserve">{item.explanation}</p>
        <div className="toolbar"><a className="text-link" href={item.url} target="_blank" rel="noreferrer">Open GitHub <ExternalLink size={15} /></a>
          <button className="button outline" type="button" disabled={action.busy} onClick={() => analyze(item.id)}>Review public files</button></div>
        {item.review && <div className="subsection"><h3>Repository findings</h3><p>{item.review.language || 'No primary language reported'} · {item.review.test_count} test paths found in the inspected tree</p>
          <p>Documentation: {item.review.readme || 'No root README found'}</p>
          {!!item.review.readme_sections?.length && <p>README sections: {item.review.readme_sections.join(', ')}</p>}
          {item.review.truncated && <p>GitHub returned a partial tree.</p>}
          <ul>{item.review.tests.map(path => <li key={path}>{path}</li>)}</ul>
          {!!item.review.code_samples?.length && <ul>{item.review.code_samples.map(sample => <li key={sample.path}><strong>{sample.path}</strong> · {sample.lines} lines · {sample.assertions} assertions{sample.symbols.length ? ' · ' + sample.symbols.join(', ') : ''}</li>)}</ul>}
          <p><strong>Practice prompt</strong> {item.review.question}</p>
          <form onSubmit={event => reflect(event, item.id)}><label>Project reflection<textarea name="reflection" rows={4} required maxLength={5000} defaultValue={item.reflection || ''} /></label><Submit busy={action.busy}>Save reflection</Submit></form>
        </div>}
        <div className="subsection">
          <label>Attach project evidence<input type="file" accept=".pdf,.txt,.md" disabled={action.busy} onChange={event => attach(event, item.id)} /></label>
          {item.file_id && <a href={'/api/files/' + item.file_id} className="text-link">Download attachment <Download size={15} /></a>}
        </div>
      </article>)}
    </div></div></>
}

export function Roadmap({ user }) {
  const catalog = useResource('/catalog')
  const resource = useResource('/roadmaps')
  const action = useAction()
  const [role, setRole] = useState(user.goal)
  function generate(event) {
    const body = formData(event)
    action.run(async () => append(resource, await api('/roadmaps/generate', { method: 'POST', body })), 'Learning plan created.')
  }
  function toggle(id, index, done) {
    action.run(async () => replace(resource, await api('/roadmaps/' + id, { method: 'PATCH', body: { index, done } })))
  }
  return <><Header title="Career Roadmap" description="Turn your target role into a week-by-week learning plan." />
    <div className="two-columns"><form className="panel" onSubmit={generate}><h2>Build your plan</h2><State action={action} resource={catalog} />
      <Select label="Target role" name="role" options={catalog.value?.roles || []} initial={role} onChange={event => setRole(event.target.value)} />
      <Submit busy={action.busy || !resource.value}>Generate roadmap</Submit>
    </form><div className="stack"><State resource={resource} />
      {resource.value?.length === 0 && <article className="panel"><h2>Your roadmap</h2><p>Choose a target role to get a learning plan.</p></article>}
      {resource.value?.map(item => <article className="panel" key={item.id}><h2>{item.role}</h2><p>{item.tasks.filter(task => task.done).length} of {item.tasks.length} complete</p>
        {!!item.gaps?.length && <p>Evidence gaps: {item.gaps.join(', ')}</p>}
        <progress value={item.tasks.filter(task => task.done).length} max={item.tasks.length} aria-label="Roadmap progress" />
        <Tasks tasks={item.tasks} busy={action.busy} toggle={(index, done) => toggle(item.id, index, done)} /></article>)}
    </div></div></>
}

export function Jobs({ user }) {
  const action = useAction()
  const [filters, setFilters] = useState('')
  const [recommended, setRecommended] = useState(Boolean(user?.goal))
  const [saved, setSaved] = useState([])
  const endpoint = recommended ? '/jobs/recommended' : '/jobs/search?' + filters
  const resource = useResource(endpoint)
  const results = resource.path === endpoint ? resource.value : null
  function search(event) {
    const data = formData(event)
    setFilters(new URLSearchParams(data).toString())
    setRecommended(false)
    resource.refresh()
  }
  function showRecommendations() {
    setRecommended(true)
    resource.refresh()
  }
  function save(id) {
    action.run(async () => {
      await api('/jobs/save', { method: 'POST', body: { id } })
      setSaved(current => [...current, id])
    }, 'Saved in Application Tracker.')
  }
  return <><Header title="Job Discovery" description="Browse remote opportunities and find roles related to your recorded skills." />
    <article className="panel"><form onSubmit={search}>
      <div className="two-columns"><label>Title or skill<input name="q" type="search" maxLength={100} defaultValue={user?.goal || ''} /></label>
        <label>Location<input name="location" type="search" maxLength={100} placeholder="For example, India" /></label></div>
      <div className="toolbar"><button className="button primary">Search jobs</button>
        {user && <><button className="button outline" type="button" onClick={showRecommendations}>Recommended for me</button><Link to="/applications">Open Application Tracker</Link></>}
      </div>
    </form><p>Remote listings provided by <a href="https://remotive.com/" target="_blank" rel="noreferrer">Remotive</a>. Listings link directly to the source.</p></article>
    <section className="spaced"><State action={action} resource={resource.path === endpoint ? resource : { value: null }} />
      {results?.stale && <p role="status">Showing cached listings while the source reconnects.</p>}
      {results?.jobs.length === 0 && <p>{recommended ? 'Set a target role or assess a skill, then try recommendations again.' : 'No listings match these filters.'}</p>}
      <div className="action-grid">{results?.jobs.map(job => <article className="panel job-card" key={job.id}>
        <p className="eyebrow">{job.source} · {job.location || 'Remote'}</p><h2>{job.role}</h2><p>{job.company}</p>
        {!!job.matches.length && <p><strong>Skill overlap</strong> {job.matches.join(', ')}</p>}
        <div className="toolbar"><a className="text-link" href={job.url} target="_blank" rel="noreferrer">View on Remotive <ExternalLink size={15} /></a>
          {user && <button type="button" className="button outline" onClick={() => save(job.id)} disabled={action.busy || saved.includes(job.id)}>{saved.includes(job.id) ? 'Saved' : 'Save'}</button>}
        </div></article>)}</div>
    </section></>
}

export function Exploration() {
  const resource = useResource('/careers/alternatives')
  return <><Header title="Career Alternatives" description="Compare related roles with the skills recorded in your Digital Twin." /><State resource={resource} />
    <div className="action-grid">{resource.value?.map(item => <article className="panel" key={item.role}><h2>{item.role}</h2>
      <p><strong>Skills in common</strong> {item.overlap.join(', ') || 'None recorded'}</p><p><strong>Skills to explore</strong> {item.gaps.join(', ') || 'Core skills are on record'}</p>
      {!!item.verified?.length && <p><strong>Verified overlap</strong> {item.verified.join(', ')}</p>}
      <Link to="/roadmap">Plan your learning</Link></article>)}</div></>
}

export function Company() {
  const catalog = useResource('/catalog')
  const directory = useResource('/companies')
  const resource = useResource('/preparation')
  const action = useAction()
  const [selected, setSelected] = useState('')
  const company = directory.value?.find(item => item.id === selected)
  function submit(event) {
    const body = formData(event)
    const path = company ? '/companies/' + company.id + '/prepare' : '/preparation'
    action.run(async () => append(resource, await api(path, { method: 'POST', body })), 'Practice plan created.')
  }
  function update(item, index, done) {
    action.run(async () => replace(resource, await api('/preparation/' + item.id, { method: 'PATCH', body: { index, done } })))
  }
  return <><Header title="Company Preparation" description="Create a practice plan for a company and role you’re considering." />
    <div className="two-columns"><form className="panel" onSubmit={submit}><h2>Plan your preparation</h2><State action={action} resource={catalog} />
      <State resource={directory} />
      <label>Company<select value={selected} onChange={event => setSelected(event.target.value)}>
        <option value="">Enter a company</option>{directory.value?.map(item => <option key={item.id} value={item.id}>{item.name}</option>)}
      </select></label>
      {company ? <div className="subsection"><h3>Official hiring information</h3><p>{company.summary}</p><p><a className="text-link" href={company.url} target="_blank" rel="noreferrer">Read the company guide <ExternalLink size={14} /></a></p></div> :
        <label>Company name<input name="company" required maxLength={120} /></label>}
      <Select label="Target role" name="role" options={catalog.value?.roles || []} /><Submit busy={action.busy || !resource.value}>Create plan</Submit>
    </form><div className="stack"><State resource={resource} />
      {resource.value?.length === 0 && <article className="panel"><h2>Practice plans</h2><p>Create a preparation plan to get role-specific prompts.</p></article>}
      {resource.value?.map(item => <article className="panel" key={item.id}><h2>{item.company} · {item.role}</h2>
        {!!item.tools?.length && <div className="subsection"><h3>Tools to practice</h3><p>Use these suggestions to prepare. Check the job posting for the team’s requirements.</p>
          <ul className="plain-list">{item.tools.map(tool => <li key={tool.name}><div><strong>{tool.name}</strong><span>{tool.practice}</span>
            {tool.url && <a className="text-link" href={tool.url} target="_blank" rel="noreferrer">Learning guide <ExternalLink size={14} /></a>}
          </div><span className="badge">{tool.priority}</span></li>)}</ul>
        </div>}
        <div className="subsection"><h3>Practice checklist</h3>{!!item.gaps?.length && <p>Skills to practice: {item.gaps.join(', ')}</p>}
        <ul className="task-list">{item.tasks.map((task, index) => <li key={task}><label>
          <input type="checkbox" checked={item.completed ? item.completed.includes(index) : item.done} disabled={action.busy} onChange={event => update(item, index, event.target.checked)} />
          {task}</label></li>)}</ul>
        <p>{item.completed?.length ?? (item.done ? item.tasks.length : 0)} of {item.tasks.length} completed</p></div>
      </article>)}
    </div></div></>
}

export function Applications() {
  const resource = useResource('/applications')
  const action = useAction()
  function submit(event) {
    const body = formData(event)
    const form = event.currentTarget
    action.run(async () => {
      append(resource, await api('/applications', { method: 'POST', body }))
      form.reset()
    }, 'Opportunity saved.')
  }
  return <><Header title="Application Tracker" description="Keep your opportunities and their current status in one place." />
    <div className="two-columns"><form className="panel" onSubmit={submit}><h2>Add an opportunity</h2><State action={action} />
      <label>Company<input name="company" required maxLength={120} /></label><label>Role<input name="role" required maxLength={120} /></label>
      <Select label="Status" name="status" options={statuses} /><Submit busy={action.busy || !resource.value}>Add opportunity</Submit>
    </form><article className="panel"><h2>My applications</h2><State resource={resource} />
      {resource.value?.length === 0 && <p>Add a role you’re interested in or have applied for.</p>}
      <ul className="plain-list">{resource.value?.map(item => <li key={item.id}><div><strong>{item.role}</strong><span>{item.company}</span>{item.url && <a className="text-link" href={item.url} target="_blank" rel="noreferrer">Open original listing</a>}</div>
        <select aria-label={'Status for ' + item.role + ' at ' + item.company} value={item.status} disabled={action.busy} onChange={event => {
          const status = event.target.value
          action.run(async () => replace(resource, await api('/applications/' + item.id, { method: 'PATCH', body: { status } })))
        }}>{statuses.map(status => <option key={status}>{status}</option>)}</select>
      </li>)}</ul>
    </article></div></>
}

export function SettingsPage({ user, onUser }) {
  const catalog = useResource('/catalog')
  const action = useAction()
  const [goal, setGoal] = useState(user.goal)
  const [confirm, setConfirm] = useState(false)
  function save(event) {
    const body = formData(event)
    action.run(async () => onUser(await api('/auth/me', { method: 'PATCH', body })), 'Settings saved.')
  }
  function exit(remove) {
    action.run(async () => {
      await api(remove ? '/auth/me' : '/auth/logout', { method: remove ? 'DELETE' : 'POST' })
      onUser(null)
    })
  }
  return <><Header title="Settings" description="Manage your profile, target role and account." />
    <div className="two-columns"><form className="panel" onSubmit={save}><h2>Profile</h2><State action={action} resource={catalog} />
      <label>Full name<input name="name" defaultValue={user.name} required maxLength={100} /></label>
      <label>Email address<input value={user.email} readOnly /></label>
      <label>Target role<select name="goal" value={goal} onChange={event => setGoal(event.target.value)}><option value="">No target role yet</option>
        {catalog.value?.roles.map(option => <option key={option}>{option}</option>)}</select></label>
      <Submit busy={action.busy || !catalog.value}>Save settings</Submit>
    </form><article className="panel"><h2>Account</h2>
      <button className="button outline" type="button" disabled={action.busy} onClick={() => exit(false)}>Sign out</button>
      <div className="subsection"><h3>Delete account</h3><p>Permanently removes your profile and saved workspace data.</p>
        {confirm ? <div className="toolbar"><button className="button danger" type="button" disabled={action.busy} onClick={() => exit(true)}>Confirm deletion</button>
          <button className="button outline" type="button" disabled={action.busy} onClick={() => setConfirm(false)}>Cancel</button></div> :
          <button className="button outline" type="button" onClick={() => setConfirm(true)}>Delete account</button>}
      </div>
    </article></div></>
}
