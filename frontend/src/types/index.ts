export type UserRole = 'STUDENT' | 'TEAM_MEMBER' | 'FACULTY' | 'MENTOR' | 'ADMIN';

export interface User {
  id: string;
  email: string;
  full_name: string;
  role: UserRole;
  is_active: boolean;
  is_verified: boolean;
  last_login_at?: string | null;
  created_at: string;
}

export interface TokenResponse {
  access_token: string;
  refresh_token: string;
  token_type: string;
  expires_in: number;
  user: User;
}

export interface StudentProfile {
  id: string;
  user_id: string;
  university?: string | null;
  course?: string | null;
  branch?: string | null;
  year?: string | null;
  bio?: string | null;
  programming_languages: string[];
  frameworks: string[];
  databases: string[];
  ai_ml_skills: string[];
  cloud_skills: string[];
  cybersecurity_skills: string[];
  interests: string[];
  preferred_domain?: string | null;
  project_duration_weeks: number;
  team_size: number;
  budget_tier: string;
  available_resources: string[];
  difficulty_preference: string;
  research_goals?: string | null;
  career_goals?: string | null;
  completion_percentage: number;
  updated_at: string;
}

export interface Project {
  id: string;
  owner_id: string;
  team_id?: string | null;
  title: string;
  problem_statement: string;
  proposed_solution: string;
  target_users: string;
  domain: string;
  required_skills: string[];
  technology_stack: string[];
  difficulty: string;
  estimated_duration_weeks: number;
  resource_requirements: string[];
  innovation_opportunities: string[];
  research_direction?: string | null;
  risks: string[];
  expected_outcome?: string | null;
  status: string;
  is_selected: boolean;
  generation_mode: string;
  generation_metadata: Record<string, unknown>;
  created_at: string;
  updated_at: string;
}

export interface ProjectEvaluation {
  id: string;
  project_id: string;
  overall_score: number;
  weights: Record<string, number>;
  criterion_scores: Record<string, number>;
  explanations: Record<string, string>;
  evidence_summary: string[];
  confidence: number;
  limitations: string[];
  scoring_method: string;
  created_at: string;
}

export interface ProjectComparison {
  id: string;
  title: string;
  project_ids: string[];
  weights: Record<string, number>;
  comparison_matrix: Record<string, {
    project_id: string;
    title: string;
    domain: string;
    difficulty: string;
    overall_score: number;
    criterion_scores: Record<string, number>;
    confidence: number;
    scoring_method: string;
  }>;
  recommended_project_id?: string | null;
  rationale?: string | null;
  created_at: string;
}

export interface EvidenceItem {
  id: string;
  project_id: string;
  source_name: string;
  title: string;
  description?: string | null;
  url: string;
  publication_date?: string | null;
  repo_metadata: Record<string, unknown>;
  technologies: string[];
  similarity_score: number;
  retrieved_at: string;
}

export interface SimilarityReport {
  id: string;
  project_id: string;
  max_similarity: number;
  average_similarity: number;
  overlap_level: string;
  existing_work: Array<{ title: string; source: string; url: string; similarity: number }>;
  similar_implementations: Array<{ title: string; source: string; url: string; similarity: number; stars?: number }>;
  potential_differentiation: string[];
  research_opportunities: string[];
  suggested_improvements: string[];
  research_analysis: {
    similarity_method?: string;
    source_grounded_findings?: Array<Record<string, unknown>>;
    ai_generated_suggestions?: {
      candidate_research_gaps?: string[];
      potential_research_questions?: string[];
      possible_contributions?: string[];
      grounding?: string;
    };
  };
  disclaimer: string;
  items: EvidenceItem[];
  connector_status: Record<string, { status: string; message?: string; count?: number }>;
  created_at: string;
}

export interface ProjectArchitecture {
  id: string;
  project_id: string;
  version: number;
  system_architecture: string;
  component_architecture: Record<string, string>;
  frontend_architecture: string;
  backend_architecture: string;
  database_design: string;
  api_structure: Array<{ method: string; path: string; purpose: string }>;
  data_flow: string;
  ai_pipeline: string;
  deployment_architecture: string;
  security_architecture: string;
  mermaid_diagrams: Record<string, string>;
  generation_mode: string;
  mentor_review_notes?: string | null;
  created_at: string;
}

export interface MVPItem {
  feature: string;
  rationale: string;
  effort_weeks?: number;
}

export interface ProjectMVP {
  id: string;
  project_id: string;
  must_have: MVPItem[];
  should_have: MVPItem[];
  could_have: MVPItem[];
  out_of_scope: MVPItem[];
  constraints_summary: Record<string, unknown>;
  generation_mode: string;
  updated_at: string;
}

export interface RoadmapTask {
  id: string;
  roadmap_id: string;
  week_number: number;
  milestone_title: string;
  title: string;
  description?: string | null;
  dependencies: string[];
  estimated_hours: number;
  priority: string;
  responsible_role: string;
  deliverables: string[];
  status: string;
  due_date?: string | null;
}

