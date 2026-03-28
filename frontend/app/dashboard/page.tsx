"use client";

import { useUser } from "@auth0/nextjs-auth0/client";
import ChatInterface from "@/components/dashboard/chat-interface";
import AgentActivityFeed from "@/components/dashboard/agent-activity-feed";
import ActiveTokensPanel from "@/components/dashboard/active-tokens-panel";

export default function DashboardPage() {
  const { user } = useUser();

  if (!user) {
    return null;
  }

  return (
    <div className="grid h-full grid-cols-1 gap-6 lg:grid-cols-3">
      <div className="lg:col-span-2">
        <ChatInterface />
      </div>
      <div className="flex flex-col gap-6">
        <ActiveTokensPanel />
        <AgentActivityFeed />
      </div>
    </div>
  );
}