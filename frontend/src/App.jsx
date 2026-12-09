import React, { useEffect, useLayoutEffect, useState } from 'react'
import { Link, NavLink, Navigate, Route, Routes, useLocation, useNavigate } from 'react-router-dom'
import { Activity, ArrowDownRight, ArrowRight, ArrowUpRight, Briefcase, Building2, ChartNoAxesCombined, Check, ChevronRight, ClipboardList, Compass, FileSearch, FileText, FolderGit2, LayoutDashboard, LogIn, Menu, Mic, Route as RouteIcon, Settings, ShieldCheck, X } from 'lucide-react'
import { api } from './api'
import { Applications, Ats, Company, Exploration, Interviews, Jobs, Projects, Resume, Roadmap, SettingsPage, Twin, Verification } from './modules'

const groups = [
  ['Workspace', [['Overview', '/', LayoutDashboard], ['Digital Twin', '/digital-twin', Activity], ['Resume Studio', '/resumes', FileText], ['ATS Analyzer', '/ats', FileSearch]]],
  ['Preparation', [['Skill Verification', '/verification', ShieldCheck], ['Mock Interviews', '/interviews', Mic], ['Project Portfolio', '/projects', FolderGit2]]],
  ['Career', [['Career Roadmap', '/roadmap', RouteIcon], ['Job Discovery', '/jobs', Briefcase], ['Career Alternatives', '/alternatives', Compass], ['Company Prep', '/companies', Building2], ['Application Tracker', '/applications', ClipboardList]]],
]

function Sidebar({ open, close, user }) {
  return <><button className={open ? 'shade visible' : 'shade'} onClick={close} aria-label="Close navigation" />
    <aside id="workspace-navigation" className={open ? 'sidebar open' : 'sidebar'}>
      <Link className="brand" to={user ? '/' : '/welcome'} onClick={close}><span className="brand-icon"><ChartNoAxesCombined size={20} /></span><span>ACIP<small>CAREER INTELLIGENCE</small></span></Link>
      <nav aria-label="Main navigation">
        {groups.map(([label, links]) => <div className="nav-group" key={label}><div className="nav-label">{label}</div>
          {links.map(([title, path, Icon]) => <NavLink key={path} to={path} end onClick={close}><Icon size={17} />{title}</NavLink>)}
        </div>)}
      </nav>
      <div className="side-foot"><NavLink to="/settings" onClick={close}><Settings size={17} /> Settings</NavLink></div>
    </aside></>
}

function HeroGraphic() {
  return <div className="hero-graphic" aria-hidden="true">
    <div className="graphic-lines" />
    <div className="graphic-node first"><FileText size={23} /></div>
    <div className="graphic-node second"><ShieldCheck size={24} /></div>
    <div className="graphic-node third"><Briefcase size={24} /></div>
    <ArrowDownRight className="graphic-arrow arrow-one" size={23} />
    <ArrowUpRight className="graphic-arrow arrow-two" size={23} />
  </div>
}

const actions = [
  { title: 'Build your resume', href: '/resumes', icon: FileText, text: 'Create a professional resume and export it when you’re ready.', color: 'blue' },
  { title: 'Check your ATS match', href: '/ats', icon: FileSearch, text: 'Compare your resume with a job description to spot missing skills.', color: 'mint' },
  { title: 'Verify your skills', href: '/verification', icon: ShieldCheck, text: 'Complete a practical assessment and build your evidence profile.', color: 'sand' },
]

