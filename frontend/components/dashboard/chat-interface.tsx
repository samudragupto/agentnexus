"use client";

import { useState, useRef, useEffect } from "react";

interface Message {
  id: string;
  role: "user" | "agent";
  content: string;
  agentType?: string;
  status?: string;
  data?: any;
  riskLevel?: string;
  requiresAuth?: boolean;
  authUrl?: string;
  timestamp: Date;
}

export default function ChatInterface() {
  const [messages, setMessages] = useState<Message[]>([]);
  const [input, setInput] = useState("");
  const [loading, setLoading] = useState(false);
  const messagesEndRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages]);

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    if (!input.trim() || loading) return;

    const userMessage: Message = {
      id: Date.now().toString(),
      role: "user",
      content: input.trim(),
      timestamp: new Date(),
    };

    setMessages((prev) => [...prev, userMessage]);
    setInput("");
    setLoading(true);

    try {
      const res = await fetch("/api/agents", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ message: userMessage.content }),
      });

      const data = await res.json();

      const agentMessage: Message = {
        id: (Date.now() + 1).toString(),
        role: "agent",
        content: data.message || data.error || "Task completed",
        agentType: data.agent_type,
        status: data.status,
        data: data.result,
        riskLevel: data.risk_level,
        requiresAuth: data.requires_auth,
        authUrl: data.auth_url,
        timestamp: new Date(),
      };

      setMessages((prev) => [...prev, agentMessage]);
    } catch {
      const errorMessage: Message = {
        id: (Date.now() + 1).toString(),
        role: "agent",
        content: "Failed to process your request. Please try again.",
        status: "error",
        timestamp: new Date(),
      };
      setMessages((prev) => [...prev, errorMessage]);
    } finally {
      setLoading(false);
    }
  }

  function renderRiskBadge(level?: string) {
    if (!level) return null;
    const colors: Record<string, string> = {
      low: "bg-green-500/10 text-green-500",
      medium: "bg-yellow-500/10 text-yellow-500",
      high: "bg-red-500/10 text-red-500",
      critical: "bg-red-700/10 text-red-700",
    };
    return (
      <span
        className={`rounded px-2 py-0.5 text-xs font-medium ${colors[level] || colors.low}`}
      >
        {level.toUpperCase()}
      </span>
    );
  }

  return (
    <div className="flex h-full flex-col rounded-lg border border-border bg-card">
      <div className="border-b border-border p-4">
        <h3 className="font-semibold">Agent Chat</h3>
        <p className="text-xs text-muted-foreground">
          Tell your agents what to do using natural language
        </p>
      </div>

      <div className="flex-1 overflow-y-auto p-4">
        {messages.length === 0 && (
          <div className="flex h-full items-center justify-center text-center">
            <div>
              <p className="text-lg font-medium text-muted-foreground">
                No messages yet
              </p>
              <p className="mt-1 text-sm text-muted-foreground">
                Try: &quot;Schedule a team meeting for tomorrow at 2pm&quot;
              </p>
              <p className="text-sm text-muted-foreground">
                or: &quot;Show my calendar events for this week&quot;
              </p>
            </div>
          </div>
        )}

        <div className="space-y-4">
          {messages.map((msg) => (
            <div
              key={msg.id}
              className={`flex ${msg.role === "user" ? "justify-end" : "justify-start"}`}
            >
              <div
                className={`max-w-[80%] rounded-lg px-4 py-3 ${
                  msg.role === "user"
                    ? "bg-primary text-primary-foreground"
                    : "bg-secondary"
                }`}
              >
                {msg.role === "agent" && (
                  <div className="mb-1 flex items-center gap-2">
                    <span className="text-xs font-medium text-primary">
                      {msg.agentType || "Agent"}
                    </span>
                    {renderRiskBadge(msg.riskLevel)}
                  </div>
                )}

                <p className="text-sm">{msg.content}</p>

                {msg.requiresAuth && msg.authUrl && (
                  <a
                    href={msg.authUrl}
                    className="mt-2 inline-block rounded bg-primary px-3 py-1.5 text-xs font-medium text-primary-foreground transition-colors hover:bg-primary/90"
                  >
                    Authorize Service
                  </a>
                )}

                {msg.data && (
                  <div className="mt-2 rounded bg-background/50 p-2">
                    {msg.data.events && (
                      <div className="space-y-1">
                        {msg.data.events.map((event: any, i: number) => (
                          <div key={i} className="text-xs">
                            <span className="font-medium">
                              {event.summary}
                            </span>
                            <span className="ml-2 text-muted-foreground">
                              {new Date(event.start).toLocaleString()}
                            </span>
                          </div>
                        ))}
                      </div>
                    )}

                    {msg.data.event_id && !msg.data.events && (
                      <div className="text-xs">
                        <p>
                          Event created:{" "}
                          <span className="font-medium">{msg.data.summary}</span>
                        </p>
                        {msg.data.link && (
                          <a
                            href={msg.data.link}
                            target="_blank"
                            rel="noopener noreferrer"
                            className="text-primary hover:underline"
                          >
                            Open in Google Calendar
                          </a>
                        )}
                      </div>
                    )}
                  </div>
                )}

                <p className="mt-1 text-xs opacity-50">
                  {msg.timestamp.toLocaleTimeString()}
                </p>
              </div>
            </div>
          ))}

          {loading && (
            <div className="flex justify-start">
              <div className="rounded-lg bg-secondary px-4 py-3">
                <div className="flex items-center gap-2">
                  <div className="h-2 w-2 animate-pulse rounded-full bg-primary" />
                  <div className="h-2 w-2 animate-pulse rounded-full bg-primary delay-75" />
                  <div className="h-2 w-2 animate-pulse rounded-full bg-primary delay-150" />
                  <span className="ml-2 text-xs text-muted-foreground">
                    Agent processing...
                  </span>
                </div>
              </div>
            </div>
          )}

          <div ref={messagesEndRef} />
        </div>
      </div>

      <form onSubmit={handleSubmit} className="border-t border-border p-4">
        <div className="flex gap-2">
          <input
            type="text"
            value={input}
            onChange={(e) => setInput(e.target.value)}
            placeholder="Tell your agents what to do..."
            disabled={loading}
            className="flex-1 rounded-lg border border-input bg-background px-4 py-2 text-sm outline-none ring-ring focus:ring-2 disabled:opacity-50"
          />
          <button
            type="submit"
            disabled={loading || !input.trim()}
            className="rounded-lg bg-primary px-6 py-2 text-sm font-medium text-primary-foreground transition-colors hover:bg-primary/90 disabled:opacity-50"
          >
            Send
          </button>
        </div>
      </form>
    </div>
  );
}