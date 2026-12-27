import React, { useEffect, useState } from 'react';
import { useLocation } from 'react-router-dom';
import { Plus, Trash2, Save, CheckCircle2 } from 'lucide-react';
import { useProfile } from '../hooks/useProfile';
import { useAuth } from '../features/AuthContext';
import { api } from '../services/api';
import { emptyProfile, completion, sdgLabels, sections } from '../features/profile';
import Field from '../components/Field';
import { Feedback, Loading } from '../components/Feedback';

const levels = ['Beginner','Intermediate','Advanced'];
const yearOptions = ['1st year','2nd year','3rd year','4th year','5th year','Postgraduate','Other'];
const split = value => value.split(',').map(x=>x.trim()).filter(Boolean);

function ProfileEditor({profile, onSaved}) {
  const [form,setForm]=useState({...emptyProfile,...profile});
  const [interests,setInterests]=useState(profile.interests.join(', '));
  const [domains,setDomains]=useState(profile.domains.join(', '));
  const [errors,setErrors]=useState({});
  const [message,setMessage]=useState('');
  const [success,setSuccess]=useState('');
  const [saving,setSaving]=useState(false);
  const [sdg,setSdg]=useState('');
  const {hash}=useLocation();
  const metrics=completion({...form,interests:split(interests),domains:split(domains),skills:form.skills.filter(s=>s.name.trim())});
  useEffect(()=>{if(hash) document.getElementById(hash.slice(1))?.scrollIntoView({block:'start'});},[hash]);
  const update=(key,value)=>{setForm(f=>({...f,[key]:value}));setErrors(e=>({...e,[key]:undefined}));setSuccess('');};
  const setSkill=(index,key,value)=>update('skills',form.skills.map((s,i)=>i===index?{...s,[key]:value}:s));
  const input=(key,label,options={})=><Field label={label} id={key} error={errors[key]} hint={options.hint}><input name={key} value={form[key]??''} onChange={e=>update(key,options.type==='number'?(e.target.value===''?null:Number(e.target.value)):e.target.value)} type={options.type||'text'} maxLength={options.maxLength} min={options.min} max={options.max} placeholder={options.placeholder}/></Field>;
  const select=(key,label,options)=><Field label={label} id={key} error={errors[key]}><select value={form[key]} onChange={e=>update(key,e.target.value)}><option value="">Select {label.toLowerCase()}</option>{options.map(o=><option key={o}>{o}</option>)}</select></Field>;
  async function save(event) {
    event.preventDefault();setSuccess('');setMessage('');setErrors({});
    const next={...form,interests:split(interests),domains:split(domains),skills:form.skills.map(s=>({...s,name:s.name.trim()}))};
    delete next.updated_at;
    if(next.skills.some(s=>!s.name)){setErrors({skills:'Enter a name for each skill, or remove empty rows.'});setMessage('Check your technical skills.');return;}
    if(next.full_name && next.full_name.trim().length<2){setErrors({full_name:'Enter at least two characters.'});setMessage('Check your name.');return;}
    setSaving(true);
    try {const saved=await api('/profile',{method:'PUT',body:next});setForm({...emptyProfile,...saved});setInterests(saved.interests.join(', '));setDomains(saved.domains.join(', '));onSaved(saved);setSuccess('Your profile has been saved.');}
    catch(err){setErrors(err.fields||{});setMessage(err.message);}
    finally{setSaving(false);}
  }
  return <form onSubmit={save} className="profile-form">
    <div className="profile-layout">
      <div className="profile-fields">
        <section id="academic" className="form-section"><div className="form-section-header"><h2>Personal & academic</h2><p>Tell us about your current studies.</p></div><div className="form-grid">
          {input('full_name','Full name',{maxLength:100})}{input('institution','College or university',{maxLength:150,placeholder:'e.g. Bishop Heber College'})}{input('degree','Degree',{maxLength:100,placeholder:'e.g. B.Sc.'})}{input('department','Department',{maxLength:100,placeholder:'e.g. Computer Science'})}{select('year','Year of study',yearOptions)}
        </div></section>
        <section id="skills" className="form-section"><div className="form-section-header"><h2>Technical skills</h2><p>Add the languages, tools or technologies you know and your current proficiency.</p></div>
          {form.skills.length===0 && <p className="inline-empty">No technical skills added yet.</p>}
          {form.skills.map((skill,index)=><div className="skill-row" key={index}><Field label={'Skill '+(index+1)} error={errors['skills.'+index+'.name']}><input value={skill.name} onChange={e=>setSkill(index,'name',e.target.value)} maxLength={80} placeholder="e.g. Python"/></Field><Field label="Proficiency"><select value={skill.proficiency} onChange={e=>setSkill(index,'proficiency',e.target.value)}>{levels.map(level=><option key={level}>{level}</option>)}</select></Field><button className="icon-button remove-button" type="button" aria-label={'Remove skill '+(index+1)} onClick={()=>update('skills',form.skills.filter((_,i)=>i!==index))}><Trash2 size={19}/></button></div>)}
          {errors.skills&&<p className="field-error">{errors.skills}</p>}
          <button className="button secondary" type="button" disabled={form.skills.length>=30} onClick={()=>update('skills',[...form.skills,{name:'',proficiency:'Beginner'}])}><Plus size={18}/> Add skill</button>
        </section>
        <section id="interests" className="form-section"><div className="form-section-header"><h2>Interests & domains</h2><p>What topics would you like to explore in a project?</p></div><div className="form-grid">
          <Field label="Project interests" hint="Separate topics with commas." error={errors.interests||Object.entries(errors).find(([k])=>k.startsWith('interests.'))?.[1]}><textarea rows={3} maxLength={1630} value={interests} onChange={e=>{setInterests(e.target.value);setSuccess('');}} placeholder="e.g. Predictive analytics, student learning"/></Field>
          <Field label="Preferred domains" hint="Separate domains with commas." error={errors.domains||Object.entries(errors).find(([k])=>k.startsWith('domains.'))?.[1]}><textarea rows={3} maxLength={1220} value={domains} onChange={e=>{setDomains(e.target.value);setSuccess('');}} placeholder="e.g. AI/ML, education, data science"/></Field>
        </div></section>
        <section id="goals" className="form-section"><div className="form-section-header"><h2>Career goals & SDGs</h2><p>Connect your project to your career direction and the UN Sustainable Development Goals.</p></div>
          <Field label="Career goal" error={errors.career_goal}><textarea value={form.career_goal} rows={3} maxLength={500} onChange={e=>update('career_goal',e.target.value)} placeholder="e.g. Become a machine learning engineer"/></Field>
          <div className="sdg-entry"><Field label="Preferred SDGs" error={errors.sdgs}><select value={sdg} onChange={e=>setSdg(e.target.value)}><option value="">Choose an SDG</option>{sdgLabels.map((label,i)=><option value={i+1} key={label} disabled={form.sdgs.includes(i+1)}>{i+1}. {label}</option>)}</select></Field><button type="button" className="button secondary" disabled={!sdg||form.sdgs.includes(Number(sdg))} onClick={()=>{update('sdgs',[...form.sdgs,Number(sdg)]);setSdg('');}}>Add</button></div>
          <ul className="selected-sdgs">{form.sdgs.map(id=><li key={id}><span>{id}. {sdgLabels[id-1]}</span><button className="icon-button" type="button" onClick={()=>update('sdgs',form.sdgs.filter(x=>x!==id))} aria-label={'Remove SDG '+id}><Trash2 size={17}/></button></li>)}</ul>
        </section>
        <section id="constraints" className="form-section"><div className="form-section-header"><h2>Project preferences</h2><p>Set realistic constraints for your project.</p></div><div className="form-grid">
          {select('difficulty','Difficulty',levels)}{input('weekly_hours','Hours per week',{type:'number',min:1,max:168})}{input('deadline','Project deadline',{type:'date'})}{input('budget','Budget (₹)',{type:'number',min:0,max:1000000,hint:'Enter 0 for no budget.'})}{input('team_size','Team size',{type:'number',min:1,max:20})}
        </div></section>
        <div className="save-row"><Feedback error={message} success={success}/><button className="button primary" disabled={saving} type="submit"><Save size={18}/>{saving?'Saving…':'Save profile'}</button><span className="hint">You can save an incomplete profile and return later.</span></div>
      </div>
      <aside className="profile-aside"><div className="profile-aside-inner"><h2>Profile completion</h2><div className="progress-header"><span>{metrics.completed} of {metrics.total} sections</span><strong>{metrics.percent}%</strong></div><progress max={100} value={metrics.percent} aria-label="Profile completion"/><nav className="profile-nav" aria-label="Profile sections">{sections.map(s=><a key={s.anchor} href={'#'+s.anchor}><span>{s.label}</span>{s.complete({...form,interests:split(interests),domains:split(domains)})&&<CheckCircle2 size={17} className="complete" aria-label="Complete"/>}</a>)}</nav><p className="hint">Completion reflects the details entered. Save to keep your changes.</p></div></aside>
    </div>
  </form>;
}

