"use client";

import { useState, useRef, useEffect } from "react";
import { Send, Bot, User } from "lucide-react";
import { TopStatusBar } from "@/components/layout/TopStatusBar";
import { useLiveFeed } from "@/hooks/useLiveFeed";
import { api } from "@/lib/api";
import type { ChatMessage } from "@/types";

export default function CommanderChatPage() {
  const { connected } = useLiveFeed();
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [conversationId, setConversationId] = useState<string | undefined>();
  const [input, setInput] = useState("");
  const [sending, setSending] = useState(false);
  const scrollRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    scrollRef.current?.scrollTo({ top: scrollRef.current.scrollHeight });
  }, [messages]);

  async function handleSend() {
    const trimmed = input.trim();
    if (!trimmed || sending) return;

    const optimisticUser: ChatMessage = {
      id: `local-${Date.now()}`,
      conversation_id: conversationId ?? "pending",
      role: "user",
      content: trimmed,
      citations: [],
      created_at: new Date().toISOString(),
    };
    setMessages((prev) => [...prev, optimisticUser]);
    setInput("");
    setSending(true);

    try {
      const reply = (await api.chat.send(trimmed, conversationId)) as ChatMessage;
      setConversationId(reply.conversation_id);
      setMessages((prev) => [...prev, reply]);
    } catch {
      setMessages((prev) => [
        ...prev,
        {
          id: `error-${Date.now()}`,
          conversation_id: conversationId ?? "pending",
          role: "assistant",
          content:
            "Couldn't reach Commander — check that the AEGIS backend and Ollama are running.",
          citations: [],
          created_at: new Date().toISOString(),
        },
      ]);
    } finally {
      setSending(false);
    }
  }

  return (
    <div className="flex flex-1 flex-col overflow-hidden">
      <TopStatusBar connected={connected} title="AI Commander" />

      <div ref={scrollRef} className="flex-1 space-y-4 overflow-y-auto p-6">
        {messages.length === 0 && (
          <div className="tactical-card mx-auto max-w-lg rounded-sm p-6 text-center text-sm text-ink-muted">
            <Bot className="mx-auto mb-3 h-6 w-6 text-violet" strokeWidth={1.5} />
            Ask Commander about any active threat, a MITRE technique, or what
            it recommends and why. Answers are grounded in retrieved evidence
            — Athena&apos;s RAG results are cited below each reply.
          </div>
        )}

        {messages.map((m) => (
          <div
            key={m.id}
            className={`flex gap-3 ${m.role === "user" ? "flex-row-reverse" : ""}`}
          >
            <div
              className={`flex h-7 w-7 shrink-0 items-center justify-center rounded-sm ${
                m.role === "user"
                  ? "bg-cyan/10 text-cyan"
                  : "bg-violet/10 text-violet"
              }`}
            >
              {m.role === "user" ? (
                <User className="h-3.5 w-3.5" />
              ) : (
                <Bot className="h-3.5 w-3.5" />
              )}
            </div>
            <div
              className={`max-w-[70%] rounded-sm border p-3.5 text-sm ${
                m.role === "user"
                  ? "border-cyan/20 bg-cyan/5 text-ink-primary"
                  : "border-violet/20 bg-violet/5 text-ink-primary"
              }`}
            >
              <p className="whitespace-pre-wrap leading-relaxed">{m.content}</p>
              {m.citations.length > 0 && (
                <div className="mt-2 flex flex-wrap gap-1.5 border-t border-line pt-2">
                  {m.citations.map((c, i) => (
                    <span
                      key={i}
                      className="rounded-sm border border-line-bright px-1.5 py-0.5 font-mono text-[10px] text-ink-muted"
                    >
                      {c.technique_id} · {Math.round(c.score * 100)}%
                    </span>
                  ))}
                </div>
              )}
            </div>
          </div>
        ))}
      </div>

      <div className="border-t border-line p-4">
        <div className="flex items-center gap-2 rounded-sm border border-line bg-surface px-3 py-2 focus-within:border-cyan/50">
          <input
            value={input}
            onChange={(e) => setInput(e.target.value)}
            onKeyDown={(e) => e.key === "Enter" && handleSend()}
            placeholder="Ask Commander about a threat, technique, or recommendation…"
            className="flex-1 bg-transparent text-sm text-ink-primary outline-none placeholder:text-ink-faint"
          />
          <button
            onClick={handleSend}
            disabled={sending || !input.trim()}
            className="flex h-7 w-7 items-center justify-center rounded-sm text-cyan disabled:text-ink-faint"
          >
            <Send className="h-4 w-4" />
          </button>
        </div>
      </div>
    </div>
  );
}
