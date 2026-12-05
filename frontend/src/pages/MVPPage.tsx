import { useEffect, useState } from 'react';
import { useMutation, useQuery } from '@tanstack/react-query';
import { ListChecks, Plus, RefreshCw, Save, Trash2 } from 'lucide-react';
import { apiRequest } from '@/api/client';
import { useAuth } from '@/context/AuthContext';
import type { MVPItem, ProjectMVP } from '@/types';
import { Badge, Button, Card, EmptyState, ErrorBanner, Input, LoadingSkeleton, SuccessBanner } from '@/components/ui/primitives';

type BucketKey = 'must_have' | 'should_have' | 'could_have' | 'out_of_scope';

export function MVPPage() {
  const { activeProjectId } = useAuth();
  const [buckets, setBuckets] = useState<Record<BucketKey, MVPItem[]>>({
    must_have: [],
    should_have: [],
    could_have: [],
    out_of_scope: [],
  });
  const [newFeature, setNewFeature] = useState('');
  const [newRationale, setNewRationale] = useState('');
  const [targetBucket, setTargetBucket] = useState<BucketKey>('must_have');
  const [msg, setMsg] = useState<string | null>(null);
  const [err, setErr] = useState<string | null>(null);

  const { data: mvp, isLoading, refetch } = useQuery({
    queryKey: ['mvp', activeProjectId],
    queryFn: () => apiRequest<ProjectMVP | null>(`/projects/${activeProjectId}/mvp`),
    enabled: !!activeProjectId,
  });

  useEffect(() => {
    if (mvp) {
      setBuckets({
        must_have: mvp.must_have || [],
        should_have: mvp.should_have || [],
        could_have: mvp.could_have || [],
        out_of_scope: mvp.out_of_scope || [],
      });
    }
  }, [mvp]);

  const genMutation = useMutation({
    mutationFn: () => apiRequest<ProjectMVP>(`/projects/mvp?project_id=${activeProjectId}`, { method: 'POST' }),
    onSuccess: () => {
      setErr(null);
      setMsg('Generated constrained MoSCoW MVP scope.');
      void refetch();
    },
    onError: (e) => setErr(e instanceof Error ? e.message : 'Failed to generate MVP'),
  });

  const saveMutation = useMutation({
    mutationFn: () =>
      apiRequest<ProjectMVP>(`/projects/${activeProjectId}/mvp`, {
        method: 'PUT',
        body: JSON.stringify(buckets),
      }),
    onSuccess: () => {
      setErr(null);
      setMsg('MVP scope changes saved.');
      void refetch();
    },
    onError: (e) => setErr(e instanceof Error ? e.message : 'Failed to save MVP'),
  });

  const addItem = () => {
    if (!newFeature.trim()) return;
    setBuckets((prev) => ({
      ...prev,
      [targetBucket]: [...prev[targetBucket], { feature: newFeature.trim(), rationale: newRationale.trim() || 'Added by team' }],
    }));
    setNewFeature('');
    setNewRationale('');
  };

  const removeItem = (bucket: BucketKey, idx: number) => {
    setBuckets((prev) => ({
      ...prev,
      [bucket]: prev[bucket].filter((_, i) => i !== idx),
    }));
  };

  if (!activeProjectId) {
    return <EmptyState icon={ListChecks} title="No Active Capstone Selected" description="Select a project to define and edit its MVP scope." />;
  }

  const bucketLabels: Array<{ key: BucketKey; title: string; badge: 'red' | 'warning' | 'silver' | 'neutral' }> = [
    { key: 'must_have', title: 'Must Have (Core MVP)', badge: 'red' },
    { key: 'should_have', title: 'Should Have', badge: 'warning' },
    { key: 'could_have', title: 'Could Have', badge: 'silver' },
    { key: 'out_of_scope', title: 'Out of Scope', badge: 'neutral' },
  ];

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold">MVP Scope Generator & Editor</h1>
          <p className="text-sm text-[#C0C0C0]">Prioritize MoSCoW deliverables based on team size, duration, budget, and complexity.</p>
        </div>
        <div className="flex gap-2">
          <Button variant="secondary" onClick={() => saveMutation.mutate()} loading={saveMutation.isPending}>
            <Save className="h-4 w-4" /> Save Edits
          </Button>
          <Button onClick={() => genMutation.mutate()} loading={genMutation.isPending}>
            <RefreshCw className="h-4 w-4" /> Generate MVP
          </Button>
        </div>
      </div>

      <ErrorBanner message={err} />
      <SuccessBanner message={msg} />

      <Card className="grid grid-cols-1 md:grid-cols-4 gap-3 items-end">
        <Input label="Feature Name" value={newFeature} onChange={(e) => setNewFeature(e.target.value)} placeholder="e.g. Role-based PDF Export" />
        <Input label="Rationale" value={newRationale} onChange={(e) => setNewRationale(e.target.value)} placeholder="Why it fits this tier" />
        <div>
          <label className="block text-xs font-medium uppercase tracking-wider text-[#C0C0C0] mb-1.5">Tier</label>
          <select
            value={targetBucket}
            onChange={(e) => setTargetBucket(e.target.value as BucketKey)}
            className="w-full rounded-md border border-[#555555] bg-[#2A2A2A] px-3 py-2 text-sm text-[#F5F5F5]"
          >
            <option value="must_have">Must Have</option>
            <option value="should_have">Should Have</option>
            <option value="could_have">Could Have</option>
            <option value="out_of_scope">Out of Scope</option>
          </select>
        </div>
        <Button variant="secondary" onClick={addItem}>
          <Plus className="h-4 w-4" /> Add Scope Item
        </Button>
      </Card>

      {isLoading ? (
        <LoadingSkeleton rows={3} />
      ) : (
        <div className="grid grid-cols-1 md:grid-cols-2 gap-5">
          {bucketLabels.map(({ key, title, badge }) => (
            <Card key={key} className="space-y-3">
              <div className="flex items-center justify-between border-b border-[#555555] pb-2">
                <h2 className="text-base font-semibold">{title}</h2>
                <Badge variant={badge}>{buckets[key].length}</Badge>
              </div>
              {buckets[key].length === 0 ? (
                <p className="text-xs text-[#C0C0C0]">No items in this tier yet.</p>
              ) : (
                <div className="space-y-2">
                  {buckets[key].map((item, idx) => (
                    <div key={`${item.feature}-${idx}`} className="flex items-start justify-between gap-2 rounded border border-[#555555] bg-[#333333] p-3">
                      <div>
                        <p className="text-sm font-medium">{item.feature}</p>
                        <p className="text-xs text-[#C0C0C0] mt-0.5">{item.rationale}</p>
                      </div>
                      <button
                        type="button"
                        onClick={() => removeItem(key, idx)}
                        className="text-[#C0C0C0] hover:text-[#E10600]"
                        aria-label="Remove item"
                      >
                        <Trash2 className="h-4 w-4" />
                      </button>
                    </div>
                  ))}
                </div>
              )}
            </Card>
          ))}
        </div>
      )}
    </div>
  );
}
