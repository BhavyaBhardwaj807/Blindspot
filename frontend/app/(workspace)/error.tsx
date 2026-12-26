"use client";
export default function ErrorPage({reset}:{reset:()=>void}){return <div className="notice" role="alert"><h2>Something went wrong</h2><button className="button" onClick={reset}>Try again</button></div>;}
