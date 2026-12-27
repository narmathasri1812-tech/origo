import React, { useState } from 'react';
import { api } from '../services/api';
import { Feedback, Loading } from '../components/Feedback';
import { useResource } from './Discovery';

const criteria = [
  ['differentiation', 'Differentiation', 35], ['impact', 'User impact', 25],
  ['feasibility', 'Feasibility', 25], ['validation', 'Validation readiness', 15],
];

function Citations({ ids, sources }) {
  return <ul>{ids.map(id => {
    const source = sources.get(id);
    return <li key={id}>{source ? <a href={source.url} target="_blank" rel="noopener noreferrer">
      {source.source_type} · {source.title}</a> : 'Source unavailable'}</li>;
  })}</ul>;
}

function Comparison({ report, sources }) {
  return <>
    <p>{report.model} · {report.ranked.length} sources compared on this search page.</p>
    {report.model.startsWith('ollama/') && <p className="hint">Review the top matches even if their scores are low. Relevant paraphrases can fall below the provisional cutoff.</p>}
    <details>
      <summary>How to interpret cosine similarity</summary>
      <p>Raw cosine ranges from −1 to 1. Provisional bands use high at 0.80 or above, moderate from 0.60 to below 0.80 and low below 0.60. Empty vectors have no score.</p>
      <p>{report.model === 'local-tfidf-v1'
        ? 'Local TF-IDF measures shared words. It can miss synonyms, and scores depend on the search page.'
        : 'Semantic embeddings can miss context and technical differences.'} Feature labels require all significant words to appear in the title or excerpt. Missing words do not establish missing features. These scores cannot measure plagiarism or novelty.</p>
    </details>
    {report.ranked.map((item, n) => <details key={item.source_id} open={n === 0}>
      <summary>{n + 1}. {item.score == null ? 'Unscored' : item.score.toFixed(3)} · {item.band} · {sources.get(item.source_id)?.title}</summary>
      <Citations ids={[item.source_id]} sources={sources}/>
      <p>{sources.get(item.source_id)?.excerpt || 'Only title metadata available.'}</p>
      <p><strong>Shared terms</strong> · {item.overlap.join(', ') || 'None'}</p>
      <p><strong>Feature words found</strong> · {item.matched.join(' · ') || 'None'}</p>
      <p><strong>Feature wording missing or incomplete</strong> · {item.differences.join(' · ') || 'None'}</p>
    </details>)}
  </>;
}

function Assessment({ finding, sources }) {
  return <>
    <p>{finding.model} · Provisional guidance only. Originality is unverified.</p>
    <p>{finding.observation}</p>
    <Citations ids={finding.evidence_ids} sources={sources}/>
    <p><strong>Gap to investigate</strong> · {finding.gap}</p>
    <p><strong>Possible improvement</strong> · {finding.improvement}</p>
    <p><strong>User benefit</strong> · {finding.benefit}</p>
    <p><strong>Validation plan</strong> · {finding.validation}</p>
    <p>{finding.uncertainty}</p>
    {finding.score == null ? <p className="context">Incomplete assessment. A score requires at least two relevant cited excerpts, profile skills and four supported ratings.</p> : <>
      <h3>Provisional innovation index · {finding.score.toFixed(2)} / 5</h3>
      {criteria.map(([key, name, weight]) => <p key={key}><strong>{name} · {finding.ratings[key].value}/5</strong> ({weight}% weight) · {finding.ratings[key].reason}</p>)}
    </>}
  </>;
}

export default function Analysis({ path, search, project, onRevision, searching }) {
  const reports = useResource(path + '/analysis');
  const settings = useResource('/discovery/settings');
  const [busy, setBusy] = useState('');
  const [error, setError] = useState('');
  if (reports.notice || settings.notice) return reports.notice || settings.notice;
  const { similarity, innovation, ideas, outdated } = reports.data;
  if (!search || search.version !== project.version || !search.results.length) {
    return <p className="context">{outdated && 'Previous analyses are outdated. '}Search for related work on this revision to compare evidence.</p>;
  }
  if (reports.data.search_id !== search.search_id || reports.data.version !== project.version) {
    return <p role="alert">The evidence changed. Reload this project before continuing.</p>;
  }
  const sources = new Map(search.results.map(r => [r.source_id, r]));
  const disabled = !!busy || searching;
  async function run(action, parent, alternative) {
    setBusy(action); setError('');
    try {
      const result = await api(path + '/' + action, { method: 'POST', body: {
        search_id: search.search_id, version: project.version, parent_id: parent?.id, alternative,
      }});
      if (action === 'revisions') {
        onRevision(result);
        window.scrollTo(0, 0);
      } else {
        const next = { ...reports.data, [action]: result, outdated: false };
        if (action === 'similarity') delete next.innovation;
        if (action !== 'ideas') delete next.ideas;
        reports.update(next);
      }
    } catch (err) { setError(err.message); }
    finally { setBusy(''); }
  }
  return <>
    <section>
      <h2>Similarity</h2>
      <p>{settings.data.remote_embeddings
        ? 'Comparison sends the project brief and public source excerpts to Gemini for embeddings.'
        : settings.data.embedding_model
        ? 'Semantic comparison runs locally with ' + settings.data.embedding_model + ' and cosine similarity. Longer texts are averaged across 96-word sections.'
        : 'Comparison runs locally using word overlap (TF-IDF) and cosine similarity.'}</p>
      {outdated && <p className="context">The previous analysis used different evidence. Compare this search to update it.</p>}
      <button className="button primary" disabled={disabled} onClick={() => run('similarity')}>
        {similarity ? 'Compare again' : 'Compare evidence'}</button>
      {similarity && <Comparison report={similarity} sources={sources}/>}
    </section>
    {similarity && <section>
      <h2>Innovation</h2>
      <p className="context">{settings.data.mock
        ? 'Mock mode · Local templates illustrate possible improvements and ratings. Validate them before making decisions.'
    : settings.data?.provider === 'ollama' ? "Local AI \u00b7 " + settings.data.model + ". Runs on the app server. Check suggestions before use."
        : 'Assessment and refinement send the brief, skills, project constraints and up to five evidence excerpts to Gemini.'}</p>
      <button className="button secondary" disabled={disabled} onClick={() => run('innovation', similarity)}>
        {innovation ? 'Reassess innovation' : 'Assess innovation'}</button>
      {innovation && <>
        <Assessment finding={innovation} sources={sources}/>
        <button className="button primary" disabled={disabled} onClick={() => run('ideas', innovation)}>
          {ideas ? 'Regenerate alternatives' : 'Generate alternatives'}</button>
      </>}
      {ideas && <>
        <p>{ideas.model} · Saving adds the selected feature and plan to a new revision. Search again to update the evidence.</p>
        {ideas.alternatives.map((option, n) => <article key={option.feature}>
          <h3>{option.name}</h3>
          <p><strong>Added feature</strong> · {option.feature}</p>
          <p>{option.change}</p>
          <Citations ids={option.evidence_ids} sources={sources}/>
          <p><strong>Data needed</strong> · {option.data}</p>
          <p><strong>Limitation</strong> · {option.limitation}</p>
          <p><strong>Validation</strong> · {option.validation}</p>
          <button className="button secondary" disabled={disabled} onClick={() => run('revisions', ideas, n)}>Save as revision {project.version + 1}</button>
        </article>)}
      </>}
    </section>}
    {busy && <Loading text={busy === 'revisions' ? 'Saving revision…' : 'Preparing ' + busy + '…'}/>}
    <Feedback error={error}/>
  </>;
}
