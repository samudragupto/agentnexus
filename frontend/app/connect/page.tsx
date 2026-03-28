"use client";

import { useState, useEffect } from "react";

interface ServiceConfig {
  id: string;
  name: string;
  connection: string;
  description: string;
  icon: string;
  scopes: string[];
}

const AVAILABLE_SERVICES: ServiceConfig[] = [
  {
    id: "google-calendar",
    name: "Google Calendar",
    connection: "google-oauth2",
    description: "Create, read, and manage calendar events",
    icon: "C",
    scopes: [
      "https://www.googleapis.com/auth/calendar",
      "https://www.googleapis.com/auth/calendar.events",
    ],
  },
  {
    id: "github",
    name: "GitHub",
    connection: "github",
    description: "Manage repositories, issues, and pull requests",
    icon: "G",
    scopes: ["repo", "read:user"],
  },
  {
    id: "slack",
    name: "Slack",
    connection: "slack",
    description: "Post messages and manage channels",
    icon: "S",
    scopes: ["chat:write", "channels:read"],
  },
];

export default function ConnectPage() {
  const [connections, setConnections] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);
  const [connecting, setConnecting] = useState<string | null>(null);

  useEffect(() => {
    fetchConnections();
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

  async function connectService(service: ServiceConfig) {
    setConnecting(service.id);
    try {
      const res = await fetch("/api/tokens/connect", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          connection: service.connection,
          scopes: service.scopes,
        }),
      });
      const data = await res.json();

      if (data.authorization_url) {
        window.location.href = data.authorization_url;
      } else {
        await fetchConnections();
      }
    } catch {
      setConnecting(null);
    }
  }

  function isConnected(connection: string): boolean {
    return connections.some(
      (c: any) => c.connection === connection && c.has_active_token
    );
  }

  if (loading) {
    return (
      <div className="flex items-center justify-center py-20">
        <div className="h-8 w-8 animate-spin rounded-full border-4 border-primary border-t-transparent" />
      </div>
    );
  }

  return (
    <div className="mx-auto max-w-4xl">
      <div className="mb-8">
        <h1 className="text-3xl font-bold">Connect Services</h1>
        <p className="mt-2 text-muted-foreground">
          Connect your external services to let agents act on your behalf.
          Tokens are securely managed by Auth0 Token Vault.
        </p>
      </div>

      <div className="grid gap-6 sm:grid-cols-2 lg:grid-cols-3">
        {AVAILABLE_SERVICES.map((service) => {
          const connected = isConnected(service.connection);
          return (
            <div
              key={service.id}
              className="rounded-lg border border-border bg-card p-6 transition-shadow hover:shadow-lg"
            >
              <div className="mb-4 flex items-center gap-3">
                <div className="flex h-12 w-12 items-center justify-center rounded-lg bg-primary/10 text-xl font-bold text-primary">
                  {service.icon}
                </div>
                <div>
                  <h3 className="font-semibold">{service.name}</h3>
                  {connected && (
                    <span className="text-xs text-green-500">Connected</span>
                  )}
                </div>
              </div>

              <p className="mb-4 text-sm text-muted-foreground">
                {service.description}
              </p>

              <div className="mb-4">
                <p className="mb-1 text-xs font-medium text-muted-foreground">
                  Requested Scopes:
                </p>
                <div className="flex flex-wrap gap-1">
                  {service.scopes.map((scope) => (
                    <span
                      key={scope}
                      className="rounded bg-secondary px-2 py-0.5 text-xs"
                    >
                      {scope.split("/").pop() || scope}
                    </span>
                  ))}
                </div>
              </div>

              <button
                onClick={() => connectService(service)}
                disabled={connected || connecting === service.id}
                className={`w-full rounded-lg px-4 py-2 text-sm font-medium transition-colors ${
                  connected
                    ? "bg-green-500/10 text-green-500 cursor-default"
                    : connecting === service.id
                      ? "bg-muted text-muted-foreground cursor-wait"
                      : "bg-primary text-primary-foreground hover:bg-primary/90"
                }`}
              >
                {connected
                  ? "Connected"
                  : connecting === service.id
                    ? "Connecting..."
                    : "Connect"}
              </button>
            </div>
          );
        })}
      </div>

      <div className="mt-12 rounded-lg border border-border bg-card p-6">
        <h2 className="mb-4 text-lg font-semibold">Token Vault Security</h2>
        <div className="grid gap-4 sm:grid-cols-3">
          <div>
            <h4 className="text-sm font-medium">Encrypted Storage</h4>
            <p className="text-xs text-muted-foreground">
              All tokens are encrypted at rest in Auth0 Token Vault
            </p>
          </div>
          <div>
            <h4 className="text-sm font-medium">Automatic Refresh</h4>
            <p className="text-xs text-muted-foreground">
              Tokens are refreshed automatically before expiration
            </p>
          </div>
          <div>
            <h4 className="text-sm font-medium">Instant Revocation</h4>
            <p className="text-xs text-muted-foreground">
              Revoke any connection instantly from the dashboard
            </p>
          </div>
        </div>
      </div>
    </div>
  );
}