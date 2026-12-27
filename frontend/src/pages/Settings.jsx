import React from 'react';
import { Link, useOutletContext } from 'react-router-dom';
import { useAuth } from '../features/AuthContext';
import { useResource } from './Discovery';
import { LogOut } from 'lucide-react';
export default function Settings(){
  const {user}=useAuth();
  const {data:admin}=useResource('/admin/access');
  const {signOut,loggingOut}=useOutletContext();
  return <>{admin?.allowed && <p><Link className="button secondary" to="/admin">Open administration</Link></p>}<div className="page-heading"><div><h1>Account settings</h1><p>View your account and manage your current session.</p></div></div><section className="settings-section"><h2>Account information</h2><dl className="account-info"><div><dt>Full name</dt><dd>{user.full_name}</dd></div><div><dt>Email address</dt><dd>{user.email}</dd></div></dl><Link className="button secondary" to="/profile">Edit student profile</Link></section><section className="settings-section"><h2>Session</h2><p>Sign out to end your current session on this device.</p><button className="button secondary" onClick={signOut} disabled={loggingOut}><LogOut size={18}/>{loggingOut?'Signing out…':'Sign out'}</button></section></>;
}
