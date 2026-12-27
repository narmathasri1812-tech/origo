import { ArrowLeft, BookOpen, ClipboardList, Route, MessageSquare, Files, GitBranch, Target, Layers } from 'lucide-react';
import React, { useState } from 'react';
import { Link, useLocation, useNavigate, useParams, useSearchParams } from 'react-router-dom';
import { Plan, Roadmap } from './Planning';
import { Assistant, Documents } from './Assistance';
import { api } from '../services/api';
import { useResource } from './Discovery';
import Analysis from './Analysis';
import { Feedback, Loading } from '../components/Feedback';

const icons = { overview: BookOpen, plan: ClipboardList, roadmap: Route, assistant: MessageSquare, documents: Files };

function Research({ project, path, onRevision }) {
  const { data, update, notice } = useResource(path);
  const terms = project.title.split(/\s+/).filter(t => t.length > 3).slice(0, 3).join(' ') || project.domain;
  const [query, setQuery] = useState(terms);
  const [filter, setFilter] = useState('');
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');
  async function run(page = 1, refresh = false) {
    setBusy(true); setError('');
    try {
      const text = refresh || page !== 1 ? data.query : query.trim();
      update(await api(path, { method: 'POST', body: { query: text, page, refresh, version: project.version } }));
      setQuery(text); setFilter('');
    } catch (err) { setError(err.message); }
    finally { setBusy(false); }
  }
  const rows = data?.results.filter(r => !filter || filter === r.source_type);
  return <><section>
    <h2>Research</h2>
    <p>Search sends only the query below to GitHub and Crossref. Remove private details. Coverage is limited and missing results cannot establish novelty.</p>
    <form onSubmit={e => { e.preventDefault(); run(); }}>
      <label className="field">Search query<input required maxLength={120} value={query} onChange={e => setQuery(e.target.value)}/></label>
      <div className="project-actions">
        <button className="button primary" disabled={busy || !!notice || !query.trim()}>Find related projects</button>
        <button type="button" className="button secondary" onClick={() => setQuery(project.features[0])}>Use first feature</button>
        <button type="button" className="button secondary" onClick={() => setQuery(terms)}>Use title keywords</button>
      </div>
    </form>
    {notice}{busy && <Loading text="Searching public metadata…"/>}<Feedback error={error}/>
    {data && <>
      {data.version !== project.version && <p className="context">Outdated results from revision {data.version}. Search again for this revision.</p>}
      <h3>Results for “{data.query}” · Page {data.page}</h3>
      <p>{data.cached ? 'Saved search' : 'New search'} · {new Date(data.retrieved_at).toLocaleString()}</p>
      <div className="context" role="status">{Object.entries(data.sources).map(([source, status]) =>
        <div key={source}>{source} · {data.cached && status === 'live' ? 'saved' : status}</div>)}</div>
      <div className="project-actions">
        <label className="field">Source<select value={filter} onChange={e => setFilter(e.target.value)}>
          <option value="">All sources</option><option>GitHub</option><option>Crossref</option>
        </select></label>
        <button className="button secondary" disabled={busy} onClick={() => run(data.page, true)}>Refresh results</button>
        {data.page > 1 && <button className="button secondary" disabled={busy} onClick={() => run(data.page - 1, true)}>Previous page</button>}
        {data.page < 10 && data.results.length > 0 && <button className="button secondary" disabled={busy} onClick={() => run(data.page + 1)}>Next page</button>}
      </div>
      {!rows.length && <p>No records to show. Check the source statuses or change the query.</p>}
      {rows.length > 0 && <details><summary>Review {rows.length} research sources</summary>
      {rows.map(row => <article key={row.source_id}>
        <h3><a href={row.url} target="_blank" rel="noopener noreferrer">{row.title}</a></h3>
        <p>{[row.source_type, row.details.year, row.details.language, row.source_id].filter(Boolean).join(' · ')}</p>
        <p>{row.excerpt || 'No public description supplied.'}</p>
      </article>)}</details>}
    </>}
  </section>
    {!notice && <Analysis key={data?.search_id || 0} project={project} path={'/projects/' + project.id}
      search={data} searching={busy} onRevision={onRevision}/>}
  </>;
}

