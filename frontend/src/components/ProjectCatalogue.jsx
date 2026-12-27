import React, { useState } from 'react';
import { Bookmark, Layers } from 'lucide-react';
import { catalogue } from '../features/catalogue';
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
 <div className="catalogue-grid">{rows.slice((current-1)*10,current*10).map(p=><article key={p.id}><h3>{p.title}</h3>
 <p><Layers size={16} strokeWidth={1.5} aria-hidden="true"/> {p.domain} · {p.difficulty} · SDG {p.sdg}</p>
 <details><summary>Explore project brief</summary><p>{p.abstract}</p><ul>{p.features.map(f=><li key={f}>{f}</li>)}</ul><p>Validate data access, privacy needs and feasibility before adopting this idea.</p></details>
 <button className="button secondary" aria-label={'Save '+p.title} disabled={busy} onClick={()=>save(p)}><Bookmark size={17} strokeWidth={1.5} aria-hidden="true"/>Save project</button></article>)}</div>
 {!rows.length&&<p>No matching projects. Try another topic or domain.</p>}
 <div className="project-actions"><button className="button secondary" disabled={current===1} onClick={()=>setPage(current-1)}>Previous projects</button><button className="button secondary" disabled={current===pages} onClick={()=>setPage(current+1)}>Next projects</button></div>
 </section>;
}
