"use client";

import { useState, useEffect } from "react";

interface AuditEntry {
  id: string;
  action: string;
  agent_type: string | null;
  connection_name: string | null;
  risk_level: string | null;
  details: any;
  created_at: string;
}

const ACTION_LABELS: Record<string, string> = {
  token_requested: "Token Requested",
  token_granted: "Token Granted",
  token_refreshed: "Token Refreshed",
  token_revoked: "Token Revoked",
  agent_started: "Agent Started",
  agent_completed: "Agent Completed",
  agent_failed: "Agent Failed",
  agent_paused: "Agent Paused",
  step_up_triggered: "Step-Up Triggered",
  consent_granted: "Consent Granted",
};

const ACTION_COLORS: Record<string, string> = {
  token_granted: "text-green-500",
  agent_completed: "text-green-500",
  consent_granted: "text-green-500",
  token_requested: "text-blue-500",
  agent_started: "text-blue-500",
  token_refreshed: "text-yellow-500",
  agent_paused: "text-yellow-500",
  step_up_triggered: "text-orange-500",
  token_revoked: "text-red-500",
  agent_failed: "text-red-500",
};

export default function AgentActivityFeed() {
  const [logs, setLogs] = useState<AuditEntry[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    fetchLogs();
    const interval = setInterval(fetchLogs, 10000);
    return () => clearInterval(interval);
  }, []);

  async function fetchLogs() {
    try {
      const res = await fetch("/api/agents", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ _action: "history" }),
      });

      if (res.ok) {
        const data = await res.json();
        setLogs(data.logs || []);
      }
    } catch {
      // silently fail on polling
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="flex-1 rounded-lg border border-border bg-card">
      <div className="border-b border-border p-4">
        <h3 className="font-semibold">Activity Feed</h3>
        <p className="text-xs text-muted-foreground">Recent agent actions</p>
      </div>

      <div className="max-h-80 overflow-y-auto p-4">
        {loading ? (
          <div className="flex items-center justify-center py-4">
            <div className="h-5 w-5 animate-spin rounded-full border-2 border-primary border-t-transparent" />
          </div>
        ) : logs.length === 0 ? (
          <p className="text-center text-sm text-muted-foreground py-4">
            No activity yet. Send a message to get started.
          </p>
        ) : (
          <div className="space-y-3">
            {logs.slice(0, 20).map((log) => (
              <div
                key={log.id}
                className="flex items-start gap-2 rounded-lg bg-secondary/30 px-3 py-2"
              >
                <div
                  className={`mt-0.5 h-2 w-2 flex-shrink-0 rounded-full ${
                    ACTION_COLORS[log.action]
                      ? ACTION_COLORS[log.action].replace("text-", "bg-")
                      : "bg-gray-500"
                  }`}
                />
                <div className="flex-1 min-w-0">
                  <p className="text-xs font-medium">
                    <span className={ACTION_COLORS[log.action] || ""}>
                      {ACTION_LABELS[log.action] || log.action}
                    </span>
                    {log.agent_type && (
                      <span className="ml-1 text-muted-foreground">
                        by {log.agent_type}
                      </span>
                    )}
                  </p>
                  {log.connection_name && (
                    <p className="text-xs text-muted-foreground">
                      {log.connection_name}
                    </p>
                  )}
                  <p className="text-xs text-muted-foreground">
                    {new Date(log.created_at).toLocaleTimeString()}
                  </p>
                </div>
                {log.risk_level && log.risk_level !== "low" && (
                  <span
                    className={`flex-shrink-0 rounded px-1.5 py-0.5 text-xs ${
                      log.risk_level === "high"
                        ? "bg-red-500/10 text-red-500"
                        : "bg-yellow-500/10 text-yellow-500"
                    }`}
                  >
                    {log.risk_level}
                  </span>
                )}
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  );
}