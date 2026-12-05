import { useState } from 'react';
import { Link } from 'react-router-dom';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { Check, Compass, Plus, Sparkles, Star } from 'lucide-react';
import { apiRequest } from '@/api/client';
import { useAuth } from '@/context/AuthContext';
import type { Project, ProjectEvaluation } from '@/types';
import {
  Badge,
  Button,
  Card,
  EmptyState,
  ErrorBanner,
  Input,
  LoadingSkeleton,
  Modal,
  Select,
  SuccessBanner,
  Textarea,
} from '@/components/ui/primitives';

export function DiscoveryPage() {
  const { setActiveProjectId } = useAuth();
  const queryClient = useQueryClient();

  const [genForm, setGenForm] = useState({
    skills: 'Python, React, FastAPI, PostgreSQL',
    interests: 'AI Engineering, Security, Developer Productivity',
    domain: 'AI & Software Engineering',
    difficulty: 'Intermediate',
    duration_weeks: 16,
    team_size: 4,
    budget: 'Free / Open Source',
    resources: 'Local Compute, GitHub Actions',
    research_goals: 'Empirical system evaluation and reproducibility',
    count: 3,
  });

  const [manualOpen, setManualOpen] = useState(false);
  const [manualForm, setManualForm] = useState({
    title: '',
    domain: 'AI & Software Engineering',
    target_users: 'Engineering teams',
    problem_statement: '',
    proposed_solution: '',
    technology_stack: 'Python, React, PostgreSQL',
    required_skills: 'Python, React',
    difficulty: 'Intermediate',
    estimated_duration_weeks: 16,
  });

  const [banner, setBanner] = useState<string | null>(null);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);
  const [evalMap, setEvalMap] = useState<Record<string, ProjectEvaluation>>({});

  const { data: projects = [], isLoading } = useQuery({
    queryKey: ['projects'],
    queryFn: () => apiRequest<Project[]>('/projects'),
  });

  const generateMutation = useMutation({
    mutationFn: () =>
      apiRequest<{ projects: Project[]; generation_mode: string; provider_note?: string | null }>('/projects/generate', {
        method: 'POST',
        body: JSON.stringify({
          skills: genForm.skills.split(',').map((s) => s.trim()).filter(Boolean),
          interests: genForm.interests.split(',').map((s) => s.trim()).filter(Boolean),
          domain: genForm.domain,
          difficulty: genForm.difficulty,
          duration_weeks: Number(genForm.duration_weeks),
          team_size: Number(genForm.team_size),
          budget: genForm.budget,
          resources: genForm.resources.split(',').map((s) => s.trim()).filter(Boolean),
          research_goals: genForm.research_goals,
          count: Number(genForm.count),
        }),
      }),
    onSuccess: (res) => {
      void queryClient.invalidateQueries({ queryKey: ['projects'] });
      const modeLabel = res.generation_mode.startsWith('llm:')
        ? `Live LLM (${res.generation_mode})`
        : `Structured Heuristic Synthesis (${res.generation_mode})`;
      setBanner(`Generated ${res.projects.length} capstone candidates via ${modeLabel}.`);
      setErrorMsg(res.provider_note || null);
    },
    onError: (err) => setErrorMsg(err instanceof Error ? err.message : 'Generation failed'),
  });

  const createManualMutation = useMutation({
    mutationFn: () =>
      apiRequest<Project>('/projects', {
        method: 'POST',
        body: JSON.stringify({
          title: manualForm.title,
          domain: manualForm.domain,
          target_users: manualForm.target_users,
          problem_statement: manualForm.problem_statement,
          proposed_solution: manualForm.proposed_solution,
          technology_stack: manualForm.technology_stack.split(',').map((s) => s.trim()).filter(Boolean),
          required_skills: manualForm.required_skills.split(',').map((s) => s.trim()).filter(Boolean),
          difficulty: manualForm.difficulty,
          estimated_duration_weeks: Number(manualForm.estimated_duration_weeks),
        }),
      }),
    onSuccess: (proj) => {
      void queryClient.invalidateQueries({ queryKey: ['projects'] });
      setManualOpen(false);
      setActiveProjectId(proj.id);
      setBanner(`Created project '${proj.title}'.`);
    },
    onError: (err) => setErrorMsg(err instanceof Error ? err.message : 'Failed to create project'),
  });

  const evaluateMutation = useMutation({
    mutationFn: (projectId: string) =>
      apiRequest<ProjectEvaluation>('/projects/evaluate', {
        method: 'POST',
        body: JSON.stringify({ project_id: projectId }),
      }),
    onSuccess: (ev) => {
      setEvalMap((prev) => ({ ...prev, [ev.project_id]: ev }));
    },
  });

  const selectMutation = useMutation({
    mutationFn: (projectId: string) =>
      apiRequest<Project>(`/projects/${projectId}/select`, { method: 'POST' }),
    onSuccess: (proj) => {
      setActiveProjectId(proj.id);
      void queryClient.invalidateQueries({ queryKey: ['projects'] });
      setBanner(`Selected '${proj.title}' as your active capstone project.`);
    },
  });

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold">AI Project Discovery Engine</h1>
          <p className="text-sm text-[#C0C0C0]">Generate personalized capstone candidates or define a custom proposal, then evaluate and select.</p>
        </div>
        <Button variant="secondary" onClick={() => setManualOpen(true)}>
          <Plus className="h-4 w-4" /> Create Custom Project
        </Button>
      </div>

      <ErrorBanner message={errorMsg} />
      <SuccessBanner message={banner} />

      <Card className="space-y-4">
        <div className="flex items-center justify-between border-b border-[#555555] pb-2">
          <h2 className="text-base font-semibold flex items-center gap-2">
            <Sparkles className="h-4 w-4 text-[#E10600]" /> Discovery Parameters
          </h2>
          <Badge variant="silver">Validated Structured JSON</Badge>
        </div>
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
          <Input label="Skills (comma-separated)" value={genForm.skills} onChange={(e) => setGenForm({ ...genForm, skills: e.target.value })} />
          <Input label="Interests" value={genForm.interests} onChange={(e) => setGenForm({ ...genForm, interests: e.target.value })} />
          <Input label="Target Domain" value={genForm.domain} onChange={(e) => setGenForm({ ...genForm, domain: e.target.value })} />
          <Select label="Difficulty" value={genForm.difficulty} onChange={(e) => setGenForm({ ...genForm, difficulty: e.target.value })}>
            <option value="Beginner">Beginner</option>
            <option value="Intermediate">Intermediate</option>
            <option value="Advanced">Advanced</option>
          </Select>
          <Input label="Duration (Weeks)" type="number" min={4} max={52} value={genForm.duration_weeks} onChange={(e) => setGenForm({ ...genForm, duration_weeks: Number(e.target.value) })} />
          <Input label="Team Size" type="number" min={1} max={10} value={genForm.team_size} onChange={(e) => setGenForm({ ...genForm, team_size: Number(e.target.value) })} />
          <Input label="Budget" value={genForm.budget} onChange={(e) => setGenForm({ ...genForm, budget: e.target.value })} />
          <Input label="Available Resources" value={genForm.resources} onChange={(e) => setGenForm({ ...genForm, resources: e.target.value })} />
          <Select label="Candidates Count" value={genForm.count} onChange={(e) => setGenForm({ ...genForm, count: Number(e.target.value) })}>
            <option value={2}>2 Candidates</option>
            <option value={3}>3 Candidates</option>
            <option value={4}>4 Candidates</option>
            <option value={5}>5 Candidates</option>
          </Select>
        </div>
        <Input label="Research Goals" value={genForm.research_goals} onChange={(e) => setGenForm({ ...genForm, research_goals: e.target.value })} />
        <Button onClick={() => generateMutation.mutate()} loading={generateMutation.isPending}>
          <Compass className="h-4 w-4" /> Generate Personalized Capstone Ideas
        </Button>
      </Card>

      <div className="space-y-4">
        <div className="flex items-center justify-between">
          <h2 className="text-lg font-semibold">Project Candidates & Active Capstones ({projects.length})</h2>
          {projects.length >= 2 && (
            <Link to="/comparison">
              <Button variant="secondary" size="sm">Compare Candidates →</Button>
            </Link>
          )}
        </div>

        {isLoading ? (
          <LoadingSkeleton rows={3} />
        ) : projects.length === 0 ? (
          <EmptyState
            icon={Compass}
            title="No Capstone Projects Yet"
            description="Run the AI Project Discovery generator above or create a custom proposal to start your capstone lifecycle."
          />
        ) : (
          <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
            {projects.map((p) => {
              const ev = evalMap[p.id];
              return (
                <Card key={p.id} className={p.is_selected ? 'border-[#E10600]' : ''}>
                  <div className="flex items-start justify-between gap-3">
                    <div className="space-y-1">
                      <div className="flex flex-wrap items-center gap-2">
                        <Link to={`/projects/${p.id}`} className="text-base font-semibold text-[#F5F5F5] hover:text-[#E10600]">
                          {p.title}
                        </Link>
                        {p.is_selected && <Badge variant="red"><Star className="h-3 w-3" /> Selected</Badge>}
                      </div>
                      <p className="text-xs text-[#C0C0C0]">
                        {p.domain} · {p.difficulty} · {p.estimated_duration_weeks} weeks ·{' '}
                        <span className="font-mono text-[11px]">{p.generation_mode}</span>
                      </p>
                    </div>
                    <Badge variant={p.status === 'ACTIVE' ? 'success' : 'neutral'}>{p.status}</Badge>
                  </div>

                  <p className="mt-3 text-sm text-[#C0C0C0] line-clamp-3">{p.problem_statement}</p>

                  <div className="mt-3 flex flex-wrap gap-1.5">
                    {(p.technology_stack || []).slice(0, 6).map((tech) => (
                      <Badge key={tech} variant="silver">{tech}</Badge>
                    ))}
                  </div>

                  {ev && (
                    <div className="mt-3 rounded border border-[#555555] bg-[#2A2A2A] p-3 text-xs space-y-1">
                      <div className="flex justify-between font-semibold">
                        <span>Heuristic Score: <span className="text-[#E10600]">{ev.overall_score}/100</span></span>
                        <span className="text-[#C0C0C0]">Confidence: {Math.round(ev.confidence * 100)}%</span>
                      </div>
                      <p className="text-[#C0C0C0]">{ev.limitations[0]}</p>
                    </div>
                  )}

                  <div className="mt-4 flex flex-wrap items-center gap-2 pt-3 border-t border-[#555555]">
                    <Button
                      size="sm"
                      variant={p.is_selected ? 'secondary' : 'primary'}
                      onClick={() => selectMutation.mutate(p.id)}
                      loading={selectMutation.isPending}
                    >
                      <Check className="h-3.5 w-3.5" /> {p.is_selected ? 'Active Capstone' : 'Select Project'}
                    </Button>
                    <Button
                      size="sm"
                      variant="secondary"
                      onClick={() => evaluateMutation.mutate(p.id)}
                      loading={evaluateMutation.isPending}
                    >
                      Evaluate
                    </Button>
                    <Link to={`/projects/${p.id}`}>
                      <Button size="sm" variant="outline">Details</Button>
                    </Link>
                  </div>
                </Card>
              );
            })}
          </div>
        )}
      </div>

      <Modal open={manualOpen} title="Create Custom Capstone Project" onClose={() => setManualOpen(false)}>
        <form
          onSubmit={(e) => {
            e.preventDefault();
            createManualMutation.mutate();
          }}
          className="space-y-3"
        >
          <Input label="Project Title" required value={manualForm.title} onChange={(e) => setManualForm({ ...manualForm, title: e.target.value })} />
          <div className="grid grid-cols-2 gap-3">
            <Input label="Domain" required value={manualForm.domain} onChange={(e) => setManualForm({ ...manualForm, domain: e.target.value })} />
            <Input label="Target Users" required value={manualForm.target_users} onChange={(e) => setManualForm({ ...manualForm, target_users: e.target.value })} />
          </div>
          <Textarea label="Problem Statement" rows={2} required value={manualForm.problem_statement} onChange={(e) => setManualForm({ ...manualForm, problem_statement: e.target.value })} />
          <Textarea label="Proposed Solution" rows={2} required value={manualForm.proposed_solution} onChange={(e) => setManualForm({ ...manualForm, proposed_solution: e.target.value })} />
          <Input label="Technology Stack (comma-separated)" value={manualForm.technology_stack} onChange={(e) => setManualForm({ ...manualForm, technology_stack: e.target.value })} />
          <div className="flex justify-end gap-2 pt-2">
            <Button type="button" variant="secondary" onClick={() => setManualOpen(false)}>Cancel</Button>
            <Button type="submit" loading={createManualMutation.isPending}>Create Project</Button>
          </div>
        </form>
      </Modal>
    </div>
  );
}
