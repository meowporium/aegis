"use client";

import { useEffect, useRef, useState } from "react";
import type { LiveEvent } from "@/types";

const WS_URL =
  process.env.NEXT_PUBLIC_WS_URL ?? "ws://localhost:8000/ws/live";

/**
 * Subscribes to the single AEGIS WebSocket feed and keeps a rolling buffer
 * of the most recent events in memory (no browser storage — see artifact
 * constraints / this is a real Next.js app so it's just component state).
 */
export function useLiveFeed(bufferSize = 200) {
  const [events, setEvents] = useState<LiveEvent[]>([]);
  const [connected, setConnected] = useState(false);
  const socketRef = useRef<WebSocket | null>(null);

  useEffect(() => {
    let cancelled = false;
    let retryDelay = 1000;

    function connect() {
      const ws = new WebSocket(WS_URL);
      socketRef.current = ws;

      ws.onopen = () => {
        if (cancelled) return;
        setConnected(true);
        retryDelay = 1000;
      };

      ws.onmessage = (msg) => {
        try {
          const parsed: LiveEvent = JSON.parse(msg.data);
          setEvents((prev) => [parsed, ...prev].slice(0, bufferSize));
        } catch {
          // ignore malformed frames
        }
      };

      ws.onclose = () => {
        if (cancelled) return;
        setConnected(false);
        setTimeout(connect, retryDelay);
        retryDelay = Math.min(retryDelay * 1.5, 15000);
      };

      ws.onerror = () => ws.close();
    }

    connect();
    return () => {
      cancelled = true;
      socketRef.current?.close();
    };
  }, [bufferSize]);

  return { events, connected };
}
