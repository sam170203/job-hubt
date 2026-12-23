import type { Metadata } from "next";
import { Geist, JetBrains_Mono } from "next/font/google";
import { TooltipProvider } from "@/components/ui/tooltip";
import { CommandPalette } from "@/components/palette/command-palette";
import { StatusBar } from "@/components/chrome/status-bar";
import { TopNav } from "@/components/chrome/top-nav";
import { HintBar } from "@/components/chrome/hint-bar";
import { Toaster } from "sonner";
import { AuthGate } from "@/components/auth/auth-gate";
import { OfflineBanner } from "@/components/chrome/offline-banner";
import { JobsProvider } from "@/lib/jobs-context";
import "./globals.css";

const geistSans = Geist({
  variable: "--font-geist-sans",
  subsets: ["latin"],
});

const jbMono = JetBrains_Mono({
  variable: "--font-jb-mono",
  subsets: ["latin"],
  weight: ["300", "400", "500", "600", "700"],
});

export const metadata: Metadata = {
  title: "JobOS — your career operating system",
  description: "A terminal-grade dashboard for hunting, tracking, and applying.",
};

export default function RootLayout({
  children,
}: Readonly<{ children: React.ReactNode }>) {
  return (
    <html
      lang="en"
      className={`dark ${geistSans.variable} ${jbMono.variable} h-full antialiased`}
      suppressHydrationWarning
    >
      <body className="min-h-full bg-background text-foreground">
        <TooltipProvider delayDuration={120}>
          <AuthGate>
          <JobsProvider>
            <div className="relative flex min-h-screen flex-col">
              <StatusBar />
              <TopNav />
              <OfflineBanner />
              <main className="flex-1">{children}</main>
              <HintBar />
            </div>
            <CommandPalette />
            <Toaster
              theme="dark"
              position="bottom-right"
              toastOptions={{
                style: {
                  background: "var(--bg-elev)",
                  border: "1px solid var(--border-bright)",
                  color: "var(--text)",
                  fontFamily: "var(--font-jb-mono)",
                  fontSize: "12px",
                },
              }}
            />
          </JobsProvider>
          </AuthGate>
        </TooltipProvider>
      </body>
    </html>
  );
}