function SkillReview() {
  const [report, setReport] = useState(null);
  const [error, setError] = useState('');
  const [busy, setBusy] = useState(false);
  async function analyze() {
    setBusy(true); setError('');
    try { setReport(await api('/profile/analyze', {method:'POST'})); }
    catch (err) { setError(err.message); }
    finally { setBusy(false); }
  }
  return <section className="discovery">
    <h2>Skills and learning priorities</h2>
    <p>Review your saved proficiency levels against the skills in your latest project suggestions.</p>
    <button className="button secondary" disabled={busy} onClick={analyze}>{busy ? 'Reviewing…' : 'Analyze saved skills'}</button>
    <Feedback error={error}/>
    {report && <div role="status">
      <p><strong>Strengths</strong> · {report.strengths.join(', ') || 'No intermediate or advanced skills listed'}</p>
      <p><strong>Skill gaps</strong> · {report.basis ? report.gaps.join(', ') || 'All suggested skills are listed' : 'Generate project ideas to compare skills'}</p>
      <p><strong>Practice next</strong> · {report.priorities.join(', ') || 'Apply a current skill in a project'}</p>
      <p className="hint">Based on self-reported levels{report.basis && ' and suggestions from ' + report.basis}. Beginner and missing skills are ordered by frequency in suggestions.</p>
    </div>}
  </section>;
}

export default function Profile(){
  const {profile,loading,error,reload,setProfile}=useProfile();
  const {setUser}=useAuth();
  return <><div className="page-heading"><div><h1>Student profile</h1><p>Manage the details that will help shape your project recommendations.</p></div></div>{loading?<Loading text="Loading your profile…"/>:error?<><Feedback error={error}/><button className="button secondary" onClick={reload}>Try again</button></>:profile&&<><ProfileEditor profile={profile} onSaved={saved=>{setProfile(saved);if(saved.full_name)setUser(u=>({...u,full_name:saved.full_name}));}}/><SkillReview key={profile.updated_at}/></>}</>;
}
