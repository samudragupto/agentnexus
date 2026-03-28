"use client";

import { useUser } from "@auth0/nextjs-auth0/client";
import { useRouter } from "next/navigation";
import { useEffect } from "react";

export default function Home() {
  const { user, isLoading } = useUser();
  const router = useRouter();

  useEffect(() => {
    if (!isLoading && user) {
      router.push("/dashboard");
    }
  }, [user, isLoading, router]);

  return (
    <div className="flex min-h-screen flex-col items-center justify-center bg-gradient-to-b from-background to-secondary/20">
      <div className="mx-auto max-w-2xl text-center">
        <div className="mb-8">
          <h1 className="text-6xl font-bold tracking-tight">
            Agent<span className="text-primary">Nexus</span>
          </h1>
          <p className="mt-4 text-xl text-muted-foreground">
            Orchestrate, Authorize, and Observe Your AI Agent Workforce
          </p>
        </div>

        <p className="mb-8 text-muted-foreground">
          Let AI agents securely act across your digital services with Auth0
          Token Vault while you see everything, control everything, and revoke
          anything.
        </p>

        <div className="flex items-center justify-center gap-4">
          <a
            href="/api/auth/login"
            className="inline-flex h-12 items-center justify-center rounded-lg bg-primary px-8 text-lg font-medium text-primary-foreground transition-colors hover:bg-primary/90"
          >
            Get Started
          </a>
          <a
            href="https://github.com/your-repo/agentnexus"
            target="_blank"
            rel="noopener noreferrer"
            className="inline-flex h-12 items-center justify-center rounded-lg border border-border px-8 text-lg font-medium transition-colors hover:bg-accent"
          >
            View Source
          </a>
        </div>

        <div className="mt-16 grid grid-cols-3 gap-8 text-left">
          <div className="rounded-lg border border-border p-6">
            <h3 className="mb-2 text-lg font-semibold">Scoped Tokens</h3>
            <p className="text-sm text-muted-foreground">
              Each agent gets only the permissions it needs. Calendar agents
              cannot read your email.
            </p>
          </div>
          <div className="rounded-lg border border-border p-6">
            <h3 className="mb-2 text-lg font-semibold">Step-Up Auth</h3>
            <p className="text-sm text-muted-foreground">
              High-risk actions automatically trigger MFA verification before
              proceeding.
            </p>
          </div>
          <div className="rounded-lg border border-border p-6">
            <h3 className="mb-2 text-lg font-semibold">Full Visibility</h3>
            <p className="text-sm text-muted-foreground">
              Real-time dashboard showing every agent action, every permission
              used, every token issued.
            </p>
          </div>
        </div>
      </div>
    </div>
  );
}