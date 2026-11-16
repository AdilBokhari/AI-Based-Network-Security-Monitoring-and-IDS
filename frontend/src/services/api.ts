const BASE = import.meta.env.VITE_API_BASE || '/api';
const TOKEN_KEY = 'aegis-access-token';
export const tokenStore = {get:()=>sessionStorage.getItem(TOKEN_KEY),set:(token:string)=>sessionStorage.setItem(TOKEN_KEY,token),clear:()=>sessionStorage.removeItem(TOKEN_KEY)};
export class ApiError extends Error {
  constructor(message:string,public status:number,public code:string,public details?:unknown){super(message);}
}
export async function api<T>(path:string, options:RequestInit={}):Promise<T>{
  const headers = new Headers(options.headers);
  if(tokenStore.get()) headers.set('Authorization',`Bearer ${tokenStore.get()}`);
  if(options.body && !(options.body instanceof FormData)) headers.set('Content-Type','application/json');
  const response = await fetch(BASE+path,{...options,headers});
  const body = await response.json().catch(()=>({error:{message:`Request failed (${response.status}).`}}));
  if(!response.ok){
    if(response.status===401 && path!=='/auth/login'){tokenStore.clear();window.dispatchEvent(new Event('aegis-session-expired'));}
    throw new ApiError(body.error?.message || 'The service could not complete this request.',response.status,body.error?.code || 'http_error',body.error?.details);
  }
  return body as T;
}
export function errorText(error:unknown){return error instanceof Error ? error.message : 'An unexpected error occurred. Please try again.';}
