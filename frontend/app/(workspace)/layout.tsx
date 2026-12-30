import {cookies} from "next/headers";
import {redirect} from "next/navigation";
import {apiOrigin, sessionCookie} from "@/lib/server";
import type {User} from "@/lib/types";
import {Workspace} from "@/components/workspace";
import Link from "next/link";

export default async function Layout({children}:{children:React.ReactNode}) {
 const session=(await cookies()).get(sessionCookie)?.value;
 if (!session) redirect("/login");
 let response: Response;
 try { response=await fetch(apiOrigin()+"/api/auth/me",{headers:{Authorization:"Bearer "+session},cache:"no-store",signal:AbortSignal.timeout(5000)}); }
 catch { return <main className="standalone"><h1>Workspace unavailable</h1><p>Check that FastAPI and PostgreSQL are running.</p><Link className="button" href="/overview">Try again</Link></main>; }
 if(response.status===401||response.status===403) redirect("/login?expired=1");
 if(!response.ok) return <main className="standalone"><h1>Workspace unavailable</h1><p>The API could not restore your session.</p><Link className="button" href="/overview">Try again</Link></main>;
 const user: User=await response.json();
 return <Workspace user={user} demo={process.env.BLINDSPOT_PRODUCTION==="true"||process.env.BLINDSPOT_DEMO_UI==="true"}>{children}</Workspace>;
}
