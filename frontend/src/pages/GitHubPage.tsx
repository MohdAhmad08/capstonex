import { useState } from 'react';
import { useMutation, useQuery } from '@tanstack/react-query';
import { ExternalLink, GitBranch, GitCommit, GitPullRequest, RefreshCw } from 'lucide-react';
import { apiRequest } from '@/api/client';
import { useAuth } from '@/context/AuthContext';
import type { GitHubConnection } from '@/types';
import { Badge, Button, Card, EmptyState, ErrorBanner, Input, LoadingSkeleton, SuccessBanner } from '@/components/ui/primitives';
import { formatDateTime } from '@/lib/utils';

export function GitHubPage() {
  const { activeProjectId } = useAuth();
  const [repoUrl, setRepoUrl] = useState('https://github.com/fastapi/fastapi');
  const [err, setErr] = useState<string | null>(null);
  const [msg, setMsg] = useState<string | null>(null);

  const { data: conn, isLoading, refetch } = useQuery({
    queryKey: ['github', activeProjectId],
    queryFn: () => apiRequest<GitHubConnection | null>(`/github?project_id=${activeProjectId}`),
    enabled: !!activeProjectId,
  });

  const connectMut = useMutation({
    mutationFn: () =>
      apiRequest<GitHubConnection>('/github/connect', {
        method: 'POST',
        body: JSON.stringify({ project_id: activeProjectId, repo_url: repoUrl }),
      }),
    onSuccess: (res) => {
      setErr(null);
      setMsg(`Connected ${res.repo_owner}/${res.repo_name}.`);
      void refetch();
    },
    onError: (e) => setErr(e instanceof Error ? e.message : 'GitHub connection failed'),
  });

  const syncMut = useMutation({
    mutationFn: () => apiRequest<GitHubConnection>(`/github/sync?project_id=${activeProjectId}`, { method: 'POST' }),
    onSuccess: () => {
      setErr(null);
      setMsg('Repository activity synced.');
      void refetch();
    },
    onError: (e) => setErr(e instanceof Error ? e.message : 'Sync failed'),
  });

  if (!activeProjectId) {
    return <EmptyState icon={GitBranch} title="No Active Capstone Selected" description="Select a project to connect its public GitHub repository." />;
  }

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold">GitHub Repository Integration</h1>
        <p className="text-sm text-[#C0C0C0]">Connect your public repository to inspect commits, pull requests, issues, and branches.</p>
      </div>

      <ErrorBanner message={err} />
      <SuccessBanner message={msg} />

      <Card className="grid grid-cols-1 md:grid-cols-4 gap-3 items-end">
        <div className="md:col-span-3">
          <Input
            label="Public GitHub Repository URL"
            value={repoUrl}
            onChange={(e) => setRepoUrl(e.target.value)}
            placeholder="https://github.com/owner/repo"
          />
        </div>
        <Button onClick={() => connectMut.mutate()} loading={connectMut.isPending}>
          <GitBranch className="h-4 w-4" /> Connect Repo
        </Button>
      </Card>

      {isLoading ? (
        <LoadingSkeleton rows={3} />
      ) : !conn ? (
        <EmptyState icon={GitBranch} title="No Repository Linked" description="Enter a public GitHub URL above to connect repository telemetry." />
      ) : (
        <div className="space-y-5">
          <Card className="flex flex-wrap items-center justify-between gap-4">
            <div className="space-y-1">
              <a href={conn.repo_url} target="_blank" rel="noreferrer" className="text-lg font-semibold hover:text-[#E10600] inline-flex items-center gap-1.5">
                {conn.repo_owner}/{conn.repo_name} <ExternalLink className="h-4 w-4" />
              </a>
              <p className="text-xs text-[#C0C0C0]">
                Default Branch: <span className="font-mono text-[#F5F5F5]">{conn.default_branch}</span> · Last Synced: {formatDateTime(conn.last_synced_at)}
              </p>
            </div>
            <div className="flex flex-wrap items-center gap-2">
              <Badge variant="silver">Stars: {conn.stars_count}</Badge>
              <Badge variant="silver">Forks: {conn.forks_count}</Badge>
              <Badge variant="warning">Open Issues: {conn.open_issues_count}</Badge>
              <Button variant="secondary" size="sm" onClick={() => syncMut.mutate()} loading={syncMut.isPending}>
                <RefreshCw className="h-3.5 w-3.5" /> Sync
              </Button>
            </div>
          </Card>

          <div className="rounded border border-[#555555] bg-[#333333] p-3 text-xs text-[#C0C0C0]">
            Note: Commit counts reflect git event frequency only and are never used alone to infer engineering contribution quality.
          </div>

          <Card className="space-y-3">
            <h2 className="text-base font-semibold">Recent Repository Activity ({conn.activities.length})</h2>
            {conn.activities.length === 0 ? (
              <p className="text-sm text-[#C0C0C0]">No recent events returned (API may be offline or rate-limited).</p>
            ) : (
              <div className="space-y-2">
                {conn.activities.map((a) => (
                  <div key={a.id} className="flex flex-wrap items-center justify-between gap-2 rounded border border-[#555555] bg-[#333333] p-3 text-xs">
                    <div className="flex items-center gap-2.5">
                      {a.activity_type === 'PULL_REQUEST' ? <GitPullRequest className="h-4 w-4 text-[#E10600]" /> : <GitCommit className="h-4 w-4 text-[#C0C0C0]" />}
                      <Badge variant="neutral">{a.activity_type}</Badge>
                      <span className="text-sm text-[#F5F5F5]">{a.title}</span>
                    </div>
                    <span className="text-[#C0C0C0]">
                      {a.author_login ? `@${a.author_login}` : ''} {a.occurred_at ? `· ${formatDateTime(a.occurred_at)}` : ''}
                    </span>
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
