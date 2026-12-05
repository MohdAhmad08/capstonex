import { useState } from 'react';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { Check, GitPullRequestDraft, Map, RefreshCw } from 'lucide-react';
import { apiRequest } from '@/api/client';
import { useAuth } from '@/context/AuthContext';
import type { Roadmap } from '@/types';
import { Badge, Button, Card, EmptyState, ErrorBanner, LoadingSkeleton, SuccessBanner } from '@/components/ui/primitives';

export function RoadmapPage() {
  const { activeProjectId } = useAuth();
  const queryClient = useQueryClient();
  const [msg, setMsg] = useState<string | null>(null);
  const [err, setErr] = useState<string | null>(null);

  const { data: roadmaps = [], isLoading } = useQuery({
    queryKey: ['roadmaps', activeProjectId],
    queryFn: () => apiRequest<Roadmap[]>(`/projects/${activeProjectId}/roadmaps`),
    enabled: !!activeProjectId,
  });

  const generateMutation = useMutation({
    mutationFn: () => apiRequest<Roadmap>(`/projects/roadmap?project_id=${activeProjectId}`, { method: 'POST' }),
    onSuccess: () => {
      void queryClient.invalidateQueries({ queryKey: ['roadmaps', activeProjectId] });
      setMsg('Generated baseline development roadmap.');
      setErr(null);
    },
    onError: (e) => setErr(e instanceof Error ? e.message : 'Failed to generate roadmap'),
  });

  const adaptMutation = useMutation({
    mutationFn: () => apiRequest<Roadmap>(`/projects/${activeProjectId}/roadmap/adapt`, { method: 'POST' }),
    onSuccess: () => {
      void queryClient.invalidateQueries({ queryKey: ['roadmaps', activeProjectId] });
      setMsg('Proposed Adaptive Roadmap created. Original roadmap remains untouched until you approve.');
      setErr(null);
    },
    onError: (e) => setErr(e instanceof Error ? e.message : 'Failed to adapt roadmap'),
  });

  const approveMutation = useMutation({
    mutationFn: (roadmapId: string) =>
      apiRequest<Roadmap>(`/projects/${activeProjectId}/roadmap/${roadmapId}/approve`, { method: 'POST' }),
    onSuccess: () => {
      void queryClient.invalidateQueries({ queryKey: ['roadmaps', activeProjectId] });
      setMsg('Recommended roadmap approved and promoted to Active.');
      setErr(null);
    },
  });

  const toggleTaskDone = useMutation({
    mutationFn: ({ taskId, status }: { taskId: string; status: string }) =>
      apiRequest(`/projects/roadmap/tasks/${taskId}`, {
        method: 'PATCH',
        body: JSON.stringify({ status }),
      }),
    onSuccess: () => void queryClient.invalidateQueries({ queryKey: ['roadmaps', activeProjectId] }),
  });

  if (!activeProjectId) {
    return <EmptyState icon={Map} title="No Active Capstone Selected" description="Select a project to generate and manage its dependency-aware roadmap." />;
  }

  const original = roadmaps.find((r) => r.roadmap_type === 'ORIGINAL');
  const active = roadmaps.find((r) => r.is_active) || original;
  const recommended = [...roadmaps].reverse().find((r) => r.roadmap_type === 'RECOMMENDED' && !r.is_approved);

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold">Development & Adaptive Roadmap</h1>
          <p className="text-sm text-[#C0C0C0]">Dependency-aware weekly milestones. Adaptive schedule proposals always require explicit approval.</p>
        </div>
        <div className="flex flex-wrap gap-2">
          {active && (
            <Button variant="secondary" onClick={() => adaptMutation.mutate()} loading={adaptMutation.isPending}>
              <GitPullRequestDraft className="h-4 w-4" /> Propose Adaptive Schedule
            </Button>
          )}
          <Button onClick={() => generateMutation.mutate()} loading={generateMutation.isPending}>
            <RefreshCw className="h-4 w-4" /> Generate Roadmap
          </Button>
        </div>
      </div>

      <ErrorBanner message={err} />
      <SuccessBanner message={msg} />

      {recommended && (
        <Card elevated className="border-[#F0B429] space-y-3">
          <div className="flex flex-wrap items-center justify-between gap-3">
            <div>
              <Badge variant="warning">Pending Approval — Recommended Roadmap</Badge>
              <h2 className="text-base font-semibold mt-1">{recommended.name} ({recommended.total_weeks} weeks)</h2>
              <p className="text-xs text-[#C0C0C0] mt-0.5">{recommended.adaptation_reason}</p>
            </div>
            <Button onClick={() => approveMutation.mutate(recommended.id)} loading={approveMutation.isPending}>
              <Check className="h-4 w-4" /> Approve & Activate Proposal
            </Button>
          </div>
          <div className="grid grid-cols-1 md:grid-cols-2 gap-2 text-xs">
            {recommended.roadmap_tasks.map((t) => (
              <div key={t.id} className="rounded border border-[#555555] bg-[#2A2A2A] p-2.5 flex justify-between">
                <span><strong>W{t.week_number}:</strong> {t.title}</span>
                <Badge variant={t.status === 'DONE' ? 'success' : 'silver'}>{t.status}</Badge>
              </div>
            ))}
          </div>
        </Card>
      )}

      {isLoading ? (
        <LoadingSkeleton rows={4} />
      ) : !active ? (
        <EmptyState icon={Map} title="No Roadmap Generated" description="Click 'Generate Roadmap' to create week-by-week tasks, dependencies, and deliverables." />
      ) : (
        <div className="space-y-4">
          <div className="flex flex-wrap items-center gap-3">
            <Badge variant="red">{active.roadmap_type} ACTIVE</Badge>
            <span className="text-sm font-medium">{active.name} · {active.total_weeks} Weeks</span>
            {original && original.id !== active.id && (
              <Badge variant="silver">Original Baseline Preserved ({original.total_weeks}w)</Badge>
            )}
          </div>

          <div className="space-y-3">
            {active.roadmap_tasks
              .slice()
              .sort((a, b) => a.week_number - b.week_number)
              .map((task) => (
                <Card key={task.id} className="space-y-2">
                  <div className="flex flex-wrap items-start justify-between gap-3">
                    <div className="space-y-1">
                      <div className="flex flex-wrap items-center gap-2">
                        <Badge variant="red">Week {task.week_number}</Badge>
                        <Badge variant="silver">{task.milestone_title}</Badge>
                        <Badge variant={task.priority === 'CRITICAL' ? 'red' : 'neutral'}>{task.priority}</Badge>
                      </div>
                      <h3 className="text-base font-semibold">{task.title}</h3>
                      {task.description && <p className="text-sm text-[#C0C0C0]">{task.description}</p>}
                    </div>
                    <div className="flex items-center gap-2">
                      <select
                        value={task.status}
                        onChange={(e) => toggleTaskDone.mutate({ taskId: task.id, status: e.target.value })}
                        className="rounded border border-[#555555] bg-[#2A2A2A] px-2.5 py-1 text-xs text-[#F5F5F5]"
                      >
                        <option value="PLANNED">PLANNED</option>
                        <option value="IN_PROGRESS">IN_PROGRESS</option>
                        <option value="DONE">DONE</option>
                      </select>
                    </div>
                  </div>
                  <div className="flex flex-wrap gap-4 text-xs text-[#C0C0C0] pt-1 border-t border-[#555555]/50">
                    <span>Role: <strong className="text-[#F5F5F5]">{task.responsible_role}</strong></span>
                    <span>Effort: <strong className="text-[#F5F5F5]">{task.estimated_hours}h</strong></span>
                    <span>Deliverables: <strong className="text-[#F5F5F5]">{task.deliverables.join(', ') || '—'}</strong></span>
                    {task.dependencies.length > 0 && (
                      <span>Depends on: <strong className="text-[#F5F5F5]">{task.dependencies.join('; ')}</strong></span>
                    )}
                  </div>
                </Card>
              ))}
          </div>
        </div>
      )}
    </div>
  );
}
