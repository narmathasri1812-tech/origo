import React, { useState } from 'react';
import { Link, Navigate } from 'react-router-dom';
import { Eye, EyeOff, ArrowRight } from 'lucide-react';
import Brand from '../components/Brand';
import Field from '../components/Field';
import { Feedback } from '../components/Feedback';
import { useAuth } from '../features/AuthContext';

export default function AuthPage({ register = false, onSwitch, purpose }) {
  const { user, authenticate } = useAuth();
  const [values, setValues] = useState({ full_name: '', email: '', password: '', confirm: '' });
  const [visible, setVisible] = useState(false);
  const [confirmVisible, setConfirmVisible] = useState(false);
  const [errors, setErrors] = useState({});
  const [message, setMessage] = useState('');
  const [saving, setSaving] = useState(false);
  if (user) return onSwitch ? null : <Navigate to="/dashboard" replace />;
  const change = key => event => { setValues(v => ({ ...v, [key]: event.target.value })); setErrors(e => ({ ...e, [key]: undefined })); setMessage(''); };
  async function submit(event) {
    event.preventDefault();
    const next = {};
    if (register && values.full_name.trim().length < 2) next.full_name = 'Enter your full name (at least 2 characters).';
    if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(values.email)) next.email = 'Enter a valid email address.';
    if (!values.password || (register && values.password.length < 8)) next.password = register ? 'Use at least 8 characters.' : 'Enter your password.';
    if (register && values.confirm !== values.password) next.confirm = 'Passwords do not match.';
    setErrors(next); setMessage('');
    if (Object.keys(next).length) return;
    setSaving(true);
    try {
      await authenticate(register ? 'register' : 'login', { email: values.email.trim(), password: values.password, ...(register ? {full_name: values.full_name.trim()} : {}) });
    } catch (err) { setErrors(err.fields || {}); setMessage(err.message); }
    finally { setSaving(false); }
  }
  const passwordField = (key, label, show, toggle, hint) => <div className="password-group"><Field label={label} id={key} hint={hint} error={errors[key]}>
    <input name={key} value={values[key]} onChange={change(key)} type={show?'text':'password'} autoComplete={register?'new-password':'current-password'} maxLength={128} required />
  </Field><button type="button" className="password-toggle icon-button" aria-label={(show?'Hide ':'Show ')+label.toLowerCase()} onClick={()=>toggle(!show)} aria-pressed={show}>{show?<EyeOff size={19}/>:<Eye size={19}/>}</button></div>;
  const switchText = register ? 'Sign in' : 'Create an account';
  const card = <div className="auth-card">
        <div className="auth-intro"><h1>{register?'Create your account':'Welcome back'}</h1><p>{purpose || (register?'Start building your student project profile.':'Sign in to your origo workspace.')}</p></div>
        <Feedback error={message}/>
        <form onSubmit={submit} noValidate className="auth-form">
          {register && <Field label="Full name" id="full_name" error={errors.full_name}><input name="full_name" autoComplete="name" placeholder="Your full name" value={values.full_name} onChange={change('full_name')} maxLength={100} required /></Field>}
          <Field label="Email address" id="email" error={errors.email}><input name="email" type="email" autoComplete="email" placeholder="you@example.com" value={values.email} onChange={change('email')} maxLength={254} required /></Field>
          {passwordField('password','Password',visible,setVisible,register?'Use at least 8 characters.':'')}
          {register && passwordField('confirm','Confirm password',confirmVisible,setConfirmVisible)}
          <button className="button primary full" type="submit" disabled={saving}>{saving?(register?'Creating account…':'Signing in…'):(register?'Create account':'Sign in')} {!saving&&<ArrowRight size={18} aria-hidden="true"/>}</button>
        </form>
        <p className="account-switch">{register?'Already have an account?':'New to origo?'} {onSwitch ? <button type="button" onClick={onSwitch}>{switchText}</button> : <Link to={register?'/login':'/register'}>{switchText}</Link>}</p>
      </div>;
  if (onSwitch) return card;
  return <div className="auth-shell">
    <a className="skip-link" href="#main-content">Skip to content</a><header className="auth-header"><Brand/><span className="auth-context">Academic project workspace</span></header>
    <main className="auth-main" id="main-content" tabIndex={-1}>
      {card}
    </main>
    <footer className="auth-footer">origo · Student project guidance</footer>
  </div>;
}
