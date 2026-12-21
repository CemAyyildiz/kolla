export type Role = "security" | "vice_principal" | "principal" | "counselor" | "district" | "duty_teacher";

export interface User {
  id: number;
  username: string;
  full_name: string;
  role: Role;
  on_site: boolean;
  phone?: string | null;
}

export interface Location {
  id: number;
  name: string;
  detail?: string | null;
}

export interface Camera {
  id: number;
  name: string;
  location: Location;
}

export type Severity = "critical" | "medium" | "low" | "suppressed" | "review";
export type IncidentStatus = "open" | "claimed" | "resolved" | "closed" | "unanswered";
export type EscalationLevel = "security" | "duty_teacher" | "vice_principal" | "principal" | "district";

export interface Incident {
  id: number;
  severity: Severity;
  status: IncidentStatus;
  threat_type: string | null;
  summary: string | null;
  rationale: string | null;
  people_count: number | null;
  injury: boolean | null;
  camera: { id: number; name: string } | null;
  location: Location | null;
  created_at: string;
  deadline_at: string | null;
  escalation_level: EscalationLevel | null;
  assigned_to: User | null;
  claimed_by: User | null;
  claimed_at: string | null;
  resolved_at: string | null;
  emergency_called_by: User | null;
  emergency_called_at: string | null;
  has_evidence: boolean;
  task_url?: string | null;
}

export interface IncidentEvent {
  at: string;
  kind: string;
  actor: string | User | null;
  detail: unknown;
}

export type AgentName = "incident" | "oversight" | "pattern";
export type TraceKind = "start" | "tool_call" | "tool_result" | "decision" | "error";

export interface TraceStep {
  id: number;
  run_id: string;
  agent: AgentName;
  incident_id: number | null;
  seq: number;
  kind: TraceKind;
  name: string | null;
  content: unknown;
  at: string;
}

export interface EmergencyPayload {
  school_name: string;
  address: string;
  location: string;
  threat_type: string;
  people_count: number | null;
  injury: boolean | null;
  time: string;
  evidence_url: string | null;
  contact_name: string | null;
  contact_phone: string | null;
  updates: string[];
}

export interface EmergencyPackage {
  id: number;
  incident_id: number;
  version: number;
  sent_at: string;
  simulation: boolean;
  called_by: string | User | null;
  called_at: string | null;
  evidence_url?: string | null;
  payload: EmergencyPayload;
}

export interface IncidentDetail extends Incident {
  events: IncidentEvent[];
  trace: TraceStep[];
  package: EmergencyPackage | null;
}

export interface Observation {
  id: number;
  at: string;
  kind: string;
  description: string;
}

export interface CaseFile {
  id: number;
  location: { id: number; name: string };
  time_slot: string;
  status: "open" | "valid" | "unfounded";
  summary: string | null;
  suggestion: string | null;
  created_at: string;
  observations: Observation[];
}

export interface TaskView {
  incident: Incident;
  teacher_name: string;
  can_claim: boolean;
  can_resolve: boolean;
}

export interface PublicSettings {
  school_name: string;
  timers: {
    critical_claim_s: number;
    duty_claim_s: number;
    vp_claim_s: number;
    principal_claim_s: number;
  };
  llm_configured: boolean;
  detector: string;
  /** Set only in the public demo, where every visitor is meant to see it. */
  demo_password?: string | null;
}

export interface FrameResult {
  blurred_jpeg_b64: string;
  faces: number;
  triggered: boolean;
  signals: unknown;
}

export interface CounselorReport {
  generated_at: string | null;
  text: string | null;
  clusters: unknown;
}

export interface WeeklyReport {
  from: string;
  to: string;
  total: number;
  by_severity: Partial<Record<Severity, number>>;
  avg_claim_s: number | null;
  claimed_in_time_pct: number | null;
  violations: number;
  unanswered: number;
}

export interface GeneratedText {
  generated_at: string | null;
  text: string | null;
}

export interface Heatmap {
  cells: { location: string; hour: number; count: number }[];
}

export interface DutyShift {
  id: number;
  teacher: { id: number; full_name: string };
  location: { id: number; name: string };
  weekday: number | null;
  start: string;
  end: string;
}

export interface DutyShiftInput {
  teacher_id: number;
  location_id: number;
  weekday: number | null;
  start: string;
  end: string;
}

export interface ViolationRow {
  incident_id: number;
  level: EscalationLevel | string;
  person: string | null;
  deadline_s: number;
  elapsed_s: number;
  at: string;
}

export interface DistrictSchool {
  name: string;
  incidents: number;
  avg_response_s: number | null;
  violations: ViolationRow[];
}

export interface DistrictReport {
  schools: DistrictSchool[];
}

export interface LiveEvent<T = unknown> {
  type: string;
  data: T;
}