function Landing({ user }) {
  return <main className="landing">
    <header className="landing-header">
      <Link className="landing-brand" to="/welcome"><span className="brand-icon"><ChartNoAxesCombined size={21} /></span> ACIP</Link>
      <div className="toolbar"><Link className="sign-in" to="/jobs">Browse jobs</Link>
        <Link className="button outline" to={user ? '/' : '/login'}>{user ? 'Workspace' : 'Sign in'}</Link></div>
    </header>
    <section className="hero landing-hero">
      <div className="hero-content"><p className="hero-label"><Compass size={16} /> CAREER INTELLIGENCE</p>
        <h1>From resume creation to verified career readiness.</h1>
        <p>Make a resume, gather evidence of your skills, and build a plan for the role you want.</p>
        <Link className="button light" to={user ? '/' : '/register'}>{user ? 'Open workspace' : 'Create an account'} <ArrowRight size={17} /></Link>
      </div><HeroGraphic />
    </section>
    <section className="action-section" aria-label="Career preparation features">
      <div className="section-head"><h2>Prepare for your next role</h2><Link to="/">Explore the workspace <ChevronRight size={15} /></Link></div>
      <div className="action-grid">{actions.map(({ title, href, icon: Icon, text, color }) => <Link className="action-card" to={href} key={href}>
        <div className="action-top"><span className={'tile-icon ' + color}><Icon size={21} /></span><ArrowUpRight className="action-arrow" size={18} /></div>
        <h3>{title}</h3><p>{text}</p>
      </Link>)}</div>
    </section>
  </main>
}

