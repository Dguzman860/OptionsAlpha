import type { Metadata } from "next";
import { Inter } from "next/font/google";
import Link from "next/link";
import "./globals.css";

const inter = Inter({ subsets: ["latin"] });

export const metadata: Metadata = {
  title: "Project Alpha - Options Trading Dashboard",
  description: "Automated options trading pipeline control center",
};

const navItems = [
  { href: "/", label: "Pipeline" },
  { href: "/scanner", label: "Market Scan" },
  { href: "/suggestions", label: "Ideas" },
  { href: "/positions", label: "Tracking" },
  { href: "/trades", label: "Trades" },
  { href: "/risk", label: "Risk" },
  { href: "/settings", label: "Settings" },
];

export default function RootLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return (
    <html lang="en" className="dark">
      <body className={inter.className}>
        <div className="flex min-h-screen flex-col">
          <header className="border-b border-border bg-card">
            <div className="mx-auto flex max-w-7xl items-center justify-between px-6 py-3">
              <Link href="/" className="text-xl font-bold tracking-tight">
                <span className="text-primary">Alpha</span>
                <span className="ml-1 text-muted-foreground text-sm font-normal">
                  Options Trading
                </span>
              </Link>
              <nav className="flex items-center gap-1">
                {navItems.map((item) => (
                  <Link
                    key={item.href}
                    href={item.href}
                    className="rounded-md px-3 py-1.5 text-sm text-muted-foreground transition-colors hover:bg-accent hover:text-foreground"
                  >
                    {item.label}
                  </Link>
                ))}
              </nav>
              <div className="flex items-center gap-2">
                <span className="inline-flex items-center gap-1.5 rounded-full bg-yellow-500/10 px-2.5 py-0.5 text-xs font-medium text-yellow-500">
                  <span className="h-1.5 w-1.5 rounded-full bg-yellow-500" />
                  DRY RUN
                </span>
              </div>
            </div>
          </header>
          <main className="mx-auto w-full max-w-7xl flex-1 px-6 py-6">
            {children}
          </main>
        </div>
      </body>
    </html>
  );
}
