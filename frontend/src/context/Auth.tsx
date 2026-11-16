import {createContext,useContext,useEffect,useState,type ReactNode} from 'react';
import {api,tokenStore} from '../services/api';
type User={id:string;username:string};
type AuthState={user:User|null;pending:boolean;login:(username:string,password:string)=>Promise<void>;logout:()=>Promise<void>};
const AuthContext=createContext<AuthState|null>(null);
export function AuthProvider({children}:{children:ReactNode}){
  const [user,setUser]=useState<User|null>(null);const [pending,setPending]=useState(true);
  useEffect(()=>{let active=true;
    if(tokenStore.get()) api<User>('/auth/me').then(v=>{if(active)setUser(v);}).catch(()=>{tokenStore.clear();}).finally(()=>{if(active)setPending(false);});
    else setPending(false);
    const expired=()=>setUser(null);window.addEventListener('aegis-session-expired',expired);
    return ()=>{active=false;window.removeEventListener('aegis-session-expired',expired);};
  },[]);
  async function login(username:string,password:string){const result=await api<{access_token:string;user:User}>('/auth/login',{method:'POST',body:JSON.stringify({username,password})});tokenStore.set(result.access_token);setUser(result.user);}
  async function logout(){try{await api('/auth/logout',{method:'POST'});}finally{tokenStore.clear();setUser(null);}}
  return <AuthContext.Provider value={{user,pending,login,logout}}>{children}</AuthContext.Provider>;
}
export function useAuth(){const value=useContext(AuthContext);if(!value)throw new Error('AuthProvider required');return value;}