function Overview({ user }) {
  const [data, setData] = useState(null)
  const [error, setError] = useState('')
  const [attempt, setAttempt] = useState(0)
  useEffect(() => {
    let live = true
    if (user) api('/dashboard').then(result => { if (live) setData(result) }).catch(err => { if (live) setError(err.message) })
    return () => { live = false }
  }, [user, attempt])
  const roadmap = data?.roadmaps[0]
  const analysis = data?.analyses[0]
  const recent = (data?.interviews || []).filter(item => item.answers.length)
  const verified = (data?.skills || []).filter(item => item.status === 'Verified').sort((a, b) => b.score - a.score)
  const needsEvidence = (data?.skills || []).filter(item => item.status !== 'Verified')
  const initials = user ? ', ' + user.name.split(' ')[0] : ''
  return <>
    <div className="page-heading"><div><p className="eyebrow"><span /> CANDIDATE WORKSPACE</p><h1>Career overview</h1><p>Plan your next move and track the work that gets you there.</p></div>
      <Link className="button outline heading-action" to="/roadmap"><RouteIcon size={17} /> Career roadmap</Link>
    </div>
    <section className="hero">
      <div className="hero-content"><p className="hero-label"><Compass size={16} /> YOUR CAREER WORKSPACE</p>
        <h2>{user ? 'Welcome' + initials : 'Build proof of what you can do.'}</h2>
        <p>{user?.goal ? 'Your target role is ' + user.goal + '. Keep building evidence as you prepare.' : 'Build your resume, practice the skills your target role needs, and see your progress in one place.'}</p>
        <Link className="button light" to={user ? (data?.resumes.length ? '/digital-twin' : '/resumes') : '/register'}>{user ? (data?.resumes.length ? 'View your Digital Twin' : 'Create a resume') : 'Create your workspace'} <ArrowRight size={17} /></Link>
      </div><HeroGraphic />
    </section>
    <section className="action-section"><div className="section-head"><h2>What would you like to do?</h2></div>
      <div className="action-grid">{actions.map(({ title, href, icon: Icon, text, color }) => <Link to={href} className="action-card" key={href}>
        <div className="action-top"><span className={'tile-icon ' + color}><Icon size={21} /></span><ArrowUpRight className="action-arrow" size={18} /></div>
        <h3>{title}</h3><p>{text}</p>
      </Link>)}</div>
    </section>
    <section className="overview-bottom">
      <article className="panel overview-panel"><div className="section-head"><h2>Readiness snapshot</h2><Link to="/digital-twin">Digital Twin <ChevronRight size={15} /></Link></div>
        {error ? <div className="notice error" role="alert">{error} <button className="text-button" onClick={() => { setError(''); setAttempt(attempt + 1) }}>Retry</button></div> : user && !data ? <p role="status">Loading your progress…</p> :
          <div className="snapshot">
            <div><span>Skills on record</span><strong>{data?.skills.length ?? '—'}</strong><small>{data?.skills.filter(skill => skill.score !== null).length ?? 0} with assessment evidence</small></div>
            <div><span>Latest ATS estimate</span><strong>{analysis?.score == null ? '—' : analysis.score + '%'}</strong><small>{analysis ? new Date(analysis.created).toLocaleDateString() : 'Run your first comparison'}</small></div>
            <div><span>Roadmap tasks</span><strong>{roadmap ? roadmap.tasks.filter(task => task.done).length + '/' + roadmap.tasks.length : '—'}</strong><small>{roadmap?.role || 'Choose a target role'}</small></div>
          </div>}
      </article>
      <article className="panel overview-panel"><div className="section-head"><h2>Interview activity</h2><Link to="/interviews">View <ChevronRight size={15} /></Link></div>
        {recent.length ? <ul className="plain-list">{recent.map(item => <li key={item.id}><strong>{item.role}</strong><span>{item.answers.length} answers · {item.complete ? 'Completed' : 'In progress'}</span></li>)}</ul> :
          <div className="empty-inline"><span className="tile-icon quiet"><Mic size={19} /></span><div><strong>No practice sessions yet</strong><p>Your interview activity will appear here after you answer a question.</p></div></div>}
      </article>
    </section>
    {user && data && <section className="overview-bottom">
      <article className="panel overview-panel"><div className="section-head"><h2>Recent assessments</h2><Link to="/verification">Practice <ChevronRight size={15} /></Link></div>
        {data.assessments.length ? <ul className="plain-list">{data.assessments.map(item => <li key={item.id}><strong>{item.skill}</strong><span>{item.score}% · {item.status}</span></li>)}</ul> : <p>Complete a skill assessment to record your first result.</p>}
      </article>
      <article className="panel overview-panel"><div className="section-head"><h2>Next roadmap tasks</h2><Link to="/roadmap">View plan <ChevronRight size={15} /></Link></div>
        {roadmap?.tasks.some(task => !task.done) ? <ul className="plain-list">{roadmap.tasks.filter(task => !task.done).slice(0, 3).map(task => <li key={task.skill}><strong>{task.skill}</strong><span>Week {task.week}</span></li>)}</ul> : <p>{roadmap ? 'All tasks in your latest plan are complete.' : 'Generate a plan to get a week-by-week list.'}</p>}
      </article>
    </section>}
    {user && data && <section className="overview-bottom">
      <article className="panel overview-panel"><div className="section-head"><h2>Skills evidence</h2><Link to="/digital-twin">Digital Twin <ChevronRight size={15} /></Link></div>
        <p><strong>Verified:</strong> {verified.slice(0, 3).map(item => item.name).join(', ') || 'Complete a practical assessment to verify a skill.'}</p>
        {!!needsEvidence.length && <p><strong>Needs more evidence:</strong> {needsEvidence.slice(0, 3).map(item => item.name).join(', ')}</p>}
      </article>
      <article className="panel overview-panel"><div className="section-head"><h2>Career profile</h2><Link to="/settings">Settings <ChevronRight size={15} /></Link></div>
        <p>{user.goal ? 'Target role: ' + user.goal : 'Choose your target role to get career recommendations.'}</p>
        <p>{data.resumes.length ? 'Resume added' : 'Resume pending'}</p><Link className="text-link" to="/jobs">Explore job recommendations <ChevronRight size={15} /></Link>
      </article>
    </section>}
  </>
}

function Auth({ register, onUser }) {
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)
  const navigate = useNavigate()
  const location = useLocation()
  async function submit(event) {
    event.preventDefault()
    setBusy(true)
    setError('')
    try {
      const result = await api(register ? '/auth/register' : '/auth/login', { method: 'POST', body: Object.fromEntries(new FormData(event.currentTarget)) })
      onUser(result)
      navigate(location.state?.next || '/', { replace: true })
    } catch (err) { setError(err.message) } finally { setBusy(false) }
  }
  return <section className="auth panel">
    <span className="brand-icon"><ChartNoAxesCombined size={22} /></span><h1>{register ? 'Create your workspace' : 'Welcome back'}</h1>
    <p>{register ? 'Start building your career readiness profile.' : 'Sign in to pick up where you left off.'}</p>
    <form onSubmit={submit}>
      {register && <label>Full name<input name="name" required maxLength={100} autoComplete="name" /></label>}
      <label>Email address<input name="email" type="email" required maxLength={254} autoComplete="email" /></label>
      <label>Password<input name="password" type="password" required minLength={8} maxLength={128} autoComplete={register ? 'new-password' : 'current-password'} /></label>
      {error && <p className="notice error" role="alert">{error}</p>}
      <button className="button primary" disabled={busy}>{busy ? 'Please wait…' : register ? 'Create account' : 'Sign in'} <ArrowRight size={16} /></button>
    </form>
    <Link className="text-link" state={location.state} to={register ? '/login' : '/register'}>{register ? 'Already have an account? Sign in' : 'New to ACIP? Create an account'}</Link>
  </section>
}

