import { useState } from 'react';
import { useMutation, useQuery } from '@tanstack/react-query';
import {
  Bar,
  BarChart,
  CartesianGrid,
  Legend,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts';
import { Scale } from 'lucide-react';
import { apiRequest } from '@/api/client';
import type { Project, ProjectComparison } from '@/types';
import { Badge, Button, Card, EmptyState, ErrorBanner, Input, LoadingSkeleton } from '@/components/ui/primitives';

const SERIES_COLORS = ['#E10600', '#C0C0C0', '#3DBB78', '#F0B429', '#F5F5F5'];

export function ComparisonPage() {
  const { data: projects = [], isLoading } = useQuery({
    queryKey: ['projects'],
    queryFn: () => apiRequest<Project[]>('/projects'),
  });
  const [selectedIds, setSelectedIds] = useState<string[]>([]);
  const [title, setTitle] = useState('Capstone Candidate Comparison');
  const [errorMsg, setErrorMsg] = useState<string | null>(null);
  const [comparison, setComparison] = useState<ProjectComparison | null>(null);

  const toggleProject = (id: string) => {
    setSelectedIds((prev) =>
      prev.includes(id) ? prev.filter((p) => p !== id) : prev.length < 5 ? [...prev, id] : prev,
    );
  };

  const compareMutation = useMutation({
    mutationFn: () =>
      apiRequest<ProjectComparison>('/projects/compare', {
        method: 'POST',
        body: JSON.stringify({ project_ids: selectedIds, title }),
      }),
    onSuccess: (res) => {
      setComparison(res);
      setErrorMsg(null);
    },
    onError: (err) => setErrorMsg(err instanceof Error ? err.message : 'Comparison failed'),
  });

  if (isLoading) return <LoadingSkeleton rows={3} />;

  const entries = comparison ? Object.values(comparison.comparison_matrix) : [];
  const criteriaKeys = entries[0] ? Object.keys(entries[0].criterion_scores) : [];
  const chartData = criteriaKeys.map((criterion) => {
    const row: Record<string, string | number> = { criterion: criterion.replace(/_/g, ' ') };
    entries.forEach((entry, idx) => {
      row[`P${idx + 1}: ${entry.title.slice(0, 18)}`] = entry.criterion_scores[criterion] ?? 0;
    });
    return row;
  });

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold">Project Comparison Engine</h1>
        <p className="text-sm text-[#C0C0C0]">Select 2 to 5 capstone candidates for side-by-side multi-criteria heuristic evaluation.</p>
      </div>

      <ErrorBanner message={errorMsg} />

      {projects.length < 2 ? (
        <EmptyState
          icon={Scale}
          title="Need at Least 2 Projects"
          description="Generate or create at least two project candidates in Project Discovery before running a comparison."
        />
      ) : (
        <Card className="space-y-4">
          <div className="flex flex-wrap items-end justify-between gap-4">
            <div className="w-full max-w-sm">
              <Input label="Comparison Title" value={title} onChange={(e) => setTitle(e.target.value)} />
            </div>
            <Button
              disabled={selectedIds.length < 2}
              loading={compareMutation.isPending}
              onClick={() => compareMutation.mutate()}
            >
              <Scale className="h-4 w-4" /> Compare Selected ({selectedIds.length}/5)
            </Button>
          </div>
          <div className="grid grid-cols-1 md:grid-cols-2 gap-2.5">
            {projects.map((p) => {
              const checked = selectedIds.includes(p.id);
              return (
                <button
                  key={p.id}
                  type="button"
                  onClick={() => toggleProject(p.id)}
                  className={`flex items-center justify-between rounded-md border p-3 text-left transition-colors ${
                    checked ? 'border-[#E10600] bg-[#E10600]/10' : 'border-[#555555] bg-[#333333] hover:border-[#C0C0C0]'
                  }`}
                >
                  <div>
                    <p className="text-sm font-medium text-[#F5F5F5]">{p.title}</p>
                    <p className="text-xs text-[#C0C0C0]">{p.domain} · {p.difficulty} · {p.estimated_duration_weeks}w</p>
                  </div>
                  <Badge variant={checked ? 'red' : 'neutral'}>{checked ? 'Selected' : 'Select'}</Badge>
                </button>
              );
            })}
          </div>
        </Card>
      )}

      {comparison && (
        <div className="space-y-5">
          <Card className="border-[#E10600]/60 space-y-2">
            <div className="flex items-center justify-between">
              <h2 className="text-base font-semibold">Recommended Candidate</h2>
              <Badge variant="warning">Heuristic Weighted Rubric</Badge>
            </div>
            <p className="text-sm text-[#F5F5F5]">{comparison.rationale}</p>
          </Card>

          <Card>
            <h3 className="text-base font-semibold mb-4">Criterion Breakdown Comparison</h3>
            <div className="h-80">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={chartData}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#555555" />
                  <XAxis dataKey="criterion" stroke="#C0C0C0" fontSize={11} />
                  <YAxis domain={[0, 100]} stroke="#C0C0C0" fontSize={12} />
                  <Tooltip contentStyle={{ backgroundColor: '#333333', border: '1px solid #555555' }} />
                  <Legend />
                  {entries.map((entry, idx) => (
                    <Bar
                      key={entry.project_id}
                      dataKey={`P${idx + 1}: ${entry.title.slice(0, 18)}`}
                      fill={SERIES_COLORS[idx % SERIES_COLORS.length]}
                    />
                  ))}
                </BarChart>
              </ResponsiveContainer>
            </div>
          </Card>

          <Card className="overflow-x-auto">
            <table className="w-full text-sm text-left">
              <thead>
                <tr className="border-b border-[#555555] text-xs uppercase text-[#C0C0C0]">
                  <th className="py-2 pr-4">Project</th>
                  <th className="py-2 pr-4">Overall Score</th>
                  <th className="py-2 pr-4">Skill Match</th>
                  <th className="py-2 pr-4">Feasibility</th>
                  <th className="py-2 pr-4">Innovation</th>
                  <th className="py-2 pr-4">Risk Health</th>
                  <th className="py-2">Confidence</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-[#555555]">
                {entries.map((e) => (
                  <tr key={e.project_id}>
                    <td className="py-2.5 pr-4 font-medium">
                      {e.title} {comparison.recommended_project_id === e.project_id && <Badge variant="red" className="ml-1">Top</Badge>}
                    </td>
                    <td className="py-2.5 pr-4 font-bold text-[#E10600]">{e.overall_score}</td>
                    <td className="py-2.5 pr-4">{e.criterion_scores.skill_match}</td>
                    <td className="py-2.5 pr-4">{e.criterion_scores.feasibility}</td>
                    <td className="py-2.5 pr-4">{e.criterion_scores.innovation_potential}</td>
                    <td className="py-2.5 pr-4">{e.criterion_scores.risk}</td>
                    <td className="py-2.5">{Math.round(e.confidence * 100)}%</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </Card>
        </div>
      )}
    </div>
  );
}
