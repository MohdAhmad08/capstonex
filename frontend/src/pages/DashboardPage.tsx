import { Link } from 'react-router-dom';
import { useQuery } from '@tanstack/react-query';
import {
  Bar,
  BarChart,
  CartesianGrid,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts';
import { ArrowRight, CheckCircle2, Compass, ShieldAlert, Users } from 'lucide-react';
import { apiRequest } from '@/api/client';
import { useAuth } from '@/context/AuthContext';
import { Badge, Button, Card, LoadingSkeleton, ProgressBar } from '@/components/ui/primitives';

interface DashboardAnalytics {
  scope: string;
  data_provenance: string;
  profile_completion?: number;
  project_count?: number;
  active_project?: {
    id: string;
    title: string;
    status: string;
    domain: string;
    progress_pct: number;
  } | null;
  task_distribution?: Array<{ status: string; count: number }>;
  milestone_stats?: { total: number; approved: number; delayed: number };
  evidence_count?: number;
  latest_evaluation_score?: number | null;
  latest_security_score?: number | null;
  latest_risk_level?: string | null;
  totals?: Record<string, number>;
  role_distribution?: Array<{ role: string; count: number }>;
  projects_summary?: Array<{ id: string; title: string; status: string; domain: string }>;
}

export function DashboardPage() {
  const { user, activeProjectId } = useAuth();
  const { data, isLoading } = useQuery({
    queryKey: ['dashboard-analytics', activeProjectId],
    queryFn: () =>
      apiRequest<DashboardAnalytics>(
        activeProjectId ? `/analytics/dashboard?project_id=${activeProjectId}` : '/analytics/dashboard',
      ),
  });

  if (isLoading) return <LoadingSkeleton rows={4} />;

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-[#F5F5F5]">
            Welcome back, {user?.full_name}
          </h1>
          <p className="text-sm text-[#C0C0C0]">
            Role: <span className="text-[#F5F5F5] font-medium">{user?.role}</span> · Live Database Telemetry ({data?.data_provenance})
          </p>
        </div>
        <div className="flex flex-wrap gap-2">
          {user?.role === 'STUDENT' && (
            <>
              <Link to="/discovery"><Button size="sm"><Compass className="h-4 w-4" /> Generate Ideas</Button></Link>
              <Link to="/kanban"><Button variant="secondary" size="sm">Open Kanban</Button></Link>
            </>
          )}
          {(user?.role === 'FACULTY' || user?.role === 'MENTOR') && (
            <Link to="/faculty"><Button size="sm">Open Review Portal <ArrowRight className="h-4 w-4" /></Button></Link>
          )}
          {user?.role === 'ADMIN' && (
            <Link to="/admin"><Button size="sm">Open Admin Console <ArrowRight className="h-4 w-4" /></Button></Link>
          )}
        </div>
      </div>

      {data?.scope === 'ADMIN' && (
        <div className="space-y-5">
          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
            {Object.entries(data.totals || {}).map(([k, v]) => (
              <Card key={k}>
                <p className="text-xs uppercase tracking-wider text-[#C0C0C0]">{k}</p>
                <p className="mt-2 text-3xl font-bold text-[#F5F5F5]">{v}</p>
              </Card>
            ))}
          </div>
          <Card>
            <h2 className="text-base font-semibold mb-4">User Role Distribution</h2>
            <div className="h-64">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={data.role_distribution || []}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#555555" />
                  <XAxis dataKey="role" stroke="#C0C0C0" fontSize={12} />
                  <YAxis stroke="#C0C0C0" fontSize={12} allowDecimals={false} />
                  <Tooltip contentStyle={{ backgroundColor: '#333333', border: '1px solid #555555' }} />
                  <Bar dataKey="count" fill="#E10600" radius={[4, 4, 0, 0]} />
                </BarChart>
              </ResponsiveContainer>
            </div>
          </Card>
        </div>
      )}

      {(data?.scope === 'FACULTY' || data?.scope === 'MENTOR') && (
        <div className="space-y-5">
          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
            <Card><p className="text-xs text-[#C0C0C0] uppercase">Assigned Projects</p><p className="text-3xl font-bold mt-2">{data.totals?.assigned_projects ?? 0}</p></Card>
            <Card><p className="text-xs text-[#C0C0C0] uppercase">Total Milestones</p><p className="text-3xl font-bold mt-2">{data.totals?.total_milestones ?? 0}</p></Card>
            <Card><p className="text-xs text-[#C0C0C0] uppercase">Pending Review</p><p className="text-3xl font-bold mt-2 text-[#F0B429]">{data.totals?.pending_approvals ?? 0}</p></Card>
            <Card><p className="text-xs text-[#C0C0C0] uppercase">Approved Milestones</p><p className="text-3xl font-bold mt-2 text-[#3DBB78]">{data.totals?.approved_milestones ?? 0}</p></Card>
          </div>
          <Card>
            <h2 className="text-base font-semibold mb-3">Assigned Capstone Projects</h2>
            <div className="space-y-2">
              {(data.projects_summary || []).length === 0 ? (
                <p className="text-sm text-[#C0C0C0]">No projects assigned yet. Students can invite you via Faculty/Mentor portal.</p>
              ) : (
                (data.projects_summary || []).map((p) => (
                  <div key={p.id} className="flex items-center justify-between rounded border border-[#555555] bg-[#333333] p-3">
                    <div>
                      <p className="font-medium text-sm">{p.title}</p>
                      <p className="text-xs text-[#C0C0C0]">{p.domain}</p>
                    </div>
                    <Badge variant="silver">{p.status}</Badge>
                  </div>
                ))
              )}
            </div>
          </Card>
        </div>
      )}

      {(data?.scope === 'STUDENT' || data?.scope === 'TEAM_MEMBER') && (
        <>
          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
            <Card>
              <p className="text-xs uppercase text-[#C0C0C0]">Profile Completion</p>
              <p className="text-2xl font-bold mt-1 mb-2">{data.profile_completion ?? 0}%</p>
              <ProgressBar value={data.profile_completion ?? 0} />
            </Card>
            <Card>
              <p className="text-xs uppercase text-[#C0C0C0]">Candidate / Active Projects</p>
              <p className="text-3xl font-bold mt-2">{data.project_count ?? 0}</p>
              <p className="text-xs text-[#C0C0C0] mt-1">Evidence Items: {data.evidence_count ?? 0}</p>
            </Card>
            <Card>
              <p className="text-xs uppercase text-[#C0C0C0]">Latest Heuristic Eval / AppSec</p>
              <div className="mt-2 flex items-baseline gap-3">
                <span className="text-2xl font-bold">{data.latest_evaluation_score ?? '—'}</span>
                <span className="text-xs text-[#C0C0C0]">Eval</span>
                <span className="text-2xl font-bold text-[#3DBB78]">{data.latest_security_score ?? '—'}</span>
                <span className="text-xs text-[#C0C0C0]">Sec</span>
              </div>
            </Card>
            <Card>
              <p className="text-xs uppercase text-[#C0C0C0]">Risk & Milestones</p>
              <div className="mt-2 flex items-center gap-2">
                <Badge variant={data.latest_risk_level === 'HIGH' ? 'red' : data.latest_risk_level === 'MEDIUM' ? 'warning' : 'success'}>
                  Risk: {data.latest_risk_level || 'Unanalyzed'}
                </Badge>
              </div>
              <p className="text-xs text-[#C0C0C0] mt-2">
                Milestones Approved: {data.milestone_stats?.approved ?? 0}/{data.milestone_stats?.total ?? 0}
              </p>
            </Card>
          </div>

          <div className="grid grid-cols-1 lg:grid-cols-3 gap-5">
            <Card className="lg:col-span-2">
              <div className="flex items-center justify-between mb-4">
                <h2 className="text-base font-semibold">Kanban Task Distribution</h2>
                {data.active_project && <Badge variant="red">{data.active_project.title}</Badge>}
              </div>
              <div className="h-64">
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart data={data.task_distribution || []}>
                    <CartesianGrid strokeDasharray="3 3" stroke="#555555" />
                    <XAxis dataKey="status" stroke="#C0C0C0" fontSize={12} />
                    <YAxis stroke="#C0C0C0" fontSize={12} allowDecimals={false} />
                    <Tooltip contentStyle={{ backgroundColor: '#333333', border: '1px solid #555555' }} />
                    <Bar dataKey="count" fill="#E10600" radius={[4, 4, 0, 0]} />
                  </BarChart>
                </ResponsiveContainer>
              </div>
            </Card>

            <Card className="space-y-4">
              <h2 className="text-base font-semibold">Capstone Lifecycle Checklist</h2>
              <div className="space-y-2.5 text-sm">
                {[
                  { label: 'Complete Student Profile', to: '/profile', done: (data.profile_completion ?? 0) >= 60 },
                  { label: 'Generate & Compare Ideas', to: '/discovery', done: (data.project_count ?? 0) > 0 },
                  { label: 'Validate Public Evidence', to: '/evidence', done: (data.evidence_count ?? 0) > 0 },
                  { label: 'Generate Architecture & MVP', to: '/architecture', done: !!data.active_project },
                  { label: 'Run Cybersecurity Scan', to: '/security', done: data.latest_security_score !== null },
                  { label: 'Track Team Kanban & Risks', to: '/kanban', done: (data.active_project?.progress_pct ?? 0) > 0 },
                ].map((step) => (
                  <Link
                    key={step.label}
                    to={step.to}
                    className="flex items-center justify-between rounded border border-[#555555] bg-[#333333] px-3 py-2 hover:border-[#E10600]"
                  >
                    <span className="flex items-center gap-2">
                      <CheckCircle2 className={step.done ? 'h-4 w-4 text-[#3DBB78]' : 'h-4 w-4 text-[#555555]'} />
                      <span>{step.label}</span>
                    </span>
                    <ArrowRight className="h-3.5 w-3.5 text-[#C0C0C0]" />
                  </Link>
                ))}
              </div>
            </Card>
          </div>
        </>
      )}
    </div>
  );
}
