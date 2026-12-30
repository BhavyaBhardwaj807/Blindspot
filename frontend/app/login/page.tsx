import LoginPage from "@/components/login";
export const dynamic="force-dynamic";
export default function Page(){return <LoginPage demo={process.env.BLINDSPOT_PRODUCTION==="true"}/>;}
