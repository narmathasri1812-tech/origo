import React, { useState } from 'react';
import { Bookmark, GraduationCap, Leaf, Heart, Sprout, Accessibility, Users, ChartNoAxesColumn, Code, ShieldCheck, ListChecks, Target } from 'lucide-react';
import { catalogue } from '../features/catalogue';
const domainIcons = [GraduationCap,Leaf,Heart,Sprout,Accessibility,Users,ChartNoAxesColumn,Code,ShieldCheck,ListChecks];
export default function ProjectCatalogue({save,busy}) {
 const [query,search]=useState(''),[domain,filter]=useState(''),[page,setPage]=useState(1);
 const rows=catalogue.filter(p=>(!domain||p.domain===domain)&&(p.title+' '+p.domain).toLowerCase().includes(query.trim().toLowerCase()));
 const pages=Math.max(1,Math.ceil(rows.length/10)),current=Math.min(page,pages);
 return <section><h2>Project catalogue</h2>
 <p>100 starter ideas. These sample briefs use shared planning guidance. They are not personalized AI recommendations or verified research findings.</p>
 <div className="project-actions">
 <label className="field">Search catalogue<input type="search" value={query} onChange={e=>{search(e.target.value);setPage(1);}}/></label>
 <label className="field">Project domain<select value={domain} onChange={e=>{filter(e.target.value);setPage(1);}}><option value="">All domains</option>{[...new Set(catalogue.map(p=>p.domain))].map(d=><option key={d}>{d}</option>)}</select></label>
 </div><p role="status">{rows.length} projects · Page {current} of {pages}</p>
 <div className="catalogue-grid">{rows.slice((current-1)*10,current*10).map(p=>{const Icon=domainIcons[Math.floor((p.id-1)/10)];return <article key={p.id} className="catalogue-card">
 <div className="catalogue-top"><span className="catalogue-domain"><Icon aria-hidden="true"/>{p.domain}</span><span className="catalogue-number">{String(p.id).padStart(2,'0')}</span></div>
 <div className="catalogue-body"><h3>{p.title}</h3>
 <div className="catalogue-meta"><span><ChartNoAxesColumn aria-hidden="true"/>{p.difficulty}</span><span><Target aria-hidden="true"/>SDG {p.sdg}</span></div>
 <details><summary>Explore project brief</summary><p>{p.abstract}</p><ul>{p.features.map(f=><li key={f}>{f}</li>)}</ul><p>Validate data access, privacy needs and feasibility before adopting this idea.</p></details></div>
 <div className="catalogue-footer"><button className="button primary" aria-label={'Save '+p.title} disabled={busy} onClick={()=>save(p)}><Bookmark size={17} strokeWidth={1.5} aria-hidden="true"/>Save project</button></div>
 </article>})}</div>
 {!rows.length&&<p>No matching projects. Try another topic or domain.</p>}
 <div className="project-actions"><button className="button secondary" disabled={current===1} onClick={()=>setPage(current-1)}>Previous projects</button><button className="button secondary" disabled={current===pages} onClick={()=>setPage(current+1)}>Next projects</button></div>
 </section>;
}
