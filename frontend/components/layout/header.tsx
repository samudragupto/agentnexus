"use client";

import { useUser } from "@auth0/nextjs-auth0/client";
import UserProfile from "@/components/auth/user-profile";

export default function Header() {
  const { user } = useUser();

  return (
    <header className="flex h-16 items-center justify-between border-b border-border bg-card px-6">
      <div>
        <h2 className="text-lg font-semibold">Authorization Observatory</h2>
        <p className="text-xs text-muted-foreground">
          Monitor and control your AI agents in real-time
        </p>
      </div>

      <div className="flex items-center gap-4">
        {user && <UserProfile user={user} />}
      </div>
    </header>
  );
}