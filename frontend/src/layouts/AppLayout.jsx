import React, { useEffect, useState, useRef } from 'react';
import { NavLink, Outlet, Link, useLocation } from 'react-router-dom';
import { Compass, FolderOpen, LayoutDashboard, UserRound, ChevronDown, Menu, X, LogOut, Settings } from 'lucide-react';
import Brand from '../components/Brand';
import FloatingAssistant from '../components/FloatingAssistant';
import { Feedback } from '../components/Feedback';
import { useAuth } from '../features/AuthContext';

const navigation = [{to:'/dashboard', label:'Dashboard', icon:LayoutDashboard}, {to:'/discover', label:'Discover', icon:Compass}, {to:'/projects', label:'My projects', icon:FolderOpen}, {to:'/profile', label:'Student profile', icon:UserRound}, {to:'/settings', label:'Account settings', icon:Settings}];
export default function AppLayout() {
  const { user, logout } = useAuth();
  const [mobileOpen,setMobileOpen] = useState(false);
  const [accountOpen,setAccountOpen] = useState(false);
  const [loggingOut,setLoggingOut] = useState(false);
  const [error,setError] = useState('');
  const accountRef = useRef(null);
  const menuButton = useRef(null);
  const sidebarRef = useRef(null);
  const mainRef = useRef(null);
  const location = useLocation();
  useEffect(()=>{setMobileOpen(false);setAccountOpen(false); if (!location.hash) {mainRef.current?.focus({preventScroll:true}); window.scrollTo(0,0);}},[location.pathname]);
  useEffect(() => {
    if (!mobileOpen) return;
    const frame = requestAnimationFrame(() => sidebarRef.current?.querySelector('button')?.focus());
    return () => cancelAnimationFrame(frame);
  }, [mobileOpen]);
  useEffect(()=>{
    const close = event => {
      if (mobileOpen && event.key==='Tab') {
        const elements=[...sidebarRef.current.querySelectorAll('a,button')];
        const first=elements[0],last=elements[elements.length-1];
        if(event.shiftKey && document.activeElement===first){event.preventDefault();last.focus();}
        else if(!event.shiftKey && document.activeElement===last){event.preventDefault();first.focus();}
      }
      if (event.key==='Escape') {
        if(accountOpen) {setAccountOpen(false);accountRef.current?.querySelector('button')?.focus();}
        if(mobileOpen) {setMobileOpen(false);menuButton.current?.focus();}
      }
    };
    const outside = event => { if(!accountRef.current?.contains(event.target)) setAccountOpen(false); };
    window.addEventListener('keydown',close); window.addEventListener('pointerdown',outside);
    return ()=>{window.removeEventListener('keydown',close);window.removeEventListener('pointerdown',outside);};
  },[accountOpen,mobileOpen]);
  async function signOut() {
    setLoggingOut(true);setError('');
    try {await logout();} catch(err){setError(err.message);setLoggingOut(false);}
  }
  const initials = user.full_name.trim().split(/\s+/).slice(0,2).map(s=>s[0]?.toUpperCase()).join('');
  return <div className="app-shell">
    <a className="skip-link" href="#main-content">Skip to content</a>
    <aside ref={sidebarRef} className={'sidebar '+(mobileOpen?'mobile-open':'')} id="sidebar">
      <button className="icon-button sidebar-close" aria-label="Close navigation menu" onClick={()=>{setMobileOpen(false);menuButton.current?.focus();}}><X size={22}/></button>
      <Link to="/dashboard" className="brand-link" aria-label="origo dashboard"><Brand/></Link>
      <nav aria-label="Main navigation" className="nav-list">
        {navigation.map(({to,label,icon:Icon})=><NavLink key={to} to={to} onClick={()=>setMobileOpen(false)} className={({isActive})=>'nav-link'+(isActive?' active':'')}><Icon size={20} aria-hidden="true"/><span>{label}</span></NavLink>)}
      </nav>
      
    </aside>
    {mobileOpen && <button aria-label="Close navigation" className="mobile-overlay" tabIndex={-1} onClick={()=>{setMobileOpen(false);menuButton.current?.focus();}}/>}
    <div className="app-main">
      <header className="topbar">
        <div className="topbar-left"><button ref={menuButton} className="icon-button mobile-menu" aria-label={mobileOpen?'Close navigation':'Open navigation'} aria-expanded={mobileOpen} aria-controls="sidebar" onClick={()=>setMobileOpen(!mobileOpen)}>{mobileOpen?<X/>:<Menu/>}</button><span>{navigation.find(n=>n.to===location.pathname)?.label || 'Workspace'}</span></div>
        <div className="account-menu" ref={accountRef}>
          <button className="account-trigger" onClick={()=>setAccountOpen(!accountOpen)} aria-expanded={accountOpen} aria-controls={accountOpen ? 'account-panel' : undefined}><span className="avatar">{initials}</span><span className="account-name">{user.full_name}</span><span className="account-label">Account menu</span><ChevronDown size={17} aria-hidden="true"/></button>
          {accountOpen && <div id="account-panel" className="account-panel"><div className="account-detail"><strong>{user.full_name}</strong><small>{user.email}</small></div><Link to="/settings" className="menu-item"><Settings size={18}/> Account settings</Link><button className="menu-item" onClick={signOut} disabled={loggingOut}><LogOut size={18}/>{loggingOut?'Signing out…':'Sign out'}</button></div>}
        </div>
      </header>
      <main ref={mainRef} className="main-content" id="main-content" tabIndex={-1}><Feedback error={error}/><Outlet context={{ signOut, loggingOut }}/></main>
      <FloatingAssistant key={user.id}/>
    </div>
  </div>;
}
