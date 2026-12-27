import React, { useState } from 'react';
import { Link } from 'react-router-dom';
import { Feedback, Loading } from '../components/Feedback';
import { api } from '../services/api';
import { useResource } from './Discovery';
import '../styles/workspace.css';

export function usePanel(path) {
  const resource = useResource(path);
  const settings = useResource('/discovery/settings');
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');
  async function send({ url = path, method = 'POST', body, after = resource.update } = {}) {
    setBusy(true); setError('');
    try { after(await api(url, { method, body })); }
    catch (err) { setError(Object.values(err.fields || {}).join(' ') || err.message); }
    finally { setBusy(false); }
  }
  const feedback = <>{busy && <Loading text="Working on your request…"/>}<Feedback error={error}/></>;
  const disclosure = <p className="context">{settings.data?.mock
    ? 'Mock mode · Local templates use your project context. Review suggestions before adopting them.'
    : settings.data?.provider === 'ollama' ? "Local AI \u00b7 " + settings.data.model + ". Runs on the app server. Check suggestions before use."
    : 'Generation sends your brief, skills, constraints, current plan and submitted context to Gemini. Remove private information first.'}</p>;
  return { ...resource, notice: resource.notice || settings.notice, send, busy, feedback, disclosure,
    mock: settings.data?.mock };
}

export function Plan({ path, project }) {
  const { data, notice, send, busy, feedback, disclosure } = usePanel(path + '/plan');
  if (notice) return notice;
  return <section>
    <h2>Project plan</h2>{disclosure}
    <button className="button primary" disabled={busy} onClick={() => send()}>{data ? 'Regenerate plan' : 'Generate plan'}</button>
    {feedback}
    {data && <>
      {data.revision !== project.version && <p role="status">This plan is outdated. Generate a plan for the current revision.</p>}
      <p>{data.model} · Revision {data.revision} · Estimated {data.hours} person-hours</p>
      <h3>Scope</h3><p>{data.scope}</p>
      <div className="work-grid">{[['mvp','Minimum viable product'], ['enhancements','Later enhancements']].map(([key,label]) =>
        <div className="work-box" key={key}><h3>{label}</h3><ul>{data[key].map((v,i) => <li key={i}>{v}</li>)}</ul></div>)}</div>
      <h3>Modules</h3><p>{data.modules.join(' · ')}</p>
      {Object.entries({stack:'Technology choices', architecture:'Architecture', data:'Data requirements', dependencies:'Dependencies', risks:'Risks and constraints'})
        .map(([key,label]) => <div key={key}><h3>{label}</h3><p>{data[key]}</p></div>)}
      <Link to="?view=roadmap">Open roadmap</Link>
    </>}
  </section>;
}

const statuses = { todo: 'To do', doing: 'In progress', blocked: 'Blocked', done: 'Completed' };

function TaskForm({ task, tasks, save, cancel, busy }) {
  return <form onSubmit={e => {
    e.preventDefault();
    const fields = new FormData(e.currentTarget);
    save({ ...Object.fromEntries(fields), hours: Number(fields.get('hours')),
      dependency_ids: fields.getAll('dependency_ids').map(Number) });
  }}>
    <div className="work-grid">
      {Object.entries({milestone:'Milestone', title:'Task title', hours:'Estimated hours', due_date:'Due date'}).map(([key,label]) =>
        <label className="field" key={key}>{label}<input name={key} defaultValue={task[key]} required maxLength={120}
          type={key === 'hours' ? 'number' : key === 'due_date' ? 'date' : 'text'} min={key === 'hours' ? 1 : undefined} max={key === 'hours' ? 500 : undefined}/></label>)}
      <label className="field">Status<select name="status" defaultValue={task.status}>
        {Object.entries(statuses).map(([key,label]) => <option key={key} value={key}>{label}</option>)}
      </select></label>
      <label className="field">Priority<select name="priority" defaultValue={task.priority}>
        <option value="high">High</option><option value="medium">Medium</option><option value="low">Low</option>
      </select></label>
    </div>
    {Object.entries({description:'Description', criteria:'Completion criteria', notes:'Notes', blocker:'Blocker'}).map(([key,label]) =>
      <label key={key} className="field">{label}<textarea name={key} rows={2} defaultValue={task[key]}
        required={['description','criteria'].includes(key)} maxLength={key === 'blocker' ? 500 : 1600}/></label>)}
    <fieldset className="work-box"><legend>Prerequisites</legend>
      {tasks.filter(other => other.id !== task.id).map(other =>
        <label className="task-option" key={other.id}><input type="checkbox" name="dependency_ids" value={other.id}
          defaultChecked={task.dependency_ids.includes(other.id)}/>{other.title}</label>)}
    </fieldset>
    <div className="project-actions">
      <button className="button primary" disabled={busy}>Save task</button>
      <button className="button secondary" type="button" disabled={busy} onClick={cancel}>Cancel</button>
    </div>
  </form>;
}

