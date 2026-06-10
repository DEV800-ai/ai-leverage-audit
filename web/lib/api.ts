const API_BASE = process.env.NEXT_PUBLIC_API_URL ?? "";

const apiFetch = (url: string, init?: RequestInit) =>
  fetch(`${API_BASE}${url}`, { credentials: "include", ...init });

// ── Auth API ──────────────────────────────────────────────────────────────

export interface AuthUser {
  id: string;
  email: string;
}

export async function register(email: string, password: string): Promise<AuthUser> {
  const res = await apiFetch("/api/auth/register", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ email, password }),
  });
  if (!res.ok) {
    const err = await res.json().catch(() => ({ detail: res.statusText }));
    throw new Error(err.detail ?? "Registration failed");
  }
  return res.json();
}

export async function login(email: string, password: string): Promise<AuthUser> {
  const res = await apiFetch("/api/auth/login", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ email, password }),
  });
  if (!res.ok) {
    const err = await res.json().catch(() => ({ detail: res.statusText }));
    throw new Error(err.detail ?? "Login failed");
  }
  return res.json();
}

export async function logout(): Promise<void> {
  await apiFetch("/api/auth/logout", { method: "POST" });
}

export async function getMe(): Promise<AuthUser | null> {
  const res = await apiFetch("/api/auth/me");
  if (res.status === 401) return null;
  if (!res.ok) return null;
  return res.json();
}

export async function refreshToken(): Promise<AuthUser | null> {
  const res = await apiFetch("/api/auth/refresh", { method: "POST" });
  if (!res.ok) return null;
  return res.json();
}

export interface NotificationSettings {
  notify_day_15: boolean;
  notify_day_30: boolean;
}

export async function getNotificationSettings(): Promise<NotificationSettings> {
  const res = await apiFetch("/api/settings/notifications");
  if (!res.ok) throw new Error("Failed to load settings");
  return res.json();
}

export async function updateNotificationSettings(
  settings: NotificationSettings,
): Promise<NotificationSettings> {
  const res = await apiFetch("/api/settings/notifications", {
    method: "PUT",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(settings),
  });
  if (!res.ok) throw new Error("Failed to save settings");
  return res.json();
}

export interface ThirtyDayBet {
  target_workflow_id: string;
  title: string;
  hypothesis: string;
  success_metric: string;
  failure_metric: string;
  weekly_plan: string[];
  first_48h_actions: string[];
  expected_asset_created: string;
  estimated_weekly_time_hours: number;
  estimated_setup_cost_usd: number;
}

export interface KeepHumanArea {
  area: string;
  reason: string;
  severity: "low" | "medium" | "high";
}

export interface AutomationRisk {
  automation: string;
  what_could_break: string;
  mitigation: string;
}

export interface AgencyCheckpoint {
  trigger: string;
  required_action: string;
  cadence: "per_event" | "daily" | "weekly" | "monthly" | null;
}

export interface RiskAndAgencyMap {
  keep_human_areas: KeepHumanArea[];
  automation_risks: AutomationRisk[];
  agency_checkpoints: AgencyCheckpoint[];
  weekly_review_questions: string[];
  compliance_or_legal_flags: string[];
}

export interface PlaybookEntry {
  workflow_id: string;
  current_status: "not_yet_tested" | "experimenting" | "validated" | "rejected";
  summary: string;
  cycle_introduced: number | null;
  last_outcome_summary: string | null;
}

export interface FirstPlaybook {
  title: string;
  business_summary: string;
  workflow_entries: PlaybookEntry[];
  rules_for_human_involvement: string[];
  open_questions: string[];
  next_review_offset_days: number;
  cycle_number: number;
}

export interface OutcomeReport {
  prior_workflow_run_id: string;
  prior_bet_title: string;
  outcome: "succeeded" | "failed" | "mixed" | "abandoned";
  success_metric_triggered: boolean;
  failure_metric_triggered: boolean;
  actual_weekly_hours_invested: number;
  actual_setup_cost_usd: number;
  what_worked_text: string;
  what_surprised_text: string;
  what_owner_would_change_text: string;
  intent: "continue" | "pivot" | "stop";
}

