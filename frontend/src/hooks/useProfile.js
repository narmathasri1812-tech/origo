import { useEffect, useState, useCallback } from 'react';
import { api } from '../services/api';
export function useProfile() {
  const [profile,setProfile]=useState(null);
  const [error,setError]=useState('');
  const [loading,setLoading]=useState(true);
  const reload=useCallback(async()=>{
    setLoading(true);setError('');
    try {setProfile(await api('/profile'));}catch(err){setError(err.message);}finally{setLoading(false);}
  },[]);
  useEffect(()=>{reload();},[reload]);
  return {profile,setProfile,error,loading,reload};
}