function Editor({ project, onSave, cancel, busy }) {
  return <form onSubmit={e => {
    e.preventDefault();
    const values = Object.fromEntries(new FormData(e.currentTarget));
    onSave({ ...values, sdg: Number(values.sdg), version: project.version,
      features: values.features.split('\n').map(s => s.trim()).filter(Boolean) });
  }}>
    {['title', 'domain'].map(key => <label className="field" key={key}>{key === 'title' ? 'Title' : 'Domain'}
      <input name={key} defaultValue={project[key]} required maxLength={120}/></label>)}
    <label className="field">SDG number<input name="sdg" type="number" min="1" max="17" defaultValue={project.sdg} required/></label>
    {['problem', 'abstract', 'features'].map((key, i) => <label className="field" key={key}>
      {['Problem', 'Abstract', 'Features (one per line, up to 12, 120 characters each)'][i]}
      <textarea name={key} required rows={3} maxLength={1600} defaultValue={i === 2 ? project.features.join('\n') : project[key]}/>
    </label>)}
    <div className="project-actions">
      <button className="button primary" disabled={busy}>Save changes</button>
      <button className="button secondary" type="button" disabled={busy} onClick={cancel}>Cancel</button>
    </div>
  </form>;
}

export default function Workspace() {
  const { id } = useParams();
  const [params] = useSearchParams();
  const location = useLocation();
  const views = { plan: Plan, roadmap: Roadmap, assistant: Assistant, documents: Documents };
  const view = Object.hasOwn(views, params.get('view')) ? params.get('view') : 'overview';
  const Panel = views[view];
  const path = '/projects/' + id;
  const { data: project, notice, update } = useResource(path);
  const [editing, edit] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');
  const navigate = useNavigate();
  async function change(body) {
    if (!body && !window.confirm('Delete this project, all revisions and saved research? This cannot be undone.')) return;
    setBusy(true); setError('');
    try {
      const result = await api(path, { method: body ? 'PATCH' : 'DELETE', body });
      if (!body) navigate('/projects', { replace: true });
      else { update(result); edit(false); }
    } catch (err) { setError(Object.values(err.fields || {}).join(' ') || err.message); }
    finally { setBusy(false); }
  }
  if (notice) return notice;
  return <section className="discovery project-workspace">
    <Link className="work-back" to="/projects"><ArrowLeft/>My projects</Link>
    <h1>{project.title}</h1>
    <div className="work-meta"><span><Layers/>{project.domain}</span><span><Target/>SDG {project.sdg}</span><span><GitBranch/>Revision {project.version}</span></div>
    <nav className="work-nav" aria-label="Project workspace">
      {['overview', ...Object.keys(views)].map(key => <Link key={key} aria-current={view === key ? 'page' : undefined}
        to={'?view=' + key}>{React.createElement(icons[key])}{key === 'overview' ? 'Overview & research' : key[0].toUpperCase() + key.slice(1)}</Link>)}
    </nav>
    <Feedback error={error}/>
    {Panel ? <Panel key={location.key} path={path} project={project}/> : editing ? <Editor project={project} busy={busy} onSave={change} cancel={() => { edit(false); setError(''); }}/> : <>
      <h2>Overview</h2><p>{project.problem}</p><p>{project.abstract}</p>
      <ul>{project.features.map((feature, i) => <li key={i}>{feature}</li>)}</ul>
      {project.refinement && <details>
        <summary>Saved refinement · {project.refinement.name}</summary>
        <p>{project.refinement.model} · {project.refinement.change}</p>
        <p>{project.refinement.data}</p><p>{project.refinement.limitation}</p>
        <p>{project.refinement.validation}</p>
        <ul>{project.refinement.sources.map(s => <li key={s.url}><a href={s.url} target="_blank" rel="noopener noreferrer">{s.title}</a></li>)}</ul>
      </details>}
      <div className="project-actions">
        <button className="button secondary" disabled={busy} onClick={() => edit(true)}>Edit project</button>
        <button className="button secondary" disabled={busy} onClick={() => change()}>Delete project</button>
      </div>
      <Research key={project.version} project={project} path={path + '/research'} onRevision={update}/>
    </>}
  </section>;
}
