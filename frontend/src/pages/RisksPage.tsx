import { useState } from 'react';
import { useMutation, useQuery } from '@tanstack/react-query';
import { Activity, AlertTriangle, RefreshCw } from 'lucide-react';
import { apiRequest } from '@/api/client';
import { useAuth } from '@/context/AuthContext';
import type { RiskAssessment } from '@/types';
import { Badge, Button, Card, EmptyState, ErrorBanner, LoadingSkeleton } from '@/components/ui/primitives';

export function RisksPage() {
  const { activeProjectId } = useAuth();
  const [err, setErr] = useState<string | null>(null);

  const { data: assessments = [], isLoading, refetch } = useQuery({
    queryKey: ['risks', activeProjectId],
    queryFn: () => apiRequest<RiskAssessment[]>(`/risks?project_id=${activeProjectId}`),
    enabled: !!activeProjectId,
  });

  const analyzeMut = useMutation({
    mutationFn: () => apiRequest<RiskAssessment>(`/risks/analyze?project_id=${activeProjectId}`, { method: 'POST' }),
    onSuccess: () => {
      setErr(null);
      void refetch();
    },
    onError: (e) => setErr(e instanceof Error ? e.message : 'Risk analysis failed'),
  });

  if (!activeProjectId) {
    return <EmptyState icon={Activity} title="No Active Capstone Selected" description="Select a project to analyze schedule, technical, team, and integration risks." />;
  }

  const latest = assessments[0];

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold">AI Project Risk Engine</h1>
          <p className="text-sm text-[#C0C0C0]">Transparent rule-based risk analysis across tasks, milestones, feedback, GitHub, and security posture.</p>
        </div>
        <Button onClick={() => analyzeMut.mutate()} loading={analyzeMut.isPending}>
          <RefreshCw className="h-4 w-4" /> Analyze Risks
        </Button>
      </div>

      <ErrorBanner message={err} />

      {isLoading ? (
        <LoadingSkeleton rows={3} />
      ) : !latest ? (
        <EmptyState icon={Activity} title="No Risk Analysis Run Yet" description="Click 'Analyze Risks' to evaluate live workspace telemetry." />
      ) : (
        <div className="space-y-5">
          <div className="rounded-md border border-[#F0B429]/50 bg-[#F0B429]/10 p-3 text-xs text-[#F5F5F5] flex items-start gap-2">
            <AlertTriangle className="h-4 w-4 text-[#F0B429] shrink-0 mt-0.5" />
            <span>{latest.disclaimer} (Method: <code className="font-mono">{latest.analysis_method}</code>)</span>
          </div>

          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
            <Card>
              <p className="text-xs uppercase text-[#C0C0C0]">Overall Risk Score</p>
              <p className="text-3xl font-bold mt-1">{latest.overall_risk_score} / 100</p>
            </Card>
            <Card>
              <p className="text-xs uppercase text-[#C0C0C0]">Risk Level</p>
              <div className="mt-2">
                <Badge variant={latest.risk_level === 'HIGH' ? 'red' : latest.risk_level === 'MEDIUM' ? 'warning' : 'success'}>
                  {latest.risk_level}
                </Badge>
              </div>
            </Card>
            <Card>
              <p className="text-xs uppercase text-[#C0C0C0]">Overdue Tasks / Delayed Milestones</p>
              <p className="text-2xl font-bold mt-1">
                {latest.metrics_snapshot.overdue_tasks ?? 0} / {latest.metrics_snapshot.delayed_milestones ?? 0}
              </p>
            </Card>
            <Card>
              <p className="text-xs uppercase text-[#C0C0C0]">Task Completion Rate</p>
              <p className="text-2xl font-bold mt-1">{latest.metrics_snapshot.completion_rate_pct ?? 0}%</p>
            </Card>
          </div>

          <div className="grid grid-cols-1 lg:grid-cols-2 gap-5">
            <Card className="space-y-3">
              <h2 className="text-base font-semibold">Identified Risk Signals</h2>
              <div className="space-y-2.5">
                {latest.risk_items.map((item: Record<string, string | number>, idx: number) => (
                  <div key={idx} className="rounded border border-[#555555] bg-[#333333] p-3 space-y-1">
                    <div className="flex items-center justify-between">
                      <span className="text-xs font-semibold uppercase text-[#C0C0C0]">{item.category}</span>
                      <Badge variant={item.severity === 'HIGH' ? 'red' : item.severity === 'MEDIUM' ? 'warning' : 'success'}>
                        {item.severity}
                      </Badge>
                    </div>
                    <p className="text-sm font-medium">{item.title || item.signal}</p>
                    <p className="text-xs text-[#C0C0C0]">{item.evidence || item.mitigation}</p>
                  </div>
                ))}
              </div>
            </Card>

            <Card className="space-y-3">
              <h2 className="text-base font-semibold">Recommended Mitigations</h2>
              <ul className="list-disc pl-5 space-y-2 text-sm text-[#C0C0C0]">
                {latest.recommendations.map((rec, i) => <li key={i}>{rec}</li>)}
              </ul>
            </Card>
          </div>
        </div>
      )}
    </div>
  );
}
