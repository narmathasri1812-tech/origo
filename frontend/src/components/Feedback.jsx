import React from 'react';
import { AlertCircle, CheckCircle2 } from 'lucide-react';
export function Feedback({ error, success }) {
  if (!error && !success) return null;
  return <div className={'feedback '+(error?'feedback-error':'feedback-success')} role={error?'alert':'status'}>{error?<AlertCircle size={19} aria-hidden="true"/>:<CheckCircle2 size={19} aria-hidden="true"/>}<span>{error || success}</span></div>;
}
export function Loading({ text = 'Loading…' }) {
  return <p className="loading" role="status"><span className="spinner" aria-hidden="true"/>{text}</p>;
}
