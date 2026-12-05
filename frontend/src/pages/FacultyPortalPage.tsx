import { useState } from 'react';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { Check, GraduationCap, LifeBuoy, MessageSquarePlus, Send, X } from 'lucide-react';
import { apiRequest } from '@/api/client';
import { useAuth } from '@/context/AuthContext';
import type { FeedbackItem, MentorRequest, Milestone, Project, User } from '@/types';
import {
  Badge,
  Button,
  Card,
  EmptyState,
  ErrorBanner,
  Input,
  Select,
  SuccessBanner,
  Textarea,
} from '@/components/ui/primitives';
import { formatDate, formatDateTime } from '@/lib/utils';

export function FacultyPortalPage() {
  const { user, activeProjectId, setActiveProjectId } = useAuth();
  const queryClient = useQueryClient();

  const [mentorEmail, setMentorEmail] = useState('');
  const [mentorRole, setMentorRole] = useState<'FACULTY' | 'MENTOR'>('MENTOR');
  const [fbCategory, setFbCategory] = useState('ARCHITECTURE');
  const [fbRating, setFbRating] = useState(4);
  const [fbContent, setFbContent] = useState('');
  const [archNotes, setArchNotes] = useState('');
  const [replyDrafts, setReplyDrafts] = useState<Record<string, string>>({});
  const [msg, setMsg] = useState<string | null>(null);
  const [err, setErr] = useState<string | null>(null);

  const isReviewer = user?.role === 'FACULTY' || user?.role === 'MENTOR' || user?.role === 'ADMIN';

  const { data: helpRequests = [] } = useQuery({
    queryKey: ['mentor-requests'],
    queryFn: () => apiRequest<MentorRequest[]>('/mentors/requests'),
    refetchInterval: 15000,
  });

  const replyReqMut = useMutation({
    mutationFn: ({ requestId, content }: { requestId: string; content: string }) =>
      apiRequest<MentorRequest>(`/mentors/requests/${requestId}/replies`, {
        method: 'POST',
        body: JSON.stringify({ content }),
      }),
    onSuccess: (_res, vars) => {
      setReplyDrafts((prev) => ({ ...prev, [vars.requestId]: '' }));
      setMsg('Reply sent to student.');
      setErr(null);
      void queryClient.invalidateQueries({ queryKey: ['mentor-requests'] });
    },
    onError: (e) => setErr(e instanceof Error ? e.message : 'Failed to reply to request'),
  });

  const { data: assignedProjects = [] } = useQuery({
    queryKey: ['assigned-projects'],
    queryFn: () => apiRequest<Project[]>('/mentors/assigned-projects'),
    enabled: isReviewer,
  });

  const { data: directory = [] } = useQuery({
    queryKey: ['mentors-directory'],
    queryFn: () => apiRequest<User[]>('/users/mentors-directory'),
  });

  const targetProjectId = activeProjectId || assignedProjects[0]?.id || null;

  const { data: milestones = [] } = useQuery({
    queryKey: ['milestones', targetProjectId],
    queryFn: () => apiRequest<Milestone[]>(`/milestones?project_id=${targetProjectId}`),
    enabled: !!targetProjectId,
  });

  const { data: feedback = [] } = useQuery({
    queryKey: ['feedback', targetProjectId],
    queryFn: () => apiRequest<FeedbackItem[]>(`/feedback?project_id=${targetProjectId}`),
    enabled: !!targetProjectId,
  });

  const { data: projectMentors = [] } = useQuery({
    queryKey: ['project-mentors', targetProjectId],
    queryFn: () => apiRequest<Array<{ assignment_id: string; full_name: string; email: string; mentor_role: string }>>(`/mentors/project/${targetProjectId}`),
    enabled: !!targetProjectId,
  });

  const inviteMut = useMutation({
    mutationFn: () =>
      apiRequest<{ message: string }>('/mentors/invite', {
        method: 'POST',
        body: JSON.stringify({ project_id: targetProjectId, mentor_email: mentorEmail, mentor_role: mentorRole }),
      }),
    onSuccess: (res) => {
      setMentorEmail('');
      setMsg(res.message);
      setErr(null);
      void queryClient.invalidateQueries({ queryKey: ['project-mentors', targetProjectId] });
    },
    onError: (e) => setErr(e instanceof Error ? e.message : 'Invite failed'),
  });

  const approveMut = useMutation({
    mutationFn: ({ id, decision, notes }: { id: string; decision: 'APPROVED' | 'CHANGES_REQUESTED'; notes?: string }) =>
      apiRequest(`/milestones/${id}/approve`, {
        method: 'POST',
        body: JSON.stringify({ decision, notes }),
      }),
    onSuccess: () => {
      setMsg('Milestone decision recorded.');
      void queryClient.invalidateQueries({ queryKey: ['milestones', targetProjectId] });
    },
    onError: (e) => setErr(e instanceof Error ? e.message : 'Approval failed'),
  });

  const feedbackMut = useMutation({
    mutationFn: () =>
      apiRequest<FeedbackItem>('/feedback', {
        method: 'POST',
        body: JSON.stringify({
          project_id: targetProjectId,
          category: fbCategory,
          rating: Number(fbRating),
          content: fbContent,
        }),
      }),
    onSuccess: () => {
      setFbContent('');
      setMsg('Feedback submitted.');
      setErr(null);
      void queryClient.invalidateQueries({ queryKey: ['feedback', targetProjectId] });
    },
    onError: (e) => setErr(e instanceof Error ? e.message : 'Feedback submission failed'),
  });

  const resolveMut = useMutation({
    mutationFn: (id: string) => apiRequest(`/feedback/${id}/resolve`, { method: 'PATCH' }),
    onSuccess: () => void queryClient.invalidateQueries({ queryKey: ['feedback', targetProjectId] }),
  });

  const archReviewMut = useMutation({
    mutationFn: () =>
      apiRequest(`/projects/${targetProjectId}/architecture/review?notes=${encodeURIComponent(archNotes)}`, {
        method: 'PATCH',
      }),
    onSuccess: () => {
      setArchNotes('');
      setMsg('Architecture review note saved.');
      setErr(null);
    },
    onError: (e) => setErr(e instanceof Error ? e.message : 'Architecture review failed'),
  });

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold">Faculty & Mentor Collaboration Portal</h1>
        <p className="text-sm text-[#C0C0C0]">Invite mentors/faculty, inspect milestones, approve deliverables, review architecture, and exchange technical feedback.</p>
      </div>

      <ErrorBanner message={err} />
      <SuccessBanner message={msg} />

      {isReviewer && (
        <Card className="space-y-4">
          <div className="flex items-center justify-between border-b border-[#555555] pb-2">
            <h2 className="text-base font-semibold flex items-center gap-2">
              <LifeBuoy className="h-4 w-4 text-[#E10600]" /> Student Help Requests ({helpRequests.length})
            </h2>
            <Badge variant="red">{helpRequests.filter((r) => r.status === 'OPEN').length} Open</Badge>
          </div>
          {helpRequests.length === 0 ? (
            <p className="text-sm text-[#C0C0C0]">No student help requests right now.</p>
          ) : (
            <div className="space-y-3">
              {helpRequests.map((req) => {
                const draft = replyDrafts[req.id] || '';
                return (
                  <div key={req.id} className="rounded border border-[#555555] bg-[#333333] p-4 space-y-3">
                    <div className="flex flex-wrap items-start justify-between gap-2">
                      <div>
                        <div className="flex flex-wrap items-center gap-2">
                          <Badge variant={req.status === 'RESOLVED' ? 'success' : req.status === 'REPLIED' ? 'silver' : 'red'}>
                            {req.status}
                          </Badge>
                          <Badge variant="warning">{req.priority}</Badge>
                          <Badge variant="neutral">{req.category}</Badge>
                          {req.project_title && <Badge variant="silver">{req.project_title}</Badge>}
                        </div>
                        <h3 className="text-sm font-semibold text-[#F5F5F5] mt-1">{req.subject}</h3>
                        <p className="text-xs text-[#C0C0C0]">
                          From: {req.student_name} ({req.student_email}) · {formatDateTime(req.created_at)}
                        </p>
                      </div>
                    </div>
                    <p className="text-sm text-[#F5F5F5] bg-[#2A2A2A] rounded p-3 border border-[#555555]">
                      {req.description}
                    </p>
                    {req.replies.length > 0 && (
                      <div className="space-y-2 pl-3 border-l-2 border-[#E10600]">
                        {req.replies.map((rep) => (
                          <div key={rep.id} className="text-xs bg-[#2A2A2A] rounded p-2.5 border border-[#555555]">
                            <span className="font-semibold text-[#F5F5F5]">{rep.author_name}</span>{' '}
                            <span className="text-[#C0C0C0]">({rep.author_role}):</span>{' '}
                            <span className="text-[#F5F5F5]">{rep.content}</span>
                          </div>
                        ))}
                      </div>
                    )}
                    {req.status !== 'RESOLVED' && (
                      <div className="flex gap-2">
                        <div className="flex-1">
                          <Input
                            value={draft}
                            onChange={(e) => setReplyDrafts((prev) => ({ ...prev, [req.id]: e.target.value }))}
                            placeholder="Write your reply to the student..."
                          />
                        </div>
                        <Button
                          size="sm"
                          loading={replyReqMut.isPending}
                          disabled={draft.trim().length < 2}
                          onClick={() => replyReqMut.mutate({ requestId: req.id, content: draft.trim() })}
                        >
                          <Send className="h-3.5 w-3.5" /> Reply
                        </Button>
                      </div>
                    )}
                  </div>
                );
              })}
            </div>
          )}
        </Card>
      )}

      {isReviewer && assignedProjects.length > 0 && (
        <Card className="space-y-3">
          <h2 className="text-base font-semibold">Assigned Projects ({assignedProjects.length})</h2>
          <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
            {assignedProjects.map((p) => (
              <button
                key={p.id}
                type="button"
                onClick={() => setActiveProjectId(p.id)}
                className={`text-left rounded border p-3 transition-colors ${
                  targetProjectId === p.id ? 'border-[#E10600] bg-[#414141]' : 'border-[#555555] bg-[#333333]'
                }`}
              >
                <div className="flex justify-between items-center">
                  <span className="font-semibold text-sm">{p.title}</span>
                  <Badge variant="silver">{p.status}</Badge>
                </div>
                <p className="text-xs text-[#C0C0C0] mt-1">{p.domain}</p>
              </button>
            ))}
          </div>
        </Card>
      )}

      {!targetProjectId ? (
        <EmptyState icon={GraduationCap} title="No Project Selected" description="Select an active project or wait for a student to invite you to their capstone." />
      ) : (
        <>
          <div className="grid grid-cols-1 lg:grid-cols-2 gap-5">
            <Card className="space-y-4">
              <h2 className="text-base font-semibold">Assigned Faculty & Mentors ({projectMentors.length})</h2>
              <div className="space-y-2">
                {projectMentors.map((pm) => (
                  <div key={pm.assignment_id} className="flex items-center justify-between rounded border border-[#555555] bg-[#333333] p-2.5 text-sm">
                    <div>
                      <p className="font-medium">{pm.full_name}</p>
                      <p className="text-xs text-[#C0C0C0]">{pm.email}</p>
                    </div>
                    <Badge variant="red">{pm.mentor_role}</Badge>
                  </div>
                ))}
              </div>
              {user?.role === 'STUDENT' && (
                <div className="space-y-3 border-t border-[#555555] pt-3">
                  <Input
                    label="Invite Mentor / Faculty Email"
                    value={mentorEmail}
                    onChange={(e) => setMentorEmail(e.target.value)}
                    placeholder="faculty.demo@capstonex.ai"
                    list="mentors-dir-list"
                  />
                  <datalist id="mentors-dir-list">
                    {directory.map((d) => <option key={d.id} value={d.email}>{d.full_name} ({d.role})</option>)}
                  </datalist>
                  <div className="flex gap-2">
                    <Select value={mentorRole} onChange={(e) => setMentorRole(e.target.value as 'FACULTY' | 'MENTOR')}>
                      <option value="MENTOR">MENTOR</option>
                      <option value="FACULTY">FACULTY</option>
                    </Select>
                    <Button onClick={() => inviteMut.mutate()} loading={inviteMut.isPending} disabled={!mentorEmail.includes('@')}>
                      Invite Reviewer
                    </Button>
                  </div>
                </div>
              )}
            </Card>

            <Card className="space-y-4">
              <h2 className="text-base font-semibold">Milestone Review & Sign-Off ({milestones.length})</h2>
              {milestones.length === 0 ? (
                <p className="text-sm text-[#C0C0C0]">No milestones created for this project yet.</p>
              ) : (
                <div className="space-y-2.5">
                  {milestones.map((m) => (
                    <div key={m.id} className="rounded border border-[#555555] bg-[#333333] p-3 space-y-2">
                      <div className="flex items-center justify-between">
                        <span className="text-sm font-semibold">{m.title}</span>
                        <Badge variant={m.status === 'APPROVED' ? 'success' : m.status === 'DELAYED' ? 'red' : 'warning'}>{m.status}</Badge>
                      </div>
                      <p className="text-xs text-[#C0C0C0]">Due: {formatDate(m.due_date)}</p>
                      {isReviewer && (
                        <div className="flex gap-2 pt-1">
                          <Button size="sm" onClick={() => approveMut.mutate({ id: m.id, decision: 'APPROVED', notes: 'Approved by reviewer' })}>
                            <Check className="h-3.5 w-3.5" /> Approve
                          </Button>
                          <Button size="sm" variant="secondary" onClick={() => approveMut.mutate({ id: m.id, decision: 'CHANGES_REQUESTED', notes: 'Needs revision' })}>
                            <X className="h-3.5 w-3.5" /> Request Changes
                          </Button>
                        </div>
                      )}
                    </div>
                  ))}
                </div>
              )}
            </Card>
          </div>

          {isReviewer && (
            <Card className="space-y-3">
              <h2 className="text-base font-semibold">Architecture Review Note</h2>
              <div className="flex flex-wrap gap-3 items-end">
                <div className="flex-1 min-w-[260px]">
                  <Input label="Review Comment on Latest Architecture" value={archNotes} onChange={(e) => setArchNotes(e.target.value)} placeholder="Verify DB foreign keys and rate limiting..." />
                </div>
                <Button onClick={() => archReviewMut.mutate()} loading={archReviewMut.isPending} disabled={!archNotes.trim()}>
                  Save Architecture Note
                </Button>
              </div>
            </Card>
          )}

          <Card className="space-y-4">
            <h2 className="text-base font-semibold flex items-center gap-2">
              <MessageSquarePlus className="h-4 w-4 text-[#E10600]" /> Project Feedback Stream ({feedback.length})
            </h2>
            <div className="grid grid-cols-1 md:grid-cols-4 gap-3 items-end">
              <Select label="Category" value={fbCategory} onChange={(e) => setFbCategory(e.target.value)}>
                <option value="ARCHITECTURE">ARCHITECTURE</option>
                <option value="MILESTONE">MILESTONE</option>
                <option value="CODE">CODE</option>
                <option value="SECURITY">SECURITY</option>
                <option value="GENERAL">GENERAL</option>
              </Select>
              <Select label="Rating" value={fbRating} onChange={(e) => setFbRating(Number(e.target.value))}>
                <option value={5}>5 - Excellent</option>
                <option value={4}>4 - Strong</option>
                <option value={3}>3 - Adequate</option>
                <option value={2}>2 - Needs Work</option>
                <option value={1}>1 - Critical Gaps</option>
              </Select>
              <div className="md:col-span-2 flex gap-2 items-end">
                <div className="flex-1">
                  <Textarea label="Feedback Content" rows={1} value={fbContent} onChange={(e) => setFbContent(e.target.value)} placeholder="Provide actionable engineering feedback..." />
                </div>
                <Button onClick={() => feedbackMut.mutate()} loading={feedbackMut.isPending} disabled={fbContent.trim().length < 3}>
                  <Send className="h-4 w-4" /> Submit
                </Button>
              </div>
            </div>

            <div className="space-y-2.5">
              {feedback.map((f) => (
                <div key={f.id} className="rounded border border-[#555555] bg-[#333333] p-3 flex flex-wrap items-start justify-between gap-2">
                  <div className="space-y-1">
                    <div className="flex items-center gap-2 text-xs">
                      <span className="font-semibold text-[#F5F5F5]">{f.author_name}</span>
                      <Badge variant="silver">{f.author_role}</Badge>
                      <Badge variant="red">{f.category}</Badge>
                      {f.rating && <Badge variant="neutral">{f.rating}/5</Badge>}
                      <span className="text-[#C0C0C0]">{formatDateTime(f.created_at)}</span>
                    </div>
                    <p className="text-sm text-[#F5F5F5]">{f.content}</p>
                  </div>
                  {!f.is_resolved ? (
                    <Button size="sm" variant="outline" onClick={() => resolveMut.mutate(f.id)}>
                      Mark Resolved
                    </Button>
                  ) : (
                    <Badge variant="success">Resolved</Badge>
                  )}
                </div>
              ))}
            </div>
          </Card>
        </>
      )}
    </div>
  );
}