export interface AuditState {
  workflow_run_id: string;
  thirty_day_bet: ThirtyDayBet;
  risk_agency_map: RiskAndAgencyMap;
  first_playbook: FirstPlaybook;
}

export interface AuditResponse {
  workflow_run_id: string;
  accepted: boolean;
  summary: string;
  markdown: string;
  state: AuditState;
}

export interface RunSummary {
  workflow_run_id: string;
  status: string;
  started_at: string;
  cycle_number: number | null;
}

export async function runAudit(intake: Record<string, unknown>): Promise<AuditResponse> {
  const res = await apiFetch("/api/audit", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ intake }),
  });
  if (!res.ok) {
    const err = await res.json().catch(() => ({ detail: res.statusText }));
    const detail = err.detail;
    if (Array.isArray(detail)) {
      const msgs = detail.map((e: { loc?: string[]; msg?: string }) => {
        const field = e.loc ? e.loc[e.loc.length - 1] : "field";
        return `${field}: ${e.msg}`;
      });
      throw new Error(msgs.join(" · "));
    }
    throw new Error(typeof detail === "string" ? detail : "Audit failed");
  }
  return res.json();
}

export async function getAudit(id: string): Promise<AuditResponse> {
  const res = await apiFetch(`/api/audit/${id}`);
  if (!res.ok) throw new Error("Report not found");
  return res.json();
}

export async function runReflect(
  outcomeReport: OutcomeReport,
): Promise<AuditResponse> {
  const res = await apiFetch("/api/reflect", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      outcome_report: outcomeReport,
      prior_workflow_run_id: outcomeReport.prior_workflow_run_id,
    }),
  });
  if (!res.ok) {
    const err = await res.json().catch(() => ({ detail: res.statusText }));
    throw new Error(err.detail ?? "Reflection failed");
  }
  return res.json();
}

export async function getHistory(): Promise<RunSummary[]> {
  const res = await apiFetch("/api/history");
  if (!res.ok) return [];
  return res.json();
}

// ── Beta API ──────────────────────────────────────────────────────────────

export interface BetaValidateResponse {
  valid: boolean;
  name?: string;
  status?: string;
  session_id?: string;
}

export interface BetaSession {
  session_id: string;
  workflow_run_id: string;
  audit_markdown: string;
  audit_result_json: Record<string, unknown>;
}

export interface BetaAuditResponse extends AuditResponse {
  session_id: string;
}

export async function validateBetaToken(token: string): Promise<BetaValidateResponse> {
  const res = await fetch(`${API_BASE}/api/beta/validate/${encodeURIComponent(token)}`);
  if (!res.ok) return { valid: false };
  return res.json();
}

export async function getBetaSession(token: string): Promise<BetaSession | null> {
  const res = await fetch(`${API_BASE}/api/beta/session/${encodeURIComponent(token)}`);
  if (!res.ok) return null;
  return res.json();
}

export async function runBetaAudit(
  token: string,
  intake: Record<string, unknown>,
): Promise<BetaAuditResponse> {
  const res = await fetch(`${API_BASE}/api/beta/audit`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ token, intake }),
  });
  if (!res.ok) {
    const err = await res.json().catch(() => ({ detail: res.statusText }));
    const detail = err.detail;
    if (Array.isArray(detail)) {
      const msgs = detail.map((e: { loc?: string[]; msg?: string }) => {
        const field = e.loc ? e.loc[e.loc.length - 1] : "field";
        return `${field}: ${e.msg}`;
      });
      throw new Error(msgs.join(" · "));
    }
    throw new Error(typeof detail === "string" ? detail : "Beta audit failed");
  }
  return res.json();
}

export async function submitBetaFeedback(data: {
  session_id: string;
  token: string;
  clarity_score: number;
  relevance_score: number;
  too_generic: number;
  would_try_bet: string;
  willingness_to_pay: string;
  most_useful_part: string;
  most_confusing_part: string;
  missing_or_wrong: string;
  permission_to_contact: boolean;
}): Promise<{ ok: boolean }> {
  const res = await fetch(`${API_BASE}/api/beta/feedback`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(data),
  });
  if (!res.ok) {
    const err = await res.json().catch(() => ({ detail: res.statusText }));
    throw new Error(err.detail ?? "Feedback submission failed");
  }
  return res.json();
}
