import React, { useId, useState } from 'react';
import { Bookmark, ChartNoAxesColumn, ChevronDown, CircleCheck, Clock3, GraduationCap, Layers, Target } from 'lucide-react';
import '../styles/ideas.css';

const rubric = [['Skill fit', 30], ['Interests', 25], ['Feasibility', 25], ['Learning', 20]];

function Group({ icon: Icon, label, values, fallback }) {
  return <div>
    <dt><Icon aria-hidden="true"/>{label}</dt>
    <dd>{values.length ? values.join(', ') : fallback}</dd>
  </div>;
}

export default function IdeaCard({ idea, busy, save, budget }) {
  const [open, setOpen] = useState(false);
  const id = useId();
  const over = idea.capacity != null && idea.hours > idea.capacity;
  return <article className="idea" aria-labelledby={id + '-title'}>
    <header>
      <div>
        <h2 id={id + '-title'}>{idea.title}</h2>
        <div className="idea-meta">
          <span>{idea.domain}</span>
          <span><ChartNoAxesColumn aria-hidden="true"/>{idea.difficulty}</span>
          <span><Clock3 aria-hidden="true"/>{idea.hours} hours</span>
          <span><Target aria-hidden="true"/>SDG {idea.sdg}</span>
        </div>
      </div>
      <div className="idea-score">Fit score<div><strong>{idea.score}</strong> / 100</div></div>
    </header>
    <p className="idea-summary">{idea.abstract}</p>
    <dl className="idea-groups">
      <Group icon={Layers} label="Features" values={idea.features}/>
      <Group icon={CircleCheck} label="Matching skills" values={idea.matched} fallback="None listed"/>
      <Group icon={GraduationCap} label="Skills to learn" values={idea.gaps} fallback="Practice existing skills"/>
    </dl>
    {over && <p className="idea-warning">Over budget by {idea.hours - idea.capacity} hours. Consider a smaller scope.</p>}
    <div className="idea-actions">
      <button className="idea-toggle" aria-expanded={open} aria-controls={id} onClick={() => setOpen(!open)}>
        <ChevronDown aria-hidden="true"/>{open ? 'Hide details' : 'View details'}
      </button>
      <button className="button secondary" disabled={busy} onClick={save}>
        <Bookmark aria-hidden="true"/>Save project
      </button>
    </div>
    <div id={id} hidden={!open} className="idea-details">
      <h3>How the fit score is calculated</h3>
      <p>Each factor is scored out of 100. Weights are provisional.</p>
      <dl className="idea-rubric">
        {rubric.map(([label, weight], i) => <div key={label}>
          <dt>{label} <span>({weight}% weight)</span></dt>
          <dd><meter aria-label={label} min="0" max="100" value={idea.components[i]}/>{idea.components[i]}</dd>
        </div>)}
      </dl>
      <dl className="idea-notes">
        <div><dt>Problem</dt><dd>{idea.problem}</dd></div>
        <div><dt>Time estimate</dt><dd>{idea.capacity == null ? 'Add weekly hours and a deadline to estimate capacity.' :
          idea.hours + ' person-hours needed. Your team had ' + idea.capacity + ' hours available when this idea was generated.'}</dd></div>
        <div><dt>Resources</dt><dd>{idea.resources}{budget != null && ' Your budget was ₹' + budget + '.'}</dd></div>
        <div><dt>SDG alignment</dt><dd>{idea.alignment}</dd></div>
        <div><dt>Evaluation</dt><dd>{idea.evaluation}</dd></div>
      </dl>
    </div>
  </article>;
}
