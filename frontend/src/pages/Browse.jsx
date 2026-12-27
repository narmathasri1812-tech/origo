import Mascot from '../components/Mascot';
import React, { useEffect, useRef, useState } from 'react';
import { Link, Navigate } from 'react-router-dom';
import { X } from 'lucide-react';
import Brand from '../components/Brand';
import { Feedback, Loading } from '../components/Feedback';
import { useAuth } from '../features/AuthContext';
import { api } from '../services/api';
import AuthPage from './AuthPage';
import '../styles/browse.css';

const examples = [
  { id: 'revision', title: 'Revision planner', area: 'Education · Beginner', summary: 'Help students decide what to revise next using their quiz history.' },
  { id: 'canteen', title: 'Campus meal forecast', area: 'Data science · Intermediate', summary: 'Estimate how many meals a canteen should prepare to reduce food waste.' },
  { id: 'access', title: 'Step-free campus map', area: 'Accessibility · Intermediate', summary: 'Help students find routes between buildings that avoid stairs.' },
];

function Brief({ id }) {
  const [data, setData] = useState(null);
  const [error, setError] = useState('');
  const [attempt, setAttempt] = useState(0);
  useEffect(() => {
    let active = true;
    api('/examples/' + id).then(result => {
      if (active) setData(result);
    }).catch(err => { if (active) setError(err.message); });
    return () => { active = false; };
  }, [id, attempt]);
  if (error) return <><Feedback error={error}/><button className="button secondary" onClick={() => {
    setError(''); setAttempt(attempt + 1);
  }}>Try again</button></>;
  if (!data) return <Loading text="Loading project details…"/>;
  return <><h3>What to build</h3><p>{data.scope}</p><h3>How to evaluate it</h3><p>{data.evaluation}</p></>;
}

function ProjectDialog({ selection, close }) {
  const { user } = useAuth();
  const dialog = useRef(null);
  const [register, setRegister] = useState(false);
  useEffect(() => { dialog.current?.showModal(); }, []);
  useEffect(() => {
    dialog.current?.querySelector('input, h2')?.focus();
  }, [register, user]);
  if (user && !selection.id) return <Navigate to="/discover"/>;
  const title = selection.title;
  return <dialog className="project-dialog" ref={dialog} aria-label={title} onClose={close}>
    <button className="icon-button dismiss" aria-label="Close" onClick={() => dialog.current.close()}><X/></button>
    {!user ? <AuthPage key={String(register)} register={register} onSwitch={() => setRegister(!register)}
      purpose={(register ? 'Create an account' : 'Sign in') + ' to view ' + title + '.'}/>
      : <section>
        <h2 tabIndex={-1}>{title}</h2>
        <Brief id={selection.id}/>
      </section>}
  </dialog>;
}

export default function Browse() {
  const { user } = useAuth();
  const [selection, setSelection] = useState(null);
  return <div className="browse">
    <a className="skip-link" href="#main-content">Skip to content</a>
    <header><Brand/><Link className="button secondary" to={user ? '/dashboard' : '/login'}>{user ? 'Dashboard' : 'Sign in'}</Link></header>
    <main id="main-content" tabIndex={-1}>
      <div className="mascot-title"><Mascot size={68}/><h1>Explore project ideas</h1></div>
      <p>Browse sample academic projects by topic and difficulty.</p>
      <button className="button primary" aria-haspopup="dialog" onClick={() => setSelection({ title: 'Recommended projects' })}>Recommended projects</button>
      <div className="samples">{examples.map(project => <article key={project.id}>
        <span>{project.area}</span><h2>{project.title}</h2><p>{project.summary}</p>
        <button className="button secondary" aria-haspopup="dialog" aria-label={'View project details for ' + project.title}
          onClick={() => setSelection(project)}>View project details</button>
      </article>)}</div>
    </main>
    {selection && <ProjectDialog selection={selection} close={() => setSelection(null)}/>}
  </div>;
}
