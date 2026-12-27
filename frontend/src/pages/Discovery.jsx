import React, { useEffect, useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { ClipboardList, Files, Info, Route } from 'lucide-react';
import IdeaCard from '../components/IdeaCard';
import ProjectCatalogue from '../components/ProjectCatalogue';
import { api } from '../services/api';
import { sdgLabels } from '../features/profile';
import { Feedback, Loading } from '../components/Feedback';
import '../styles/discovery.css';

export function useResource(path) {
  const [state, set] = useState({ loading: true });
  const [attempt, retry] = useState(0);
  useEffect(() => {
    let active = true;
    set({ loading: true });
    api(path).then(data => { if (active) set({ data }); })
      .catch(err => { if (active) set({ error: err.message }); });
    return () => { active = false; };
  }, [path, attempt]);
  const notice = state.loading ? <Loading/> : state.error ? <>
    <Feedback error={state.error}/>
    <button className="button secondary" onClick={() => retry(attempt + 1)}>Try again</button>
  </> : null;
  return { data: state.data, update: data => set({ data }), notice };
}

export function Projects({ compact = false }) {
  const { data, notice } = useResource('/projects');
  const Heading = compact ? 'h2' : 'h1';
  return <section className="discovery">
    <div className="project-actions"><Heading>{compact ? 'Recent projects' : 'My projects'}</Heading>
      <Link className="button primary" to="/discover">Discover projects</Link></div>
    {notice}
    {data?.length === 0 && <p>No saved projects yet. Save an idea from Discover to open its plan, roadmap and documents.</p>}
    {data?.slice(0, compact ? 3 : undefined).map(p => <article className="saved-project-row" key={p.id}>
      <h3><Link to={'/projects/' + p.id}>{p.title}</Link></h3>
      <nav className="project-tools" aria-label={'Tools for ' + p.title}>
        <Link to={'/projects/' + p.id + '?view=plan'}><ClipboardList/>Plan</Link>
        <Link to={'/projects/' + p.id + '?view=roadmap'}><Route/>Roadmap</Link>
        <Link to={'/projects/' + p.id + '?view=documents'}><Files/>Documents</Link>
      </nav>
      <p>{p.domain} · SDG {p.sdg} · Revision {p.version} · Updated {new Date(p.updated_at).toLocaleDateString()}</p>
    </article>)}
    {compact && data?.length > 3 && <Link to="/projects">All saved projects</Link>}
  </section>;
}

export default function Discovery() {
  const [module,setModule]=useState('recommended');
  const history = useResource('/recommendations');
  const settings = useResource('/discovery/settings');
  const [index, select] = useState(0);
  const [busy, setBusy] = useState('');
  const [error, setError] = useState('');
  const [keyword, search] = useState('');
  const [sdg, setSdg] = useState('');
  const [level, setLevel] = useState('');
  const [hours, setHours] = useState('');
  const navigate = useNavigate();
  const batch = history.data?.[index];
  const ideas = batch?.ideas.filter(i => (!level || level === i.difficulty)
    && (!hours || i.hours <= Number(hours)) && (!sdg || Number(sdg) === i.sdg)
    && [i.title, i.domain, i.abstract, ...i.skills].join(' ').toLowerCase().includes(keyword.trim().toLowerCase()));
  function reset() { search(''); setSdg(''); setLevel(''); setHours(''); }
  async function submit(idea) {
    setError(''); setBusy(idea ? 'Saving project…' :
      settings.data?.provider === 'ollama' && !settings.data.mock
        ? 'Generating ideas locally. This can take a minute…' : 'Preparing ideas…');
    try {
      if (idea) {
        const { title, domain, sdg, abstract, problem, features } = idea;
        const project = await api('/projects', { method: 'POST', body: { title, domain, sdg, abstract, problem, features } });
        navigate('/projects/' + project.id);
      } else {
        const result = await api('/recommendations', { method: 'POST' });
        history.update([result, ...history.data].slice(0, 10));
        select(0); reset();
      }
    } catch (err) { setError(err.message); }
    finally { setBusy(''); }
  }
  return <section className="discovery ideas">
    <h1>Discover projects</h1>
    <nav className="discover-switch" aria-label="Discovery modules">
      <button className="button secondary" aria-pressed={module==='recommended'} onClick={()=>setModule('recommended')}>Recommended projects</button>
      <button className="button secondary" aria-pressed={module==='catalogue'} onClick={()=>setModule('catalogue')}>Project catalogue</button>
    </nav>
    {module==='catalogue' && <><ProjectCatalogue save={submit} busy={!!busy}/><Feedback error={error}/>{busy && <Loading text={busy}/>}</>}
    <div hidden={module!=='recommended'}>
    <h2>Recommended projects</h2>
    <p>Ideas based on your skills and interests. <Link to="/profile">Review student profile</Link></p>
    {settings.notice}{history.notice}
    {settings.data && <p className="idea-mode"><Info aria-hidden="true"/>{settings.data.mock
      ? 'Mock mode · Local examples ranked using your profile.'
    : settings.data?.provider === 'ollama' ? "Local AI runs on the app server. Check suggestions before use."
      : 'Generating ideas sends skills, interests, goals, SDGs and project constraints to the AI service. Keep personal details out of these fields.'}</p>}
    <div className="project-actions">
      <button className="button primary" disabled={!!busy || !settings.data || !history.data} onClick={() => submit()}>Generate ideas</button>
      {batch && <label className="field">Saved suggestions<select value={index} onChange={e => { select(Number(e.target.value)); reset(); }}>
        {history.data.map((r, n) => <option key={r.id} value={n}>{new Date(r.created_at).toLocaleString()} · {r.model === 'mock-v1' ? 'Mock suggestions' : 'AI suggestions'}</option>)}
      </select></label>}
    </div>
    {busy && <Loading text={busy}/>}<Feedback error={error}/>
    {batch && <>
      <div className="project-actions idea-filters">
        <label className="field">Topic or skill<input type="search" value={keyword} onChange={e => search(e.target.value)}/></label>
        <label className="field">Difficulty<select value={level} onChange={e => setLevel(e.target.value)}>
          <option value="">All levels</option>{['Beginner','Intermediate','Advanced'].map(v => <option key={v}>{v}</option>)}
        </select></label>
        <label className="field">SDG<select value={sdg} onChange={e => setSdg(e.target.value)}>
          <option value="">All goals</option>{sdgLabels.map((s, n) => <option key={s} value={n + 1}>{n + 1}. {s}</option>)}
        </select></label>
        <label className="field">Max hours<input type="number" min="1" value={hours} onChange={e => setHours(e.target.value)}/></label>
        <button className="button secondary" onClick={reset}>Clear filters</button>
      </div>
      {!ideas.length && <p role="status">No ideas match these filters.</p>}
      {!!ideas.length && <p className="idea-results" role="status">
        {batch.model === 'mock-v1' ? 'Mock suggestions' : 'AI suggestions'} &middot; Showing {ideas.length} of {batch.ideas.length}
      </p>}
      {ideas.map(idea => <IdeaCard key={batch.id + '-' + batch.ideas.indexOf(idea)}
        idea={idea} budget={batch.preferences.budget} busy={!!busy} save={() => submit(idea)}/> )}
    </>}
    </div>
  </section>;
}
