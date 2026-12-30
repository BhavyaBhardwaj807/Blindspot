import type {Metadata} from "next";
import {GeistSans} from "geist/font/sans";
import {GeistMono} from "geist/font/mono";
import "./globals.css";
export const metadata: Metadata = {title:"Blindspot — See what AI misses", description:"AI scholarship guidance evaluation workspace"};
export default function RootLayout({children}:{children:React.ReactNode}) {
 return <html lang="en" className={GeistSans.variable+" "+GeistMono.variable} suppressHydrationWarning>
   <body suppressHydrationWarning>{children}</body>
 </html>;
}