const modules = [
  ['/digital-twin', Twin], ['/resumes', Resume], ['/ats', Ats], ['/verification', Verification],
  ['/interviews', Interviews], ['/projects', Projects], ['/roadmap', Roadmap],
  ['/alternatives', Exploration], ['/companies', Company], ['/applications', Applications], ['/settings', SettingsPage],
]

export default function App() {
  const [user, setUser] = useState(undefined)
  const [sessionError, setSessionError] = useState('')
  const [open, setOpen] = useState(false)
  const location = useLocation()
  const current = groups.flatMap(([, links]) => links).find(([, path]) => path === location.pathname)
  useLayoutEffect(() => {
    window.scrollTo(0, 0)
  }, [location.pathname])
  useEffect(() => {
    let active = true
    api('/auth/me').then(result => { if (active) setUser(result) }).catch(err => {
      if (active) {
        setUser(null)
        if (err.status !== 401) setSessionError(err.message)
      }
    })
    return () => { active = false }
  }, [])
  function updateUser(value) {
    setSessionError('')
    setUser(value)
  }
  if (location.pathname === '/welcome') return <Landing user={user} />
  return <div className="shell">
    <Sidebar open={open} close={() => setOpen(false)} user={user} />
    <div className="workspace">
      <header className="topbar"><div className="breadcrumbs"><button className="icon-button mobile-menu" aria-controls="workspace-navigation" aria-expanded={open} onClick={() => setOpen(!open)} aria-label={open ? 'Close menu' : 'Open menu'}>{open ? <X size={21} /> : <Menu size={21} />}</button><Link to="/">Workspace</Link><ChevronRight size={15} /><strong>{current?.[0] || ({ '/login': 'Sign in', '/register': 'Register', '/settings': 'Settings' })[location.pathname] || 'Page'}</strong></div>
        <div className="account">{user ? <Link to="/settings" className="account-link"><span className="avatar">{user.name.slice(0, 1).toUpperCase()}</span><span>{user.name}</span></Link> :
          <><Link className="sign-in" to="/login"><LogIn size={16} /> Sign in</Link><Link className="button primary compact" to="/register">Get started <ArrowRight size={15} /></Link></>}
        </div>
      </header>
      <main id="main-content" className="content">
        {sessionError && <p className="notice error" role="alert">{sessionError}</p>}
        <Routes>
          <Route path="/" element={<Overview key={user?.id || 'guest'} user={user} />} />
          <Route path="/login" element={user ? <Navigate to="/" replace /> : <Auth key="login" onUser={updateUser} />} />
          <Route path="/register" element={user ? <Navigate to="/" replace /> : <Auth key="register" register onUser={updateUser} />} />
          <Route path="/jobs" element={<Jobs key={user?.id || 'public'} user={user} />} />
          {modules.map(([path, Page]) => <Route key={path} path={path} element={user === undefined ? <p role="status">Loading your workspace…</p> :
            user ? <Page key={path} user={user} onUser={updateUser} /> : <Navigate to="/login" state={{ next: path }} replace />} />)}
          <Route path="*" element={<section className="panel"><h1>Page unavailable</h1><Link to="/">Return to overview</Link></section>} />
        </Routes>
      </main>
      <footer className="footer"><span>ACIP Career Intelligence</span><span><Check size={14} /> Evidence-based career readiness</span></footer>
    </div>
  </div>
}
