import React, { useState } from 'react';
import { Users } from 'lucide-react';
import { useResource } from './Discovery';

export default function Admin() {
  const [page,setPage]=useState(1);
  const [refresh,setRefresh]=useState(0);
  const {data,notice}=useResource('/admin/users?page='+page+'&refresh='+refresh);
  return <div className="discovery">
    <h1><Users size={26} strokeWidth={1.5}/> Administration</h1>
    <p>Registered users and unexpired sessions. A session does not indicate that someone is currently online.</p>
    <button className="button secondary" onClick={()=>setRefresh(n=>n+1)}>Refresh users</button>
    {notice}
    {data && <>
      <p role="status">{data.total} registered users</p>
      <div style={{overflowX:'auto'}}>
        <table style={{width:'100%',borderCollapse:'collapse',textAlign:'left'}}>
          <caption>User accounts · Times shown in your local timezone</caption>
          <thead><tr>{['Name','Email','Registered','Active sessions','Latest sign-in','Expires'].map(t=>
            <th key={t} scope="col" style={{padding:12,borderBottom:'1px solid var(--color-border)'}}>{t}</th>)}</tr></thead>
          <tbody>{data.users.map(u=><tr key={u.id}>{[
            u.full_name,u.email,new Date(/Z$|[+]\d\d:\d\d$/.test(u.created_at) ? u.created_at : u.created_at+'Z').toLocaleString(),u.active_sessions,
            u.signed_in_at ? new Date(/Z$|[+]\d\d:\d\d$/.test(u.signed_in_at) ? u.signed_in_at : u.signed_in_at+'Z').toLocaleString() : 'No active session',
            u.expires_at ? new Date(/Z$|[+]\d\d:\d\d$/.test(u.expires_at) ? u.expires_at : u.expires_at+'Z').toLocaleString() : '—'
          ].map((v,i)=><td key={i} style={{padding:12,borderBottom:'1px solid var(--color-border)'}}>{v}</td>)}</tr>)}</tbody>
        </table>
      </div>
      {!data.users.length && <p>No users on this page.</p>}
      <div className="project-actions">
        <button className="button secondary" disabled={page===1} onClick={()=>setPage(p=>p-1)}>Previous</button>
        <span>Page {page}</span>
        <button className="button secondary" disabled={page*25>=data.total} onClick={()=>setPage(p=>p+1)}>Next</button>
      </div>
    </>}
  </div>;
}
