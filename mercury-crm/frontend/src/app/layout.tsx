import type { Metadata } from "next";
import { Inter } from "next/font/google";
import "./globals.css";
import Link from "next/link";
import { LayoutDashboard, Users, Router, Settings, Send } from "lucide-react";

const inter = Inter({ subsets: ["latin"] });

export const metadata: Metadata = {
    title: "Mercury CRM",
    description: "Advanced Engagement System",
};

import Providers from "./providers";

// ...

export default function RootLayout({
    children,
}: Readonly<{
    children: React.ReactNode;
}>) {
    return (
        <html lang="en">
            <body className={inter.className}>
                <Providers>
                    <div className="flex h-screen bg-background text-foreground">
                        {/* Sidebar */}
                        <aside className="w-64 bg-card border-r border-border">
                            <div className="p-6">
                                <h1 className="text-2xl font-bold text-primary tracking-tighter uppercase font-mono">
                                    Mercury CRM
                                </h1>
                            </div>

                            <nav className="space-y-1 px-3">
                                <Link
                                    href="/dashboard"
                                    className="flex items-center px-3 py-2 text-sm font-medium rounded-none text-muted-foreground hover:bg-secondary hover:text-primary group border-l-2 border-transparent hover:border-primary transition-all"
                                >
                                    <LayoutDashboard className="mr-3 h-5 w-5 text-muted-foreground group-hover:text-primary" />
                                    Dashboard
                                </Link>

                                <Link
                                    href="/accounts"
                                    className="flex items-center px-3 py-2 text-sm font-medium rounded-none text-muted-foreground hover:bg-secondary hover:text-primary group border-l-2 border-transparent hover:border-primary transition-all"
                                >
                                    <Users className="mr-3 h-5 w-5 text-muted-foreground group-hover:text-primary" />
                                    Accounts
                                </Link>

                                <Link
                                    href="/proxies"
                                    className="flex items-center px-3 py-2 text-sm font-medium rounded-none text-muted-foreground hover:bg-secondary hover:text-primary group border-l-2 border-transparent hover:border-primary transition-all"
                                >
                                    <Router className="mr-3 h-5 w-5 text-muted-foreground group-hover:text-primary" />
                                    Proxies
                                </Link>

                                <Link
                                    href="/campaigns"
                                    className="flex items-center px-3 py-2 text-sm font-medium rounded-none text-muted-foreground hover:bg-secondary hover:text-primary group border-l-2 border-transparent hover:border-primary transition-all"
                                >
                                    <Send className="mr-3 h-5 w-5 text-muted-foreground group-hover:text-primary" />
                                    Campaigns
                                </Link>

                                <Link
                                    href="/leads/scraper"
                                    className="flex items-center px-3 py-2 text-sm font-medium rounded-none text-muted-foreground hover:bg-secondary hover:text-primary group border-l-2 border-transparent hover:border-primary transition-all"
                                >
                                    <Users className="mr-3 h-5 w-5 text-muted-foreground group-hover:text-primary" />
                                    Leads
                                </Link>

                                <Link
                                    href="/inbox"
                                    className="flex items-center px-3 py-2 text-sm font-medium rounded-none text-muted-foreground hover:bg-secondary hover:text-primary group border-l-2 border-transparent hover:border-primary transition-all"
                                >
                                    <svg xmlns="http://www.w3.org/2000/svg" width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" className="mr-3 h-5 w-5 text-muted-foreground group-hover:text-primary"><polyline points="22 12 16 12 14 15 10 15 8 12 2 12" /><path d="M5.45 5.11 2 12v6a2 2 0 0 0 2 2h16a2 2 0 0 0 2-2v-6l-3.45-6.89A2 2 0 0 0 16.76 4H7.24a2 2 0 0 0-1.79 1.11z" /></svg>
                                    Inbox
                                </Link>

                                <Link
                                    href="/settings"
                                    className="flex items-center px-3 py-2 text-sm font-medium rounded-none text-muted-foreground hover:bg-secondary hover:text-primary group border-l-2 border-transparent hover:border-primary transition-all"
                                >
                                    <Settings className="mr-3 h-5 w-5 text-muted-foreground group-hover:text-primary" />
                                    Settings
                                </Link>
                            </nav>
                        </aside>

                        {/* Main Content */}
                        <main className="flex-1 overflow-y-auto p-8">
                            {children}
                        </main>
                    </div>
                </Providers>
            </body>
        </html>
    );
}
