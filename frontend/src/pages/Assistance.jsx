import Mascot from '../components/Mascot';
import React, { useState } from 'react';
export { Documents } from './Documents';
import { usePanel } from './Planning';

export function Assistant({ path }) {
  const { data, notice, busy, send, disclosure, feedback, update, mock } = usePanel(path + '/assistant');
  const [mode, setMode] = useState('project');
  if (notice) return notice;
  return <section>
    <div className="mascot-title"><Mascot size={48} pose={busy ? "think" : "wave"}/><h2>Project assistant</h2></div>
    {disclosure}
    <p>Questions and replies are saved with this project. Project guidance uses up to six previous messages from this revision. Debugging uses the current request and project title. Remove secrets from code and errors. Verify suggested fixes yourself. Code is never executed here.</p>
    <div aria-live="polite">
      {!data.length && <p>Ask about scope, technology choices, testing or the next task.</p>}
      {data.map(({id, role, content, model, revision}) => <article key={id}>
        <strong>{role === 'user' ? 'You' : 'Assistant · ' + model} · Revision {revision}</strong>
        {role === 'user' ? <p>{content.question}</p> : <>
          <p>{content.answer}</p>
          <p><strong>Assumptions</strong> · {content.assumptions}</p>
          <p><strong>Suggested action</strong> · {content.action}</p>
          {content.code && <pre className="work-box"><code>{content.code}</code></pre>}
          <p><strong>How to check</strong> · {content.verification}</p>
        </>}
      </article>)}
    </div>
    <form onSubmit={e => {
      e.preventDefault();
      const form = e.currentTarget;
      send({ body: Object.fromEntries(new FormData(form)), after: result => {
        update(result); form.reset();
      } });
    }}>
      <label className="field">Help with<select name="mode" value={mode} disabled={busy} onChange={e => setMode(e.target.value)}>
        <option value="project">Project guidance</option><option value="code">Coding and debugging</option>
      </select></label>
      {mode === 'code' && <>
        {mock && <p>Mock examples cover Python division and dictionary errors and JavaScript undefined values. Other issues get general debugging steps.</p>}
        <div className="work-grid">
          <label className="field">Language<input name="language" required maxLength={60}/></label>
          <label className="field">File context<input name="file" maxLength={240}/></label>
        </div>
        <label className="field">Code snippet<textarea name="code" rows={6} maxLength={8000} spellCheck={false}/></label>
        <label className="field">Error message<textarea name="error" maxLength={2000}/></label>
        <label className="field">Intended behavior<textarea name="intended" maxLength={1200}/></label>
      </>}
      <label className="field">Your question<textarea name="question" required maxLength={1600} rows={3}/></label>
      <div className="project-actions"><button className="button primary" disabled={busy}>Send question</button></div>
      {busy && <Mascot pose="think" size={52}/>}{feedback}
    </form>
  </section>;
}

