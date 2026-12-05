import { useState } from 'react';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { ExternalLink, FileSearch } from 'lucide-react';
import { apiRequest } from '@/api/client';
import { useAuth } from '@/context/AuthContext';
import type { SimilarityReport } from '@/types';
import { formatDateTime } from '@/lib/utils';
import {
  Badge,
  Button,
  Card,
  EmptyState,
  ErrorBanner,
  Input,
  LoadingSkeleton,
  ProgressBar,
} from '@/components/ui/primitives';

export function EvidencePage() {
  const { activeProjectId } = useAuth();
  const queryClient = useQueryClient();
  const [customQuery, setCustomQuery] = useState('');
  const [errorMsg, setErrorMsg] = useState<string | null>(null);
  const [connectorStatus, setConnectorStatus] = useState<Record<string, { status: string; message?: string; count?: number }>>({});

  const { data: report, isLoading } = useQuery({
    queryKey: ['evidence', activeProjectId],
    queryFn: () => apiRequest<SimilarityReport | null>(`/projects/${activeProjectId}/evidence`),
    enabled: !!activeProjectId,
  });

  const validateMutation = useMutation({
    mutationFn: () =>
      apiRequest<SimilarityReport>('/projects/evidence', {
        method: 'POST',
        body: JSON.stringify({
          project_id: activeProjectId,
          custom_query: customQuery || undefined,
          sources: ['github', 'openalex', 'arxiv', 'patents'],
        }),
      }),
    onSuccess: (res) => {
      queryClient.setQueryData(['evidence', activeProjectId], res);
      setConnectorStatus(res.connector_status || {});
      setErrorMsg(null);
    },
    onError: (err) => setErrorMsg(err instanceof Error ? err.message : 'Validation failed'),
  });

  if (!activeProjectId) {
    return <EmptyState icon={FileSearch} title="No Active Project" description="Select a capstone project in the top bar first." />;
  }

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold">Evidence Validation & Research Analysis</h1>
          <p className="text-sm text-[#C0C0C0]">Queries public GitHub repositories, OpenAlex literature, and arXiv preprints with similarity analysis.</p>
        </div>
      </div>

      <ErrorBanner message={errorMsg} />

      <Card className="space-y-4">
        <div className="flex flex-wrap items-end gap-3">
          <div className="flex-1 min-w-[240px]">
            <Input
              label="Optional Search Query Override"
              placeholder="Leave blank to derive query from active project title, domain, and stack"
              value={customQuery}
              onChange={(e) => setCustomQuery(e.target.value)}
            />
          </div>
          <Button onClick={() => validateMutation.mutate()} loading={validateMutation.isPending}>
            <FileSearch className="h-4 w-4" /> Run Live Evidence Validation
          </Button>
        </div>

        {Object.keys(connectorStatus).length > 0 && (
          <div className="flex flex-wrap gap-2 pt-2">
            {Object.entries(connectorStatus).map(([src, st]) => (
              <Badge key={src} variant={st.status === 'ok' ? 'success' : 'warning'}>
                {src}: {st.status} {st.count !== undefined ? `(${st.count})` : ''}
              </Badge>
            ))}
          </div>
        )}
      </Card>

      {isLoading ? (
        <LoadingSkeleton rows={3} />
      ) : !report ? (
        <EmptyState
          icon={FileSearch}
          title="No Evidence Retrieved Yet"
          description="Click 'Run Live Evidence Validation' to fetch real public repositories and papers and compute semantic similarity."
        />
      ) : (
        <div className="space-y-5">
          <Card className="border-[#F0B429]/50 bg-[#333333] text-xs text-[#C0C0C0]">
            <strong className="text-[#F0B429]">Evidence Disclaimer:</strong> {report.disclaimer}
          </Card>

          <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
            <Card>
              <p className="text-xs uppercase text-[#C0C0C0]">Overlap Assessment</p>
              <p className="mt-2 text-2xl font-bold text-[#F5F5F5]">{report.overlap_level}</p>
            </Card>
            <Card>
              <p className="text-xs uppercase text-[#C0C0C0]">Max Semantic Similarity</p>
              <p className="mt-2 text-2xl font-bold text-[#E10600]">{Math.round(report.max_similarity * 100)}%</p>
            </Card>
            <Card>
              <p className="text-xs uppercase text-[#C0C0C0]">Indexed Public Items</p>
              <p className="mt-2 text-2xl font-bold">{report.items.length}</p>
            </Card>
          </div>

          <div className="grid grid-cols-1 lg:grid-cols-2 gap-5">
            <Card className="space-y-3">
              <h2 className="text-base font-semibold">Potential Differentiation & Opportunities</h2>
              <div>
                <p className="text-xs uppercase text-[#C0C0C0] mb-1">Differentiation Angles</p>
                <ul className="list-disc pl-5 text-sm space-y-1 text-[#F5F5F5]">
                  {report.potential_differentiation.map((d) => <li key={d}>{d}</li>)}
                </ul>
              </div>
              <div>
                <p className="text-xs uppercase text-[#C0C0C0] mb-1">Suggested Improvements</p>
                <ul className="list-disc pl-5 text-sm space-y-1 text-[#C0C0C0]">
                  {report.suggested_improvements.map((s) => <li key={s}>{s}</li>)}
                </ul>
              </div>
            </Card>

            <Card className="space-y-3">
              <div className="flex items-center justify-between">
                <h2 className="text-base font-semibold">Research Gap & Question Analysis</h2>
                <Badge variant="silver">{report.research_analysis?.similarity_method || 'semantic'}</Badge>
              </div>
              <div>
                <p className="text-xs uppercase text-[#C0C0C0] mb-1">AI-Suggested Research Questions (Non-Citation)</p>
                <ul className="list-disc pl-5 text-sm space-y-1 text-[#F5F5F5]">
                  {(report.research_analysis?.ai_generated_suggestions?.potential_research_questions || []).map((q) => (
                    <li key={q}>{q}</li>
                  ))}
                </ul>
              </div>
              <div>
                <p className="text-xs uppercase text-[#C0C0C0] mb-1">Candidate Gaps</p>
                <ul className="list-disc pl-5 text-sm space-y-1 text-[#C0C0C0]">
                  {(report.research_analysis?.ai_generated_suggestions?.candidate_research_gaps || []).map((g) => (
                    <li key={g}>{g}</li>
                  ))}
                </ul>
              </div>
            </Card>
          </div>

          <Card className="space-y-4">
            <h2 className="text-base font-semibold">Retrieved Public Sources ({report.items.length})</h2>
            {report.items.length === 0 ? (
              <p className="text-sm text-[#C0C0C0]">
                No external items were returned during this run (external APIs may be offline or rate-limited in the current environment).
              </p>
            ) : (
              <div className="space-y-3">
                {report.items.map((item) => (
                  <div key={item.id} className="rounded-md border border-[#555555] bg-[#333333] p-4 space-y-2">
                    <div className="flex flex-wrap items-start justify-between gap-2">
                      <div>
                        <div className="flex items-center gap-2">
                          <Badge variant="silver">{item.source_name.toUpperCase()}</Badge>
                          <a href={item.url} target="_blank" rel="noreferrer" className="text-sm font-semibold text-[#F5F5F5] hover:text-[#E10600] inline-flex items-center gap-1">
                            {item.title} <ExternalLink className="h-3.5 w-3.5" />
                          </a>
                        </div>
                        <p className="text-xs text-[#C0C0C0] mt-0.5">
                          Published: {item.publication_date || 'N/A'} · Retrieved: {formatDateTime(item.retrieved_at)}
                        </p>
                      </div>
                      <div className="w-36">
                        <ProgressBar value={Math.round(item.similarity_score * 100)} label="Similarity" />
                      </div>
                    </div>
                    <p className="text-xs text-[#C0C0C0]">{item.description}</p>
                    <div className="flex flex-wrap gap-1.5">
                      {item.technologies.map((t) => (
                        <Badge key={t} variant="neutral">{t}</Badge>
                      ))}
                    </div>
                  </div>
                ))}
              </div>
            )}
          </Card>
        </div>
      )}
    </div>
  );
}
