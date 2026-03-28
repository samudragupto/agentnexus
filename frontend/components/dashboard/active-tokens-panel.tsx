"use client";

import { useState, useEffect } from "react";

interface Connection {
  connection: string;
  provider: string;
  is_social: boolean;
  has_active_token: boolean;
  user_id: string;
}

const CONNECTION_LABELS: Record<string, string> = {
  "google-oauth2": "Google",
  github: "GitHub",
  slack: "Slack",
};

export default function ActiveTokensPanel() {
  const [connections, setConnections] = useState<Connection[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    fetchConnections();
    const interval = setInterval(fetchConnections, 30000);
    return () => clearInterval(interval);
  }, []);

  async function fetchConnections() {
    try {
      const res = await fetch("/api/tokens");
      const data = await res.json();
      setConnections(data.connections || []);
    } catch {
      setConnections([]);
    } finally {
      setLoading(false);
    }
  }

  const socialConnections = connections.filter((c) => c.is_social);

  return (
    <div className="rounded-lg border border-border bg-card">
      <div className="border-b border-border p-4">
        <div className="flex items-center justify-between">
          <h3 className="font-semibold">Token Vault</h3>
          <a
            href="/connect"
            className="text-xs text-primary hover:underline"
          >
            Manage
          </a>
        </div>
        <p className="text-xs text-muted-foreground">Connected services</p>
      </div>

      <div className="p-4">
        {loading ? (
          <div className="flex items-center justify-center py-4">
            <div className="h-5 w-5 animate-spin rounded-full border-2 border-primary border-t-transparent" />
          </div>
        ) : socialConnections.length === 0 ? (
          <div className="text-center py-4">
            <p className="text-sm text-muted-foreground">
              No services connected
            </p>
            <a
              href="/connect"
              className="mt-2 inline-block text-xs text-primary hover:underline"
            >
              Connect a service
            </a>
          </div>
        ) : (
          <div className="space-y-3">
            {socialConnections.map((conn) => (
              <div
                key={conn.connection}
                className="flex items-center justify-between rounded-lg bg-secondary/50 px-3 py-2"
              >
                <div className="flex items-center gap-2">
                  <div
                    className={`h-2 w-2 rounded-full ${conn.has_active_token ? "bg-green-500" : "bg-red-500"}`}
                  />
                  <span className="text-sm font-medium">
                    {CONNECTION_LABELS[conn.connection] || conn.connection}
                  </span>
                </div>
                <span
                  className={`text-xs ${conn.has_active_token ? "text-green-500" : "text-red-500"}`}
                >
                  {conn.has_active_token ? "Active" : "Expired"}
                </span>
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  );
}