export function Roadmap({ path }) {
  const { data, notice, send, busy, feedback, disclosure, update } = usePanel(path + '/roadmap');
  const [editing, edit] = useState(null);
  if (notice) return notice;
  const { progress, tasks } = data;
  function save(task, body) {
    send({ method: 'PATCH', url: '/tasks/' + task.id, body, after: result => { update(result); edit(null); } });
  }
  return <section>
    <h2>Development roadmap</h2>
    {data.outdated && <p className="context">This roadmap uses an earlier plan or revision. Review before replanning.</p>}
    <p role="status">{progress.total ? progress.done + ' of ' + progress.total + ' completed · ' + progress.percent + '%' : 'No tasks yet'}</p>
    <progress value={progress.percent} max="100" aria-label="Task completion"/>
    {data.deadline && <p>Profile deadline · {data.deadline}</p>}
    {data.deadline && tasks.some(t => t.status !== 'done' && t.due_date > data.deadline) &&
      <p className="context">Some tasks extend past your deadline. Review estimates, scope and availability.</p>}
    {!!progress.total && <p><strong>Next step</strong> · {progress.next} {progress.due && '· Due ' + progress.due}</p>}
    {data.can_generate ? <>
      {disclosure}
      {!!tasks.length && <p>Replanning keeps your edits and completed tasks. It replaces unfinished due dates using weekly availability and adds new tasks from a changed plan.</p>}
      <button className="button primary" onClick={() => send()} disabled={busy || !!editing}>{tasks.length ? 'Replan roadmap' : 'Generate roadmap'}</button>
    </> : <div>
      <p>Generate a plan for this project revision to unlock roadmap generation.</p>
      <Link className="button primary" to="?view=plan">Open plan</Link>
    </div>}
    {!editing && feedback}
    {!!tasks.length && <p>Roadmap {data.version} · {data.model} · Project revision {data.revision}</p>}
    {tasks.map((task,i) => <article key={task.id}>
      <p>{task.milestone} · {statuses[task.status]} · {task.priority} priority</p>
      <h3>{i + 1}. {task.title}</h3>
      {editing === task.id ? <>
        <TaskForm task={task} tasks={tasks} save={body => save(task,body)} cancel={() => edit(null)} busy={busy}/>
        {feedback}
      </> : <>
        <p>{task.description}</p>
        <p>Due {task.due_date} · {task.hours} hours</p>
        <p><strong>Completion criteria</strong> · {task.criteria}</p>
        {!!task.dependency_ids.length && <p>Requires {tasks.filter(t => task.dependency_ids.includes(t.id)).map(t => t.title).join(', ')}</p>}
        {task.notes && <p>Notes · {task.notes}</p>}{task.blocker && <p>Blocker · {task.blocker}</p>}
        <div className="project-actions">
          <button className="button secondary" disabled={busy || !!editing} onClick={() => edit(task.id)}>Edit task</button>
          <button className="button secondary" disabled={busy || !!editing} onClick={() => save(task, {status: task.status === 'done' ? 'todo' : 'done'})}>
            {task.status === 'done' ? 'Reopen task' : 'Mark complete'}</button>
        </div>
      </>}
    </article>)}
  </section>;
}

export function Upcoming() {
  const { data, notice } = useResource('/upcoming');
  if (notice) return notice;
  if (!data.length) return null;
  return <section className="discovery"><h2>Upcoming work</h2>
    {data.map(item => <article key={item.project_id}>
      <Link to={'/projects/' + item.project_id + '?view=roadmap'}>{item.title}</Link>
      <p>{item.next} {item.due && '· Due ' + item.due} · {item.percent}% complete</p>
    </article>)}
  </section>;
}
