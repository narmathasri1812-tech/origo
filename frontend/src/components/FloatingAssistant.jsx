import Mascot from '../components/Mascot';
import React, { useEffect, useRef, useState } from 'react';
import { Link, useLocation, useMatch } from 'react-router-dom';
import { ClipboardList, Files, Route, Send, X } from 'lucide-react';
import { useResource } from '../pages/Discovery';
import { usePanel } from '../pages/Planning';
import '../styles/floating.css';

const tools = {
  plan: { label:'Plan', icon:ClipboardList, effect:'Save a new plan for this revision. An existing roadmap may need updating.' },
  roadmap: { label:'Roadmap', icon:Route, effect:'Use the current plan to schedule tasks. Replanning changes unfinished due dates and keeps completed work.' },
  documents: { label:'Documents', icon:Files, effect:'Save a new draft from the project brief and plan. Earlier versions stay available.' }
};

function useDrag() {
  const ref = useRef(null);
  const drag = useRef(null);
  const moved = useRef(false);
  const [position, setPosition] = useState(null);
  function place(x,y) {
    const box=ref.current.getBoundingClientRect();
    setPosition({x:Math.max(0,Math.min(x,window.innerWidth-box.width)),y:Math.max(0,Math.min(y,window.innerHeight-box.height-64))});
  }
  useEffect(() => {
    const resize=()=>{if(position) place(position.x,position.y);};
    window.addEventListener('resize',resize);
    return ()=>window.removeEventListener('resize',resize);
  },[position]);
  const handlers={
    onPointerDown:e=>{
      if(e.button!==0 || e.target.closest('.icon-button')) return;
      const box=ref.current.getBoundingClientRect();
      drag.current={x:e.clientX,y:e.clientY,left:box.left,top:box.top};
      moved.current=false;
      e.currentTarget.setPointerCapture(e.pointerId);
    },
    onPointerMove:e=>{
      const start=drag.current;
      if(!start) return;
      if(Math.hypot(e.clientX-start.x,e.clientY-start.y)>5) moved.current=true;
      if(moved.current) place(start.left+e.clientX-start.x,start.top+e.clientY-start.y);
    },
    onPointerUp:()=>{drag.current=null;},
    onPointerCancel:()=>{drag.current=null;},
    onKeyDown:e=>{
      const delta={ArrowLeft:[-20,0],ArrowRight:[20,0],ArrowUp:[0,-20],ArrowDown:[0,20]}[e.key];
      if(!delta) return;
      e.preventDefault();const box=ref.current.getBoundingClientRect();place(box.left+delta[0],box.top+delta[1]);
    }
  };
  return {ref,handlers,moved,style:position?{left:position.x,top:position.y,right:'auto',bottom:'auto'}:undefined};
}

// Only a student's explicit command can propose an action. Model replies are never executed.
export function command(input) {
  const match = input.trim().match(/^(?:(?:can|could|would) you )?(?:please )?(generate|create|make|build|draft|open|show|view) (?:me )?(?:(?:my|the|a|new|project) )*(plan|roadmap|documents?|documentation|report|profile|dashboard|settings|projects|research|assistant|discover)(?: please)?[.!?]*$/i);
  if (!match) return null;
  const noun = match[2].toLowerCase();
  const view = /^(doc|report)/.test(noun) ? 'documents' : noun;
  if (/^(open|show|view)$/i.test(match[1])) return { open:view };
  return tools[view] ? { generate:view } : null;
}

