import { useState } from 'react';
import { useMutation, useQuery } from '@tanstack/react-query';
import { ShieldAlert, ShieldCheck } from 'lucide-react';
import { apiRequest } from '@/api/client';
import { useAuth } from '@/context/AuthContext';
import type { SecurityAssessment, SecurityFinding } from '@/types';
import { Badge, Button, Card, EmptyState, ErrorBanner, LoadingSkeleton } from '@/components/ui/primitives';

export function SecurityPage() {
  const { activeProjectId } = useAuth();
  const [runBandit, setRunBandit] = useState(true);
  const [err, setErr] = useState<string | null>(null);

  const { data: assessments = [], isLoading, refetch } = useQuery({
    queryKey: ['security', activeProjectId],
    queryFn: () => apiRequest<SecurityAssessment[]>(`/security?project_id=${activeProjectId}`),
    enabled: !!activeProjectId,
  });

  const scanMut = useMutation({
    mutationFn: () =>
      apiRequest<SecurityAssessment>('/security/scan', {
        method: 'POST',
        body: JSON.stringify({ project_id: activeProjectId, run_local_bandit: runBandit }),
      }),
    onSuccess: () => {
      setErr(null);
      void refetch();
    },
    onError: (e) => setErr(e instanceof Error ? e.message : 'Security assessment failed'),
  });

  const statusMut = useMutation({
    mutationFn: ({ id, remediation_status }: { id: string; remediation_status: SecurityFinding['remediation_status'] }) =>
      apiRequest(`/security/findings/${id}`, {
        method: 'PATCH',
        body: JSON.stringify({ remediation_status }),
      }),
    onSuccess: () => void refetch(),
  });

  if (!activeProjectId) {
    return <EmptyState icon={ShieldAlert} title="No Active Capstone Selected" description="Select a project to run cybersecurity threat modeling and static analysis." />;
  }

  const latest = assessments[0];

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold">Cybersecurity Assessment Engine</h1>
          <p className="text-sm text-[#C0C0C0]">Assets → Threats → Vulnerabilities → Risk → Controls → Recommendations with honest scanner execution reporting.</p>
        </div>
        <div className="flex items-center gap-3">
          <label className="flex items-center gap-2 text-xs text-[#C0C0C0] cursor-pointer">
            <input type="checkbox" checked={runBandit} onChange={(e) => setRunBandit(e.target.checked)} className="accent-[#E10600]" />
            Execute local Bandit
          </label>
          <Button onClick={() => scanMut.mutate()} loading={scanMut.isPending}>
            <ShieldCheck className="h-4 w-4" /> Run Security Scan
          </Button>
        </div>
      </div>

      <ErrorBanner message={err} />

      {isLoading ? (
        <LoadingSkeleton rows={4} />
      ) : !latest ? (
        <EmptyState icon={ShieldAlert} title="No Security Assessments Yet" description="Run a security assessment above to inspect threats, Bandit results, and remediation status." />
      ) : (
        <div className="space-y-5">
          <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
            <Card>
              <p className="text-xs uppercase text-[#C0C0C0]">Security Posture Score</p>
              <p className="text-3xl font-bold mt-1">{latest.score} / 100</p>
            </Card>
            <Card>
              <p className="text-xs uppercase text-[#C0C0C0]">Overall Risk Level</p>
              <div className="mt-2">
                <Badge variant={latest.overall_risk_level === 'HIGH' ? 'red' : latest.overall_risk_level === 'MEDIUM' ? 'warning' : 'success'}>
                  {latest.overall_risk_level}
                </Badge>
              </div>
            </Card>
            <Card>
              <p className="text-xs uppercase text-[#C0C0C0]">Tools Executed</p>
              <div className="mt-2 flex flex-wrap gap-1.5">
                {latest.tools_executed.map((t) => <Badge key={t} variant="success">{t}</Badge>)}
              </div>
            </Card>
          </div>

          <Card className="space-y-2">
            <p className="text-sm text-[#F5F5F5]">{latest.summary}</p>
            <div className="flex flex-wrap gap-2 pt-1 text-xs text-[#C0C0C0]">
              <span>Unexecuted tools:</span>
              {latest.tools_unavailable.map((tu: { tool?: string; reason?: string } | string, idx) => (
                <Badge key={idx} variant="neutral">
                  {typeof tu === 'string' ? tu : `${tu.tool}: ${tu.reason}`}
                </Badge>
              ))}
            </div>
          </Card>

          <Card className="space-y-3">
            <h2 className="text-base font-semibold">Security Findings & Remediation ({latest.findings.length})</h2>
            <div className="space-y-3">
              {latest.findings.map((f) => (
                <div key={f.id} className="rounded border border-[#555555] bg-[#333333] p-4 space-y-2">
                  <div className="flex flex-wrap items-start justify-between gap-2">
                    <div className="space-y-1">
                      <div className="flex flex-wrap items-center gap-2">
                        <Badge variant={f.severity === 'CRITICAL' || f.severity === 'HIGH' ? 'red' : f.severity === 'MEDIUM' ? 'warning' : 'silver'}>
                          {f.severity}
                        </Badge>
                        <Badge variant="neutral">{f.category}</Badge>
                        <Badge variant="neutral">{f.source_tool}</Badge>
                      </div>
                      <h3 className="text-sm font-semibold">{f.issue}</h3>
                    </div>
                    <select
                      value={f.remediation_status}
                      onChange={(e) => statusMut.mutate({ id: f.id, remediation_status: e.target.value as SecurityFinding['remediation_status'] })}
                      className="rounded border border-[#555555] bg-[#2A2A2A] px-2.5 py-1 text-xs text-[#F5F5F5]"
                    >
                      <option value="OPEN">OPEN</option>
                      <option value="IN_PROGRESS">IN_PROGRESS</option>
                      <option value="REMEDIATED">REMEDIATED</option>
                      <option value="ACCEPTED">ACCEPTED</option>
                    </select>
                  </div>
                  <p className="text-xs text-[#C0C0C0]"><strong className="text-[#F5F5F5]">Affected:</strong> {f.affected_component} · <strong className="text-[#F5F5F5]">Evidence:</strong> {f.evidence}</p>
                  <p className="text-xs text-[#3DBB78]"><strong>Recommendation:</strong> {f.recommendation}</p>
                </div>
              ))}
            </div>
          </Card>
        </div>
      )}
    </div>
  );
}
