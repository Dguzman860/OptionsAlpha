const N8N_EXECUTOR_URL =
  process.env.N8N_EXECUTOR_WEBHOOK_URL ||
  "http://localhost:5678/webhook/alpha-execute-trade";

const MIDDLEWARE_URL = process.env.MIDDLEWARE_URL || "http://localhost:8000";

export async function triggerTradeExecution(payload: {
  signal_id: string;
  legs: unknown[];
  order_type?: string;
  limit_price?: number | null;
  strategy_type?: string;
  dry_run?: boolean;
}) {
  const res = await fetch(N8N_EXECUTOR_URL, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });
  return res.json();
}

export async function fetchMiddleware<T = unknown>(
  path: string,
  options?: RequestInit,
): Promise<T> {
  const res = await fetch(`${MIDDLEWARE_URL}${path}`, {
    ...options,
    headers: {
      "Content-Type": "application/json",
      ...options?.headers,
    },
  });
  if (!res.ok) {
    throw new Error(`Middleware error: ${res.status} ${res.statusText}`);
  }
  return res.json();
}
