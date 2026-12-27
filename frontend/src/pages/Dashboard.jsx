import { Projects } from './Discovery';
import { Upcoming } from './Planning';
import React from 'react';
import { Link } from 'react-router-dom';
import { ArrowRight, CheckCircle2, Circle, UserRound, GraduationCap } from 'lucide-react';
import { useAuth } from '../features/AuthContext';
import { completion, sections } from '../features/profile';
import { useProfile } from '../hooks/useProfile';
import { Feedback, Loading } from '../components/Feedback';

export default function Dashboard() {
  const { user }=useAuth();
  const {profile,loading,error,reload}=useProfile();
  const metrics=profile && completion(profile);
  return <>
    <div className="page-heading"><div><h1>Welcome, {user.full_name.split(' ')[0]}</h1><p>Set up your profile and prepare for your next academic project.</p></div></div>
    {loading?<Loading text="Loading your workspace…"/>:error?<div><Feedback error={error}/><button className="button secondary" onClick={reload}>Try again</button></div>:profile&&<>
      <Projects compact/>
      <Upcoming/>
      <section className="profile-summary"><div className="section-header"><h2>At a glance</h2><Link className="text-link" to="/profile">Edit profile <ArrowRight size={16}/></Link></div><dl className="summary-grid"><div><dt><GraduationCap size={18}/> Academic program</dt><dd>{[profile.degree,profile.department].filter(Boolean).join(' · ')||'Not added'}</dd></div><div><dt>Technical skills</dt><dd>{profile.skills.length?profile.skills.map(s=>s.name).join(', '):'Not added'}</dd></div><div><dt>Preferred domains</dt><dd>{profile.domains.join(', ')||'Not added'}</dd></div></dl></section>
      <section className="dashboard-section setup-panel">
        <div className="setup-content"><div className="section-icon"><UserRound size={23}/></div><h2>{metrics.percent===100?'Your profile is ready':'Complete your student profile'}</h2><p>{metrics.percent===100?'Your academic details, skills and project preferences are saved. Keep them up to date.':'Add your academic details, skills and interests so recommendations can reflect your goals.'}</p><Link className="button primary" to="/profile">{metrics.percent===100?'Review profile':'Continue profile'}<ArrowRight size={18}/></Link></div>
        <div className="setup-progress"><div className="progress-header"><span>Profile completion</span><strong>{metrics.percent}%</strong></div><progress max={100} value={metrics.percent} aria-label="Profile completion"/><p className="hint">{metrics.completed} of {metrics.total} sections complete</p><ul className="checklist">{sections.map(section=><li key={section.anchor}>{section.complete(profile)?<CheckCircle2 className="complete" size={19} aria-label="Complete"/>:<Circle className="incomplete" size={19} aria-label="Incomplete"/>}<Link to={'/profile#'+section.anchor}>{section.label}</Link></li>)}</ul></div>
      </section>
    </>}
  </>;
}
