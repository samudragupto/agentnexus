import type { Metadata } from "next";
import { UserProvider } from "@auth0/nextjs-auth0/client";
import "./globals.css";

export const metadata: Metadata = {
  title: "AgentNexus - Orchestrate, Authorize, Observe",
  description:
    "Multi-agent orchestration platform with Auth0 Token Vault authorization",
};

export default function RootLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return (
    <html lang="en" className="dark">
      <body className="min-h-screen bg-background font-sans antialiased">
        <UserProvider>{children}</UserProvider>
      </body>
    </html>
  );
}