export interface Roadmap {
  id: string;
  project_id: string;
  name: string;
  roadmap_type: 'ORIGINAL' | 'RECOMMENDED' | 'ACTIVE';
  total_weeks: number;
  is_active: boolean;
  is_approved: boolean;
  parent_roadmap_id?: string | null;
  adaptation_reason?: string | null;
  roadmap_tasks: RoadmapTask[];
  created_at: string;
}

export interface TeamMember {
  id: string;
  user_id: string;
  full_name: string;
  email: string;
  team_role: string;
  status: string;
}

export interface Team {
  id: string;
  name: string;
  description?: string | null;
  owner_id: string;
  invite_code: string;
  members: TeamMember[];
  created_at: string;
}

export interface TaskComment {
  id: string;
  task_id: string;
  author_id: string;
  author_name: string;
  content: string;
  created_at: string;
}

export interface KanbanTask {
  id: string;
  project_id: string;
  team_id?: string | null;
  milestone_id?: string | null;
  assignee_id?: string | null;
  assignee_name?: string | null;
  created_by: string;
  title: string;
  description?: string | null;
  status: 'TODO' | 'IN_PROGRESS' | 'REVIEW' | 'DONE';
  priority: 'LOW' | 'MEDIUM' | 'HIGH' | 'CRITICAL';
  due_date?: string | null;
  position: number;
  tags: string[];
  comments: TaskComment[];
  created_at: string;
  updated_at: string;
}

export interface Milestone {
  id: string;
  project_id: string;
  team_id?: string | null;
  title: string;
  description?: string | null;
  due_date?: string | null;
  status: string;
  order_index: number;
  approved_by?: string | null;
  approved_at?: string | null;
  approval_notes?: string | null;
  created_at: string;
}

export interface FeedbackItem {
  id: string;
  project_id: string;
  author_id: string;
  author_name?: string | null;
  author_role?: string | null;
  milestone_id?: string | null;
  category: string;
  rating?: number | null;
  content: string;
  is_resolved: boolean;
  created_at: string;
}

export interface NotificationItem {
  id: string;
  user_id: string;
  title: string;
  message: string;
  category: string;
  is_read: boolean;
  link?: string | null;
  created_at: string;
}

export interface SecurityFinding {
  id: string;
  assessment_id: string;
  category: string;
  issue: string;
  severity: 'CRITICAL' | 'HIGH' | 'MEDIUM' | 'LOW' | 'INFO';
  evidence: string;
  affected_component: string;
  recommendation: string;
  remediation_status: 'OPEN' | 'IN_PROGRESS' | 'REMEDIATED' | 'ACCEPTED';
  source_tool: string;
  created_at: string;
}

export interface SecurityAssessment {
  id: string;
  project_id: string;
  overall_risk_level: string;
  score: number;
  assets: Array<{ asset: string; classification: string }>;
  threats: Array<{ threat: string; stride: string }>;
  controls: string[];
  tools_executed: string[];
  tools_unavailable: string[];
  summary: string;
  findings: SecurityFinding[];
  created_at: string;
}

export interface GitHubConnection {
  id: string;
  project_id: string;
  repo_owner: string;
  repo_name: string;
  repo_url: string;
  default_branch: string;
  is_private: boolean;
  stars_count: number;
  forks_count: number;
  open_issues_count: number;
  repo_metadata: Record<string, unknown>;
  last_synced_at?: string | null;
  activities: Array<{
    id: string;
    activity_type: string;
    external_id: string;
    title: string;
    author_login?: string | null;
    url?: string | null;
    occurred_at?: string | null;
  }>;
}

export interface RiskAssessment {
  id: string;
  project_id: string;
  overall_risk_score: number;
  risk_level: string;
  analysis_method: string;
  risk_items: Array<{
    category: string;
    severity: string;
    score: number;
    signal: string;
    mitigation: string;
  }>;
  metrics_snapshot: Record<string, number>;
  recommendations: string[];
  disclaimer: string;
  created_at: string;
}

export interface AIMentorMessage {
  id: string;
  project_id: string;
  user_id: string;
  role: 'user' | 'assistant';
  topic: string;
  content: string;
  references: Array<{ type: string; label: string; url?: string }>;
  generation_mode: string;
  created_at: string;
}

export interface MentorRequestReply {
  id: string;
  request_id: string;
  author_id: string;
  author_name: string;
  author_role: string;
  content: string;
  created_at: string;
}

export interface MentorRequest {
  id: string;
  project_id?: string | null;
  project_title?: string | null;
  student_id: string;
  student_name: string;
  student_email: string;
  mentor_id?: string | null;
  mentor_name?: string | null;
  mentor_email?: string | null;
  subject: string;
  category: string;
  priority: 'LOW' | 'MEDIUM' | 'HIGH' | 'URGENT';
  description: string;
  status: 'OPEN' | 'IN_REVIEW' | 'REPLIED' | 'RESOLVED';
  replies: MentorRequestReply[];
  created_at: string;
  updated_at: string;
}
