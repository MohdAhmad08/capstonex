import { useState } from 'react';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { CheckCircle2, LifeBuoy, MessageSquare, Send } from 'lucide-react';
import { apiRequest } from '@/api/client';
import { useAuth } from '@/context/AuthContext';
import type { MentorRequest, Project, User } from '@/types';
import {
  Badge,
  Button,
  Card,
  EmptyState,
  ErrorBanner,
  Input,
  LoadingSkeleton,
  Select,
  SuccessBanner,
  Tabs,
  Textarea,
} from '@/components/ui/primitives';
import { formatDateTime } from '@/lib/utils';

export function MentorLabPage() {
  const { user, activeProjectId } = useAuth();
  const queryClient = useQueryClient();

  const isMentorOrFaculty = user?.role === 'FACULTY' || user?.role === 'MENTOR' || user?.role === 'ADMIN';

  const [mentorId, setMentorId] = useState<string>('');
  const [projectId, setProjectId] = useState<string>(activeProjectId || '');
  const [subject, setSubject] = useState('');
  const [category, setCategory] = useState('ARCHITECTURE');
  const [priority, setPriority] = useState<'LOW' | 'MEDIUM' | 'HIGH' | 'URGENT'>('MEDIUM');
  const [description, setDescription] = useState('');
  const [statusFilter, setStatusFilter] = useState('ALL');
  const [replyDrafts, setReplyDrafts] = useState<Record<string, string>>({});
  const [notice, setNotice] = useState<string | null>(null);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);

  const { data: mentors = [] } = useQuery({
    queryKey: ['mentors-directory'],
    queryFn: () => apiRequest<User[]>('/users/mentors-directory'),
  });

  const { data: projects = [] } = useQuery({
    queryKey: ['projects'],
    queryFn: () => apiRequest<Project[]>('/projects'),
  });

  const { data: requests = [], isLoading } = useQuery({
    queryKey: ['mentor-requests'],
    queryFn: () => apiRequest<MentorRequest[]>('/mentors/requests'),
    refetchInterval: 15000,
  });

  const createMutation = useMutation({
    mutationFn: () =>
      apiRequest<MentorRequest>('/mentors/requests', {
        method: 'POST',
        body: JSON.stringify({
          project_id: (projectId || activeProjectId) || null,
          mentor_id: mentorId || null,
          subject: subject.trim(),
          category,
          priority,
          description: description.trim(),
        }),
      }),
    onSuccess: (created) => {
      setSubject('');
      setDescription('');
      setErrorMsg(null);
      setNotice(
        created.mentor_name
          ? `Request sent to ${created.mentor_name}. You will be notified when they reply.`
          : 'Request sent to available mentors & faculty.',
      );
      void queryClient.invalidateQueries({ queryKey: ['mentor-requests'] });
    },
    onError: (err) => setErrorMsg(err instanceof Error ? err.message : 'Failed to send mentor request'),
  });

  const replyMutation = useMutation({
    mutationFn: ({ requestId, content }: { requestId: string; content: string }) =>
      apiRequest<MentorRequest>(`/mentors/requests/${requestId}/replies`, {
        method: 'POST',
        body: JSON.stringify({ content }),
      }),
    onSuccess: (_res, vars) => {
      setReplyDrafts((prev) => ({ ...prev, [vars.requestId]: '' }));
      setErrorMsg(null);
      setNotice('Reply posted successfully.');
      void queryClient.invalidateQueries({ queryKey: ['mentor-requests'] });
    },
    onError: (err) => setErrorMsg(err instanceof Error ? err.message : 'Failed to post reply'),
  });

  const statusMutation = useMutation({
    mutationFn: ({ requestId, status }: { requestId: string; status: MentorRequest['status'] }) =>
      apiRequest<MentorRequest>(`/mentors/requests/${requestId}/status`, {
        method: 'PATCH',
        body: JSON.stringify({ status }),
      }),
    onSuccess: () => {
      void queryClient.invalidateQueries({ queryKey: ['mentor-requests'] });
    },
  });

  const filteredRequests = requests.filter((r) => statusFilter === 'ALL' || r.status === statusFilter);

  const statusBadgeVariant = (st: MentorRequest['status']) => {
    if (st === 'RESOLVED') return 'success';
    if (st === 'REPLIED') return 'silver';
    if (st === 'IN_REVIEW') return 'warning';
    return 'red';
  };

  const priorityBadgeVariant = (p: MentorRequest['priority']) => {
    if (p === 'URGENT' || p === 'HIGH') return 'red';
    if (p === 'MEDIUM') return 'warning';
    return 'neutral';
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold flex items-center gap-2">
            <LifeBuoy className="h-6 w-6 text-[#E10600]" /> Mentor Lab — Direct Helpdesk
          </h1>
          <p className="text-sm text-[#C0C0C0]">
            {isMentorOrFaculty
              ? 'Review incoming problem requests from students and reply directly from your portal.'
              : 'Send any technical or project problem directly to a mentor or faculty advisor and receive replies here.'}
          </p>
        </div>
        <Badge variant="red">{requests.filter((r) => r.status === 'OPEN').length} Open Requests</Badge>
      </div>

      <ErrorBanner message={errorMsg} />
      <SuccessBanner message={notice} />

      {!isMentorOrFaculty && (
        <Card className="space-y-4">
          <div className="flex items-center justify-between border-b border-[#555555] pb-2">
            <h2 className="text-base font-semibold">Send Problem Request to Mentor</h2>
            <Badge variant="silver">Human Mentor Support</Badge>
          </div>
          <form
            onSubmit={(e) => {
              e.preventDefault();
              if (subject.trim().length >= 3 && description.trim().length >= 5) {
                createMutation.mutate();
              }
            }}
            className="space-y-4"
          >
            <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4">
              <Select label="Send To Mentor / Faculty" value={mentorId} onChange={(e) => setMentorId(e.target.value)}>
                <option value="">Any Available Mentor / Faculty</option>
                {mentors.map((m) => (
                  <option key={m.id} value={m.id}>
                    {m.full_name} ({m.role})
                  </option>
                ))}
              </Select>

              <Select label="Related Project" value={projectId || activeProjectId || ''} onChange={(e) => setProjectId(e.target.value)}>
                <option value="">General / No specific project</option>
                {projects.map((p) => (
                  <option key={p.id} value={p.id}>
                    {p.title}
                  </option>
                ))}
              </Select>

              <Select label="Category" value={category} onChange={(e) => setCategory(e.target.value)}>
                <option value="ARCHITECTURE">Architecture</option>
                <option value="DATABASE">Database & Schema</option>
                <option value="API_BACKEND">Backend / API</option>
                <option value="FRONTEND">Frontend / UI</option>
                <option value="SECURITY">Security & Auth</option>
                <option value="TESTING_BUG">Debugging / Testing</option>
                <option value="RESEARCH_MILESTONE">Research / Milestone</option>
                <option value="GENERAL">General</option>
              </Select>

              <Select label="Priority" value={priority} onChange={(e) => setPriority(e.target.value as MentorRequest['priority'])}>
                <option value="LOW">LOW</option>
                <option value="MEDIUM">MEDIUM</option>
                <option value="HIGH">HIGH</option>
                <option value="URGENT">URGENT</option>
              </Select>
            </div>

            <Input
              label="Problem Subject"
              value={subject}
              onChange={(e) => setSubject(e.target.value)}
              placeholder="e.g. JWT refresh token failing on team workspace route"
              required
            />

            <Textarea
              label="Describe Your Problem in Detail"
              rows={3}
              value={description}
              onChange={(e) => setDescription(e.target.value)}
              placeholder="Explain what you tried, error messages, or where you need mentor guidance..."
              required
            />

            <Button
              type="submit"
              loading={createMutation.isPending}
              disabled={subject.trim().length < 3 || description.trim().length < 5}
            >
              <Send className="h-4 w-4" /> Send Request to Mentor
            </Button>
          </form>
        </Card>
      )}

      <div className="space-y-4">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <h2 className="text-lg font-semibold">
            {isMentorOrFaculty ? 'Incoming Student Requests' : 'My Mentorship Requests'} ({filteredRequests.length})
          </h2>
          <Tabs
            tabs={[
              { id: 'ALL', label: `All (${requests.length})` },
              { id: 'OPEN', label: `Open (${requests.filter((r) => r.status === 'OPEN').length})` },
              { id: 'IN_REVIEW', label: `In Review (${requests.filter((r) => r.status === 'IN_REVIEW').length})` },
              { id: 'REPLIED', label: `Replied (${requests.filter((r) => r.status === 'REPLIED').length})` },
              { id: 'RESOLVED', label: `Resolved (${requests.filter((r) => r.status === 'RESOLVED').length})` },
            ]}
            active={statusFilter}
            onChange={setStatusFilter}
          />
        </div>

        {isLoading ? (
          <LoadingSkeleton rows={3} />
        ) : filteredRequests.length === 0 ? (
          <EmptyState
            icon={MessageSquare}
            title="No Mentorship Requests Found"
            description={
              isMentorOrFaculty
                ? 'When students submit problem requests, they will appear here for you to review and reply.'
                : 'Submit your first mentorship help request above to connect with a faculty advisor or mentor.'
            }
          />
        ) : (
          <div className="space-y-4">
            {filteredRequests.map((req) => {
              const draft = replyDrafts[req.id] || '';
              return (
                <Card key={req.id} className="space-y-4">
                  <div className="flex flex-wrap items-start justify-between gap-3 border-b border-[#555555] pb-3">
                    <div className="space-y-1">
                      <div className="flex flex-wrap items-center gap-2">
                        <Badge variant={statusBadgeVariant(req.status)}>{req.status}</Badge>
                        <Badge variant={priorityBadgeVariant(req.priority)}>{req.priority}</Badge>
                        <Badge variant="neutral">{req.category}</Badge>
                        {req.project_title && <Badge variant="silver">{req.project_title}</Badge>}
                      </div>
                      <h3 className="text-base font-semibold text-[#F5F5F5] pt-1">{req.subject}</h3>
                      <p className="text-xs text-[#C0C0C0]">
                        From: <strong className="text-[#F5F5F5]">{req.student_name}</strong> ({req.student_email}) ·
                        Assigned Mentor: <strong className="text-[#F5F5F5]">{req.mentor_name || 'Any Available Mentor'}</strong> ·{' '}
                        {formatDateTime(req.created_at)}
                      </p>
                    </div>
                    <div className="flex items-center gap-2">
                      {isMentorOrFaculty && req.status !== 'RESOLVED' && (
                        <select
                          aria-label={`Status for ${req.subject}`}
                          value={req.status}
                          onChange={(e) =>
                            statusMutation.mutate({
                              requestId: req.id,
                              status: e.target.value as MentorRequest['status'],
                            })
                          }
                          className="rounded border border-[#555555] bg-[#2A2A2A] px-2.5 py-1 text-xs text-[#F5F5F5]"
                        >
                          <option value="OPEN">OPEN</option>
                          <option value="IN_REVIEW">IN_REVIEW</option>
                          <option value="REPLIED">REPLIED</option>
                          <option value="RESOLVED">RESOLVED</option>
                        </select>
                      )}
                      {req.status !== 'RESOLVED' && (
                        <Button
                          size="sm"
                          variant="secondary"
                          onClick={() => statusMutation.mutate({ requestId: req.id, status: 'RESOLVED' })}
                        >
                          <CheckCircle2 className="h-3.5 w-3.5 text-[#3DBB78]" /> Mark Resolved
                        </Button>
                      )}
                    </div>
                  </div>

                  <div className="rounded-md border border-[#555555] bg-[#2A2A2A] p-3.5 text-sm text-[#F5F5F5] whitespace-pre-wrap">
                    {req.description}
                  </div>

                  {req.replies.length > 0 && (
                    <div className="space-y-2.5 pl-3 border-l-2 border-[#E10600]">
                      {req.replies.map((rep) => (
                        <div key={rep.id} className="rounded border border-[#555555] bg-[#333333] p-3 space-y-1">
                          <div className="flex items-center justify-between text-xs">
                            <div className="flex items-center gap-2">
                              <span className="font-semibold text-[#F5F5F5]">{rep.author_name}</span>
                              <Badge variant={rep.author_role === 'FACULTY' || rep.author_role === 'MENTOR' ? 'red' : 'silver'}>
                                {rep.author_role}
                              </Badge>
                            </div>
                            <span className="text-[#C0C0C0]">{formatDateTime(rep.created_at)}</span>
                          </div>
                          <p className="text-sm text-[#F5F5F5] whitespace-pre-wrap">{rep.content}</p>
                        </div>
                      ))}
                    </div>
                  )}

                  {req.status !== 'RESOLVED' && (
                    <form
                      onSubmit={(e) => {
                        e.preventDefault();
                        if (draft.trim().length >= 2) {
                          replyMutation.mutate({ requestId: req.id, content: draft.trim() });
                        }
                      }}
                      className="flex flex-wrap gap-2 pt-2 border-t border-[#555555]/60"
                    >
                      <div className="flex-1 min-w-[240px]">
                        <Input
                          value={draft}
                          onChange={(e) => setReplyDrafts((prev) => ({ ...prev, [req.id]: e.target.value }))}
                          placeholder={
                            isMentorOrFaculty
                              ? 'Write your mentor guidance / solution for the student...'
                              : 'Add a follow-up note or clarification for your mentor...'
                          }
                        />
                      </div>
                      <Button
                        type="submit"
                        size="sm"
                        loading={replyMutation.isPending}
                        disabled={draft.trim().length < 2}
                      >
                        <Send className="h-3.5 w-3.5" /> {isMentorOrFaculty ? 'Send Mentor Reply' : 'Send Follow-up'}
                      </Button>
                    </form>
                  )}
                </Card>
              );
            })}
          </div>
        )}
      </div>
    </div>
  );
}
