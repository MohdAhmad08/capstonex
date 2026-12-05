import { useState } from 'react';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { Bot, Send } from 'lucide-react';
import { apiRequest } from '@/api/client';
import { useAuth } from '@/context/AuthContext';
import type { AIMentorMessage } from '@/types';
import { Badge, Button, Card, EmptyState, ErrorBanner, Input, Select } from '@/components/ui/primitives';
import { formatDateTime } from '@/lib/utils';

export function AIMentorPage() {
  const { activeProjectId } = useAuth();
  const queryClient = useQueryClient();
  const [question, setQuestion] = useState('');
  const [topic, setTopic] = useState('architecture');
  const [err, setErr] = useState<string | null>(null);

  const { data: history = [] } = useQuery({
    queryKey: ['ai-mentor-history', activeProjectId],
    queryFn: () => apiRequest<AIMentorMessage[]>(`/projects/${activeProjectId}/mentor-ai/history`),
    enabled: !!activeProjectId,
  });

  const askMutation = useMutation({
    mutationFn: () =>
      apiRequest<AIMentorMessage>('/projects/mentor-ai', {
        method: 'POST',
        body: JSON.stringify({
          project_id: activeProjectId,
          question: question.trim(),
          topic,
        }),
      }),
    onSuccess: () => {
      setQuestion('');
      setErr(null);
      void queryClient.invalidateQueries({ queryKey: ['ai-mentor-history', activeProjectId] });
    },
    onError: (e) => setErr(e instanceof Error ? e.message : 'Failed to reach AI Mentor'),
  });

  if (!activeProjectId) {
    return <EmptyState icon={Bot} title="No Active Capstone Selected" description="Select a capstone project so the AI Mentor can anchor guidance in your architecture, stack, and findings." />;
  }

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold">AI Mentor Lab</h1>
        <p className="text-sm text-[#C0C0C0]">Project-context-aware technical guidance grounded in your architecture, MVP scope, evidence, and open security findings.</p>
      </div>

      <ErrorBanner message={err} />

      <Card className="space-y-4">
        <div className="space-y-3 max-h-[460px] overflow-y-auto pr-1">
          {history.length === 0 ? (
            <p className="text-sm text-[#C0C0C0] py-8 text-center">
              Ask a technical question below (e.g., &ldquo;How should I structure database indexes and RBAC checks for our active milestone?&rdquo;).
            </p>
          ) : (
            history.map((msg) => (
              <div
                key={msg.id}
                className={`rounded-lg border p-4 space-y-2 ${
                  msg.role === 'user'
                    ? 'border-[#555555] bg-[#333333] ml-6'
                    : 'border-[#E10600]/50 bg-[#2A2A2A] mr-6'
                }`}
              >
                <div className="flex items-center justify-between text-xs">
                  <div className="flex items-center gap-2">
                    <Badge variant={msg.role === 'user' ? 'silver' : 'red'}>
                      {msg.role === 'user' ? 'You' : 'AI Mentor'}
                    </Badge>
                    <span className="uppercase text-[#C0C0C0]">{msg.topic}</span>
                    {msg.role === 'assistant' && <Badge variant="neutral">{msg.generation_mode}</Badge>}
                  </div>
                  <span className="text-[#C0C0C0]">{formatDateTime(msg.created_at)}</span>
                </div>
                <div className="text-sm text-[#F5F5F5] whitespace-pre-wrap leading-relaxed">{msg.content}</div>
                {msg.references && msg.references.length > 0 && (
                  <div className="flex flex-wrap gap-1.5 pt-1">
                    {msg.references.map((r, i) => (
                      <Badge key={i} variant="neutral">{r.label}</Badge>
                    ))}
                  </div>
                )}
              </div>
            ))
          )}
        </div>

        <form
          onSubmit={(e) => {
            e.preventDefault();
            if (question.trim().length >= 3) askMutation.mutate();
          }}
          className="grid grid-cols-1 md:grid-cols-4 gap-3 pt-3 border-t border-[#555555]"
        >
          <Select value={topic} onChange={(e) => setTopic(e.target.value)}>
            <option value="architecture">Architecture</option>
            <option value="database">Database Design</option>
            <option value="api">API Design</option>
            <option value="security">Security & Auth</option>
            <option value="testing">Testing & Debugging</option>
            <option value="research">Research & Milestones</option>
          </Select>
          <div className="md:col-span-2">
            <Input
              value={question}
              onChange={(e) => setQuestion(e.target.value)}
              placeholder="Ask a project-specific engineering question..."
            />
          </div>
          <Button type="submit" loading={askMutation.isPending} disabled={question.trim().length < 3}>
            <Send className="h-4 w-4" /> Ask Mentor
          </Button>
        </form>
      </Card>
    </div>
  );
}
