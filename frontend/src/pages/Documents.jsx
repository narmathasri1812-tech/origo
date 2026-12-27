import React, { useEffect, useState } from 'react';
import { base } from '../services/api';
import { usePanel } from './Planning';
import { Download, Eye, FilePlus2, History, List, PenLine, Save, FileText, Info } from 'lucide-react';
import '../styles/documents.css';

// Render the generated Markdown subset as text nodes, including untrusted source titles.
function Reader({ body }) {
  const headings = React.useRef([]);
  const [active, setActive] = useState(0);
  const outline = [];
  const blocks = body.split(/\r?\n/).map((line, i) => {
    const match = /^(#{1,6})\s+(.+)/.exec(line);
    if (match) {
      const title = match[2];
      if (match[1] === '#') return <h3 key={i}>{title}</h3>;
      const index = outline.push(title) - 1;
      return <h4 key={i} tabIndex={-1} ref={el => { headings.current[index] = el; }}>{title}</h4>;
    }
    if (/^[-*] /.test(line)) return <li key={i}>{line.slice(2)}</li>;
    return line.trim() ? <p key={i}>{line}</p> : null;
  });
  const content = [];
  for (const block of blocks) {
    if (!block) continue;
    if (block.type !== 'li') content.push(block);
    else {
      if (!Array.isArray(content.at(-1))) content.push([]);
      content.at(-1).push(block);
    }
  }
  function jump(index) {
    headings.current[index].focus({ preventScroll: true });
    headings.current[index].scrollIntoView({ block: 'start' });
    setActive(index);
  }
  return <div className={outline.length ? 'doc-layout' : ''}>
    {!!outline.length && <nav aria-label="Document contents" className="doc-index">
      <strong><List/>Contents</strong>
      {outline.map((title,i) => <button key={i} aria-current={active === i ? 'location' : undefined}
        onClick={() => jump(i)}><span>{String(i+1).padStart(2,'0')}</span>{title}</button>)}
      <select aria-label="Jump to section" value="" onChange={e => jump(Number(e.target.value))}>
        <option disabled value="">Jump to section</option>
        {outline.map((title,i) => <option key={i} value={i}>{title}</option>)}
      </select>
    </nav>}
    <div className="doc-paper" onScroll={e => {
      const top = e.currentTarget.getBoundingClientRect().top;
      setActive(Math.max(0, headings.current.findLastIndex(h => h && h.getBoundingClientRect().top <= top + 48)));
    }}>{content.map(block => Array.isArray(block) ? <ul key={block[0].key}>{block}</ul> : block)}</div>
  </div>;
}

export function Documents({ path, project }) {
  const { data, notice, busy, send, disclosure, feedback, update } = usePanel(path + '/documents');
  const [selected, select] = useState(0);
  const [text, setText] = useState(null);
  const [editing, setEditing] = useState(false);
  const [saved, setSaved] = useState('');
  const current = data?.[selected];
  const dirty = text !== null && text !== current?.body;
  useEffect(() => {
    if (!dirty) return;
    const warn = e => { e.preventDefault(); e.returnValue = ''; };
    const confirm = e => {
      if (e.target.closest('a') && !window.confirm('Discard unsaved document edits?')) {
        e.preventDefault(); e.stopPropagation();
      }
    };
    window.addEventListener('beforeunload', warn);
    document.addEventListener('click', confirm, true);
    return () => {
      window.removeEventListener('beforeunload', warn);
      document.removeEventListener('click', confirm, true);
    };
  }, [dirty]);
  if (notice) return notice;
  function append(row) {
    update([row, ...data]); select(0); setText(null); setEditing(false);
    setSaved('Saved version ' + row.version);
  }
  const body = text ?? current?.body ?? '';
  return <section className="documents">
    <div className="doc-head">
      <div><h2>Project documents</h2>
        <div className="doc-info"><Info/>{disclosure}</div>
      </div>
      <button className={'button ' + (current ? 'secondary' : 'primary')} disabled={busy || dirty}
        onClick={() => send({ after: append })}><FilePlus2/>{current ? 'Generate new draft' : 'Generate document'}</button>
    </div>
    {feedback}
    {!current ? <div className="doc-empty">
      <FileText size={36}/><h3>Create your first draft</h3>
      <p>Start with your project brief and plan. References come from the latest research on this revision.</p>
      <p>Review the sections, edit the Markdown and download a PDF or Markdown file.</p>
    </div> : <>
      <div className="doc-version">
        <History/>
        <select aria-label="Version history" value={selected} disabled={busy || dirty}
          onChange={e => { select(Number(e.target.value)); setText(null); setEditing(false); setSaved(''); }}>
          {data.map((row,i) => <option key={row.id} value={i}>Version {row.version} · Rev {row.revision} · {new Date(row.created_at).toLocaleDateString()}</option>)}
        </select>
        <span role="status">{dirty ? 'Unsaved changes' : saved}</span>
        {current.revision !== project.version && <strong>Earlier project revision</strong>}
      </div>
      <div className="doc-frame">
        <div className="doc-tools">
          <div role="group" aria-label="Document mode">
            <button aria-pressed={!editing} onClick={() => setEditing(false)}><Eye/>Preview</button>
            <button aria-pressed={editing} onClick={() => setEditing(true)}><PenLine/>Edit</button>
          </div>
          {dirty ? <div>
            <button disabled={busy} onClick={() => {
              if (window.confirm('Discard unsaved document edits?')) setText(null);
            }}>Discard edits</button>
            <button className="button primary" disabled={busy || !text.trim()} onClick={() =>
              send({ url: '/documents/' + current.id, method: 'PATCH', body: { body: text, latest_version: data[0].version }, after: append })}>
              <Save/>Save new version</button>
          </div> : <div>{['md','pdf'].map(format =>
            <a className={'button ' + (format === 'pdf' ? 'primary' : 'doc-md')} download key={format}
              aria-label={format === 'md' ? 'Download Markdown' : 'Download PDF'}
              href={base + '/documents/' + current.id + '/export?format=' + format}>
              <Download/><span><span className="download-label">Download </span>{format === 'md' ? 'Markdown' : 'PDF'}</span></a>)}</div>}
        </div>
        {editing ? <label className="doc-edit">Document text
          <textarea aria-label="Document text" rows={18} maxLength={30000} value={body} disabled={busy} onChange={e => setText(e.target.value)}/>
          <small aria-hidden="true">Markdown · {body.length.toLocaleString()} / 30,000 characters</small>
        </label> : <Reader key={current.id} body={body}/>}
      </div>
      <p className="doc-note">{new Date(current.created_at).toLocaleString()} · {current.model} · {dirty ? 'Save edits before exporting or changing versions.' : 'Check claims and references before submission.'}</p>
    </>}
  </section>;
}
