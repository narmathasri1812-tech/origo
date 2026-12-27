import React from 'react';
import { Navigate, Routes, Route } from 'react-router-dom';
import { useAuth } from './features/AuthContext';
import AppLayout from './layouts/AppLayout';
import AuthPage from './pages/AuthPage';
import Discovery, { Projects } from './pages/Discovery';
import Workspace from './pages/Workspace';
import Browse from './pages/Browse';
import Dashboard from './pages/Dashboard';
import Profile from './pages/Profile';
import Settings from './pages/Settings';
import Admin from './pages/Admin';
import { Feedback,Loading } from './components/Feedback';

export default function App(){
  const {user,loading,error,refresh}=useAuth();
  if(loading) return <main className="center-screen"><Loading text="Opening origoâ€¦"/></main>;
  if(error) return <main className="center-screen"><div className="startup-error"><h1>Unable to open workspace</h1><Feedback error={error}/><button className="button primary" onClick={refresh}>Try again</button></div></main>;
  return <Routes>
    <Route path="/" element={<Browse/>}/>
    <Route path="/login" element={<AuthPage key="login"/>}/>
    <Route path="/register" element={<AuthPage key="register" register/>}/>
    <Route element={user?<AppLayout/>:<Navigate to="/login" replace/>}>
      <Route path="/discover" element={<Discovery/>}/>
      <Route path="/projects" element={<Projects/>}/>
      <Route path="/projects/:id" element={<Workspace/>}/>
      <Route path="/dashboard" element={<Dashboard/>}/>
      <Route path="/profile" element={<Profile/>}/>
      <Route path="/admin" element={<Admin/>}/>
      <Route path="/settings" element={<Settings/>}/>
    </Route>
    <Route path="*" element={<Navigate to={user?'/dashboard':'/login'} replace/>}/>
  </Routes>;
}
