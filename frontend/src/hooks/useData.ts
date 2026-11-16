import {useCallback,useEffect,useState} from 'react';
import {api,errorText} from '../services/api';
export function useData<T>(path:string|null){
  const [loaded,setLoaded]=useState<{path:string;value:T}>();const [loading,setLoading]=useState(true);const [error,setError]=useState('');const [version,setVersion]=useState(0);
  const reload=useCallback(()=>setVersion(x=>x+1),[]);
  useEffect(()=>{if(!path){setLoading(false);setError('');return;}const controller=new AbortController();setLoading(true);setError('');
    api<T>(path,{signal:controller.signal}).then(value=>{if(!controller.signal.aborted)setLoaded({path,value});}).catch(e=>{if(!controller.signal.aborted)setError(errorText(e));}).finally(()=>{if(!controller.signal.aborted)setLoading(false);});
    return ()=>controller.abort();
  },[path,version]);
  return {data:loaded?.path===path?loaded.value:undefined,loading,error,reload};
}
