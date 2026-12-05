import { useState } from 'react';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { Copy, Plus, UserPlus, Users } from 'lucide-react';
import { apiRequest } from '@/api/client';
import { useAuth } from '@/context/AuthContext';
import type { Milestone, Team } from '@/types';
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
  Textarea,
} from '@/components/ui/primitives';
import { formatDate } from '@/lib/utils';

export function TeamPage() {
  const { activeProjectId } = useAuth();
  const queryClient = useQueryClient();

  const [teamName, setTeamName] = useState('');
  const [teamDesc, setTeamDesc] = useState('');
  const [joinCode, setJoinCode] = useState('');
  const [inviteEmail, setInviteEmail] = useState('');
  const [inviteRole, setInviteRole] = useState('BACKEND');
  const [selectedTeamId, setSelectedTeamId] = useState<string>('');

  const [msTitle, setMsTitle] = useState('');
  const [msDesc, setMsDesc] = useState('');
  const [msDueDate, setMsDueDate] = useState('');

  const [msg, setMsg] = useState<string | null>(null);
  const [err, setErr] = useState<string | null>(null);

  const { data: teams = [], isLoading } = useQuery({
    queryKey: ['teams'],
    queryFn: () => apiRequest<Team[]>('/teams'),
  });

  const { data: milestones = [] } = useQuery({
    queryKey: ['milestones', activeProjectId],
    queryFn: () => apiRequest<Milestone[]>(`/milestones?project_id=${activeProjectId}`),
    enabled: !!activeProjectId,
  });

  const createTeamMut = useMutation({
    mutationFn: () =>
      apiRequest<Team>('/teams', {
        method: 'POST',
        body: JSON.stringify({ name: teamName, description: teamDesc, project_id: activeProjectId }),
      }),
    onSuccess: (t) => {
      setTeamName('');
      setTeamDesc('');
      setSelectedTeamId(t.id);
      setMsg(`Team '${t.name}' created with invite code ${t.invite_code}.`);
      setErr(null);
      void queryClient.invalidateQueries({ queryKey: ['teams'] });
    },
    onError: (e) => setErr(e instanceof Error ? e.message : 'Failed to create team'),
  });

  const joinTeamMut = useMutation({
    mutationFn: () =>
      apiRequest<Team>('/teams/join', {
        method: 'POST',
        body: JSON.stringify({ invite_code: joinCode, team_role: 'MEMBER' }),
      }),
    onSuccess: (t) => {
      setJoinCode('');
      setMsg(`Joined team '${t.name}'.`);
      setErr(null);
      void queryClient.invalidateQueries({ queryKey: ['teams'] });
    },
    onError: (e) => setErr(e instanceof Error ? e.message : 'Invalid invite code'),
  });

  const inviteMut = useMutation({
    mutationFn: (teamId: string) =>
      apiRequest<Team>(`/teams/${teamId}/invite`, {
        method: 'POST',
        body: JSON.stringify({ email: inviteEmail, team_role: inviteRole }),
      }),
    onSuccess: () => {
      setInviteEmail('');
      setMsg('Team member added successfully.');
      setErr(null);
      void queryClient.invalidateQueries({ queryKey: ['teams'] });
    },
    onError: (e) => setErr(e instanceof Error ? e.message : 'Failed to invite member'),
  });

  const createMsMut = useMutation({
    mutationFn: () =>
      apiRequest<Milestone>('/milestones', {
        method: 'POST',
        body: JSON.stringify({
          project_id: activeProjectId,
          title: msTitle,
          description: msDesc,
          due_date: msDueDate || null,
          order_index: milestones.length + 1,
        }),
      }),
    onSuccess: () => {
      setMsTitle('');
      setMsDesc('');
      setMsDueDate('');
      setMsg('Milestone created.');
      void queryClient.invalidateQueries({ queryKey: ['milestones', activeProjectId] });
    },
    onError: (e) => setErr(e instanceof Error ? e.message : 'Failed to create milestone'),
  });

  const updateMsStatus = useMutation({
    mutationFn: ({ id, status }: { id: string; status: string }) =>
      apiRequest<Milestone>(`/milestones/${id}`, {
        method: 'PATCH',
        body: JSON.stringify({ status }),
      }),
    onSuccess: () => void queryClient.invalidateQueries({ queryKey: ['milestones', activeProjectId] }),
  });

  const currentTeam = teams.find((t) => t.id === selectedTeamId) || teams[0];

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold">Team Workspace & Milestones</h1>
        <p className="text-sm text-[#C0C0C0]">Create engineering teams, manage invite codes & member roles, and submit milestones for faculty approval.</p>
      </div>

      <ErrorBanner message={err} />
      <SuccessBanner message={msg} />

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-5">
        <Card className="space-y-4">
          <h2 className="text-base font-semibold">Create a Capstone Team</h2>
          <Input label="Team Name" value={teamName} onChange={(e) => setTeamName(e.target.value)} placeholder="Alpha Squad" />
          <Textarea label="Description" rows={2} value={teamDesc} onChange={(e) => setTeamDesc(e.target.value)} placeholder="Core platform & AI team" />
          <Button onClick={() => createTeamMut.mutate()} loading={createTeamMut.isPending} disabled={teamName.trim().length < 2}>
            <Plus className="h-4 w-4" /> Create & Link to Active Project
          </Button>
        </Card>

        <Card className="space-y-4">
          <h2 className="text-base font-semibold">Join Existing Team via Invite Code</h2>
          <Input label="Invite Code" value={joinCode} onChange={(e) => setJoinCode(e.target.value)} placeholder="CX-A1B2C3" />
          <Button variant="secondary" onClick={() => joinTeamMut.mutate()} loading={joinTeamMut.isPending} disabled={joinCode.trim().length < 4}>
            <Users className="h-4 w-4" /> Join Team
          </Button>
        </Card>
      </div>

      {isLoading ? (
        <LoadingSkeleton rows={3} />
      ) : !currentTeam ? (
        <EmptyState icon={Users} title="No Teams Yet" description="Create a team above or join with an invite code." />
      ) : (
        <Card className="space-y-4">
          <div className="flex flex-wrap items-center justify-between gap-3 border-b border-[#555555] pb-3">
            <div>
              <h2 className="text-lg font-semibold">{currentTeam.name}</h2>
              <p className="text-xs text-[#C0C0C0]">{currentTeam.description || 'Shared Capstone Workspace'}</p>
            </div>
            <div className="flex items-center gap-2">
              <Badge variant="red">Code: {currentTeam.invite_code}</Badge>
              <Button
                variant="outline"
                size="sm"
                onClick={() => {
                  void navigator.clipboard?.writeText(currentTeam.invite_code);
                  setMsg(`Copied invite code ${currentTeam.invite_code}`);
                }}
              >
                <Copy className="h-3.5 w-3.5" /> Copy
              </Button>
            </div>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-3 gap-3 items-end">
            <Input label="Invite Member by Email" value={inviteEmail} onChange={(e) => setInviteEmail(e.target.value)} placeholder="teammate@university.edu" />
            <Select label="Team Role" value={inviteRole} onChange={(e) => setInviteRole(e.target.value)}>
              <option value="LEAD">LEAD</option>
              <option value="BACKEND">BACKEND</option>
              <option value="FRONTEND">FRONTEND</option>
              <option value="AI_ML">AI_ML</option>
              <option value="SECURITY">SECURITY</option>
              <option value="MEMBER">MEMBER</option>
            </Select>
            <Button onClick={() => inviteMut.mutate(currentTeam.id)} loading={inviteMut.isPending} disabled={!inviteEmail.includes('@')}>
              <UserPlus className="h-4 w-4" /> Add Member
            </Button>
          </div>

          <div className="space-y-2 pt-2">
            <h3 className="text-xs font-semibold uppercase tracking-wider text-[#C0C0C0]">Team Roster ({currentTeam.members.length})</h3>
            <div className="grid grid-cols-1 md:grid-cols-2 gap-2.5">
              {currentTeam.members.map((m) => (
                <div key={m.id} className="flex items-center justify-between rounded border border-[#555555] bg-[#333333] p-3">
                  <div>
                    <p className="text-sm font-medium">{m.full_name}</p>
                    <p className="text-xs text-[#C0C0C0]">{m.email}</p>
                  </div>
                  <Badge variant="silver">{m.team_role}</Badge>
                </div>
              ))}
            </div>
          </div>
        </Card>
      )}

      {activeProjectId && (
        <Card className="space-y-4">
          <h2 className="text-lg font-semibold">Project Milestones ({milestones.length})</h2>
          <div className="grid grid-cols-1 md:grid-cols-4 gap-3 items-end">
            <Input label="Milestone Title" value={msTitle} onChange={(e) => setMsTitle(e.target.value)} placeholder="M1: Architecture Sign-off" />
            <Input label="Description" value={msDesc} onChange={(e) => setMsDesc(e.target.value)} placeholder="ERD + API spec complete" />
            <Input label="Due Date" type="date" value={msDueDate} onChange={(e) => setMsDueDate(e.target.value)} />
            <Button onClick={() => createMsMut.mutate()} loading={createMsMut.isPending} disabled={msTitle.trim().length < 2}>
              Add Milestone
            </Button>
          </div>

          <div className="space-y-2.5">
            {milestones.map((m) => (
              <div key={m.id} className="flex flex-wrap items-center justify-between gap-3 rounded border border-[#555555] bg-[#333333] p-3">
                <div>
                  <p className="text-sm font-semibold">{m.title}</p>
                  <p className="text-xs text-[#C0C0C0]">Due: {formatDate(m.due_date)} {m.approval_notes ? `· Mentor Note: ${m.approval_notes}` : ''}</p>
                </div>
                <div className="flex items-center gap-2">
                  <Badge variant={m.status === 'APPROVED' ? 'success' : m.status === 'DELAYED' ? 'red' : 'warning'}>{m.status}</Badge>
                  {m.status !== 'APPROVED' && (
                    <select
                      value={m.status}
                      onChange={(e) => updateMsStatus.mutate({ id: m.id, status: e.target.value })}
                      className="rounded border border-[#555555] bg-[#2A2A2A] px-2 py-1 text-xs text-[#F5F5F5]"
                    >
                      <option value="PLANNED">PLANNED</option>
                      <option value="IN_PROGRESS">IN_PROGRESS</option>
                      <option value="SUBMITTED">SUBMITTED (For Mentor Review)</option>
                      <option value="DELAYED">DELAYED</option>
                    </select>
                  )}
                </div>
              </div>
            ))}
          </div>
        </Card>
      )}
    </div>
  );
}
