import React, { useId } from 'react';

export default function Field({ label, hint, error, children, id: externalId }) {
  const generatedId = useId();
  const id = externalId || generatedId;
  return <div className="field">
    <label htmlFor={id}>{label}</label>
    {React.cloneElement(children, { id, 'aria-invalid': error ? true : undefined, 'aria-describedby': [hint && id+'-hint', error && id+'-error'].filter(Boolean).join(' ') || undefined })}
    {hint && <small id={id+'-hint'} className="hint">{hint}</small>}
    {error && <small id={id+'-error'} className="field-error">{error}</small>}
  </div>;
}
