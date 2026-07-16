const API_BASE_URL =
  process.env.NEXT_PUBLIC_API_BASE_URL ?? "http://localhost:8000/api/v1";

class ApiError extends Error {
  constructor(public status: number, message: string) {
    super(message);
  }
}

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const res = await fetch(`${API_BASE_URL}${path}`, {
    headers: { "Content-Type": "application/json" },
    ...init,
  });
  if (!res.ok) {
    const body = await res.text().catch(() => "");
    throw new ApiError(res.status, body || res.statusText);
  }
  if (res.status === 204) return undefined as T;
  return res.json() as Promise<T>;
}

export const api = {
  threats: {
    list: (params?: { severity?: string; status?: string }) => {
      const qs = new URLSearchParams(params as Record<string, string>).toString();
      return request(`/threats${qs ? `?${qs}` : ""}`);
    },
    get: (id: string) => request(`/threats/${id}`),
    updateStatus: (id: string, status: string) =>
      request(`/threats/${id}/status?new_status=${status}`, { method: "PATCH" }),
    decideAction: (
      actionId: string,
      approve: boolean,
      approvedBy: string
    ) =>
      request(`/threats/actions/${actionId}/decision`, {
        method: "POST",
        body: JSON.stringify({ approve, approved_by: approvedBy }),
      }),
  },
  hosts: {
    list: () => request("/hosts"),
    get: (id: string) => request(`/hosts/${id}`),
  },
  agents: {
    status: () => request("/agents/status"),
  },
  events: {
    ingest: (event: unknown) =>
      request("/events", { method: "POST", body: JSON.stringify(event) }),
  },
  chat: {
    send: (message: string, conversationId?: string, threatId?: string) =>
      request("/chat", {
        method: "POST",
        body: JSON.stringify({
          message,
          conversation_id: conversationId,
          threat_id: threatId,
        }),
      }),
    history: (conversationId: string) =>
      request(`/chat/${conversationId}/messages`),
  },
};
