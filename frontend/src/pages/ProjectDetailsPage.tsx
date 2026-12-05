import { Link, useParams } from 'react-router-dom';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { CheckCircle2, Layers, ShieldAlert } from 'lucide-react';
import { apiRequest } from '@/api/client';
import { useAuth } from '@/context/AuthContext';
import type { Project, ProjectEvaluation } from '@/types';
import { Badge, Button, Card, LoadingSkeleton, SuccessBanner } from '@/components/ui/primitives';
import { useState } from 'react';

export function ProjectDetailsPage() {
  const { projectId } = useParams<{ projectId: string }>();
  const { setActiveProjectId } = useAuth();
  const queryClient = useQueryClient();
  const [notice, setNotice] = useState<string | null>(null);

  const { data: project, isLoading } = useQuery({
    queryKey: ['project', projectId],
    queryFn: () => apiRequest<Project>(`/projects/${projectId}`),
    enabled: !!projectId,
  });

  const { data: evaluations = [] } = useQuery({
    queryKey: ['project-evaluations', projectId],
    queryFn: () => apiRequest<ProjectEvaluation[]>(`/projects/${projectId}/evaluations`),
    enabled: !!projectId,
  });

  const selectMutation = useMutation({
    mutationFn: () => apiRequest<Project>(`/projects/${projectId}/select`, { method: 'POST' }),
    onSuccess: (p) => {
      setActiveProjectId(p.id);
      void queryClient.invalidateQueries({ queryKey: ['project', projectId] });
      setNotice('Project set as active capstone.');
    },
  });

  const completeMutation = useMutation({
    mutationFn: () => apiRequest<Project>(`/projects/${projectId}/complete`, { method: 'POST' }),
    onSuccess: () => {
      void queryClient.invalidateQueries({ queryKey: ['project', projectId] });
      setNotice('Project marked as COMPLETED.');
    },
  });

  if (isLoading) return <LoadingSkeleton rows={4} />;
  if (!project) return <Card>Project not found.</Card>;

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-start justify-between gap-4">
        <div className="space-y-1">
          <div className="flex flex-wrap items-center gap-2">
            <Badge variant="red">{project.status}</Badge>
            <Badge variant="silver">{project.domain}</Badge>
            <Badge variant="neutral">{project.difficulty}</Badge>
            <Badge variant="neutral">{project.estimated_duration_weeks} weeks</Badge>
          </div>
          <h1 className="text-2xl font-bold">{project.title}</h1>
        </div>
        <div className="flex flex-wrap gap-2">
          {!project.is_selected && (
            <Button onClick={() => selectMutation.mutate()} loading={selectMutation.isPending}>
              Select as Active Capstone
            </Button>
          )}
          {project.status !== 'COMPLETED' && (
            <Button variant="secondary" onClick={() => completeMutation.mutate()} loading={completeMutation.isPending}>
              <CheckCircle2 className="h-4 w-4" /> Mark Completed
            </Button>
          )}
        </div>
      </div>

      <SuccessBanner message={notice} />

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-5">
        <Card className="space-y-3">
          <h2 className="text-base font-semibold">Problem Statement</h2>
          <p className="text-sm text-[#C0C0C0]">{project.problem_statement}</p>
          <h2 className="text-base font-semibold pt-2">Proposed Solution</h2>
          <p className="text-sm text-[#C0C0C0]">{project.proposed_solution}</p>
        </Card>

        <Card className="space-y-3">
          <h2 className="text-base font-semibold">Specifications & Stack</h2>
          <p className="text-sm text-[#C0C0C0]"><strong className="text-[#F5F5F5]">Target Users:</strong> {project.target_users}</p>
          <p className="text-sm text-[#C0C0C0]"><strong className="text-[#F5F5F5]">Research Direction:</strong> {project.research_direction || '—'}</p>
          <p className="text-sm text-[#C0C0C0]"><strong className="text-[#F5F5F5]">Expected Outcome:</strong> {project.expected_outcome || '—'}</p>
          <div className="flex flex-wrap gap-1.5 pt-2">
            {project.technology_stack.map((t) => <Badge key={t} variant="silver">{t}</Badge>)}
          </div>
          <div className="flex flex-wrap gap-2 pt-3 border-t border-[#555555]">
            <Link to="/architecture"><Button size="sm" variant="secondary"><Layers className="h-3.5 w-3.5" /> Architecture</Button></Link>
            <Link to="/security"><Button size="sm" variant="secondary"><ShieldAlert className="h-3.5 w-3.5" /> Security</Button></Link>
          </div>
        </Card>
      </div>

      {evaluations.length > 0 && (
        <Card className="space-y-3">
          <h2 className="text-base font-semibold">Evaluation History ({evaluations.length})</h2>
          {evaluations.map((ev) => (
            <div key={ev.id} className="rounded border border-[#555555] bg-[#333333] p-3 flex items-center justify-between">
              <div>
                <p className="text-sm font-semibold">Score: <span className="text-[#E10600]">{ev.overall_score}/100</span></p>
                <p className="text-xs text-[#C0C0C0]">Method: {ev.scoring_method} · Confidence: {Math.round(ev.confidence * 100)}%</p>
              </div>
              <Badge variant="warning">Heuristic Rubric</Badge>
            </div>
          ))}
        </Card>
      )}
    </div>
  );
}