function Conversation({ project, close, setWorking, visible }) {
  const path = '/projects/' + project.id;
  const { data, notice, busy, feedback, disclosure, send, update } = usePanel(path + '/assistant');
  const [input, type] = useState('');
  const [proposal, propose] = useState(null);
  const [result, show] = useState(null);
  const log = useRef(null);
  const field = useRef(null);
  useEffect(() => {
    if (visible && log.current) log.current.scrollTop = log.current.scrollHeight;
  }, [visible, data, proposal, result, busy]);
  useEffect(() => {
    if (visible && !notice && !busy) field.current?.focus();
  }, [visible, !!notice, busy]);
  if (notice) return notice;
  function destination(view) {
    if (['profile','dashboard','settings','projects','discover'].includes(view)) return '/' + view;
    return path + '?view=' + (view === 'research' ? 'overview' : view);
  }
  function choose(view) {
    show(null); propose(view);
  }
  async function run(view) {
    setWorking(true);
    show(null);
    try {
      await send(view ? {
        url:path + '/' + view,
        after:() => {
          propose(null); show({view, saved:true});
          if (command(input)?.generate === view) type('');
        }
      } : {
        body:{mode:'project', question:input.trim()},
        after:rows => { update(rows); type(''); }
      });
    } finally { setWorking(false); }
  }
  function submit(e) {
    e.preventDefault();
    if (!input.trim() || busy) return;
    const action = command(input);
    if (action?.generate) choose(action.generate);
    else if (action?.open) { show({view:action.open}); type(''); }
    else run();
  }
  return <>
    <div className="chat-scroll" ref={log}>
      <div className="chat-help">{disclosure}
        <p>Chat is saved with this project. Leave out passwords and private data.</p>
      </div>
      {!data.length && <p>Ask what to work on next, type “open research” or choose something to generate.</p>}
      <div role="log" aria-label="Project conversation">
        {data.map(({id,role,content,revision,model}) => <div key={id} className={'chat-line ' + role}>
          <small>{role === 'user' ? 'You' : 'Assistant'} · Rev {revision}</small>
          {role === 'user' ? <p>{content.question}</p> : <>
            <p>{content.answer}</p>
            <details><summary>Next steps and checks</summary>
              <p>{content.action}</p><p>{content.assumptions}</p>
              {content.code && <pre>{content.code}</pre>}<p>{content.verification}</p>
            </details>
          </>}
        </div>)}
      </div>
      {result && <div role="status" className="chat-result">
        {result.saved && <p>Saved to {project.title}.</p>}
        <Link to={destination(result.view)} onClick={close}>Open {tools[result.view]?.label || result.view}</Link>
      </div>}
      {busy && <Mascot pose="think" size={52}/>}{feedback}
    </div>
    {proposal ? <div className="chat-confirm">
      <strong>Generate {tools[proposal].label.toLowerCase()} for {project.title}?</strong>
      <p>{tools[proposal].effect}</p>
      {proposal === 'roadmap' && <Link to={destination('plan')} onClick={close}>Review plan first</Link>}
      <div className="chat-choices">
        <button className="button primary" disabled={busy} onClick={() => run(proposal)}>Confirm generation</button>
        <button className="button secondary" disabled={busy} onClick={() => propose(null)}>Cancel</button>
      </div>
    </div> : <>
      <div className="chat-choices" role="group" aria-label="Generate for project">
        <strong>Generate</strong>
        {Object.entries(tools).map(([view,{label,icon:Icon}]) =>
          <button key={view} disabled={busy} className="button secondary" onClick={() => choose(view)}><Icon/>{label}</button>)}
      </div>
      <form className="chat-compose" onSubmit={submit}>
        <textarea ref={field} aria-label="Message assistant" placeholder="Ask or request a task…" maxLength={1600} rows={2}
          value={input} disabled={busy} onChange={e => type(e.target.value)}
          onKeyDown={e => {
            if (e.key === 'Enter' && !e.shiftKey && !e.nativeEvent.isComposing) {
              e.preventDefault(); e.currentTarget.form.requestSubmit();
            }
          }}/>
        <button className="button primary" aria-label="Send message" disabled={busy || !input.trim()}><Send/></button>
      </form>
    </>}
    <Link className="chat-full" onClick={close} to={destination('assistant')}>Full chat and coding help</Link>
  </>;
}

function ProjectChat({ current, close, visible }) {
  const { data, notice } = useResource('/projects');
  const [chosen, select] = useState('');
  const [working, setWorking] = useState(false);
  if (notice) return notice;
  const project = data.find(p => String(p.id) === (chosen || current));
  return <>
    <select aria-label="Assistant project" disabled={working} value={project?.id ?? ''} onChange={e => select(e.target.value)}>
      <option disabled value="">Choose a project</option>
      {data.map(p => <option key={p.id} value={p.id}>{p.title} · Rev {p.version}</option>)}
    </select>
    {project ? <Conversation key={project.id} project={project} close={close} visible={visible} setWorking={setWorking}/> :
      <div className="chat-scroll">
        <p>{data.length ? 'Choose a saved project for chat, planning and documents.' : 'Save an idea from Discover to start a project conversation.'}</p>
        <div className="chat-choices">
          <Link to="/discover" onClick={close}>Discover projects</Link>
          <Link to="/profile" onClick={close}>Student profile</Link>
          <Link to="/projects" onClick={close}>My projects</Link>
        </div>
      </div>}
  </>;
}

export default function FloatingAssistant() {
  const launcher=useDrag(),panel=useDrag();
  const dialog = panel.ref;
  const current = useMatch('/projects/:id')?.params.id;
  const location = useLocation();
  const [opened, setOpened] = useState(false);
  const [visible, setVisible] = useState(false);
  function close() { dialog.current?.close(); setVisible(false); }
  useEffect(() => { close(); setOpened(false); }, [location.key]);
  return <>
    <button ref={launcher.ref} style={launcher.style} {...launcher.handlers} title="Drag to move. Use arrow keys when focused." className="chat-launch" aria-label="Open floating assistant" aria-haspopup="dialog"
      onClick={() => { if(launcher.moved.current){launcher.moved.current=false;return;} setOpened(true); setVisible(true); dialog.current.showModal(); }}>
      <Mascot size={76}/><span>Ask assistant</span>
    </button>
    <dialog ref={dialog} style={panel.style} className="chat-window" aria-label="Project assistant" onClose={() => setVisible(false)}>
      <div className="chat-heading" {...panel.handlers} tabIndex={0} aria-label="Move assistant. Drag or use arrow keys."><Mascot size={46} pose="front"/><h2>Project assistant</h2>
        <button className="icon-button" aria-label="Minimize assistant" onClick={close}><X/></button>
      </div>
      {opened && <ProjectChat current={current} close={close} visible={visible}/>}
    </dialog>
  </>;
}
