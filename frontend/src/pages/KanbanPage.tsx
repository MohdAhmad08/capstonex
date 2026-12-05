import { useState } from 'react';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { Kanban as KanbanIcon, MessageSquare, Plus, Trash2 } from 'lucide-react';
import { apiRequest } from '@/api/client';
import { useAuth } from '@/context/AuthContext';
import type { KanbanTask } from '@/types';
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
  Textarea,
} from '@/components/ui/primitives';
import { formatDate } from '@/lib/utils';

const COLUMNS: Array<{ id: KanbanTask['status']; label: string }> = [
  { id: 'TODO', label: 'TODO' },
  { id: 'IN_PROGRESS', label: 'IN PROGRESS' },
  { id: 'REVIEW', label: 'REVIEW' },
  { id: 'DONE', label: 'DONE' },
];

export function KanbanPage() {
  const { activeProjectId } = useAuth();
  const queryClient = useQueryClient();
  const [title, setTitle] = useState('');
  const [desc, setDesc] = useState('');
  const [priority, setPriority] = useState<'LOW' | 'MEDIUM' | 'HIGH' | 'CRITICAL'>('MEDIUM');
  const [dueDate, setDueDate] = useState('');
  const [dragTaskId, setDragTaskId] = useState<string | null>(null);
  const [commentTask, setCommentTask] = useState<KanbanTask | null>(null);
  const [commentText, setCommentText] = useState('');
  const [err, setErr] = useState<string | null>(null);

  const { data: tasks = [], isLoading } = useQuery({
    queryKey: ['tasks', activeProjectId],
    queryFn: () => apiRequest<KanbanTask[]>(`/tasks?project_id=${activeProjectId}`),
    enabled: !!activeProjectId,
  });

  const createMut = useMutation({
    mutationFn: () =>
      apiRequest<KanbanTask>('/tasks', {
        method: 'POST',
        body: JSON.stringify({
          project_id: activeProjectId,
          title,
          description: desc || null,
          priority,
          due_date: dueDate || null,
          status: 'TODO',
        }),
      }),
    onSuccess: () => {
      setTitle('');
      setDesc('');
      setDueDate('');
      setErr(null);
      void queryClient.invalidateQueries({ queryKey: ['tasks', activeProjectId] });
    },
    onError: (e) => setErr(e instanceof Error ? e.message : 'Failed to create task'),
  });

  const moveMut = useMutation({
    mutationFn: ({ id, status }: { id: string; status: KanbanTask['status'] }) =>
      apiRequest<KanbanTask>(`/tasks/${id}`, {
        method: 'PATCH',
        body: JSON.stringify({ status }),
      }),
    onSuccess: () => void queryClient.invalidateQueries({ queryKey: ['tasks', activeProjectId] }),
  });

  const deleteMut = useMutation({
    mutationFn: (id: string) => apiRequest(`/tasks/${id}`, { method: 'DELETE' }),
    onSuccess: () => void queryClient.invalidateQueries({ queryKey: ['tasks', activeProjectId] }),
  });

  const commentMut = useMutation({
    mutationFn: () =>
      apiRequest(`/tasks/${commentTask!.id}/comments`, {
        method: 'POST',
        body: JSON.stringify({ content: commentText }),
      }),
    onSuccess: () => {
      setCommentText('');
      setCommentTask(null);
      void queryClient.invalidateQueries({ queryKey: ['tasks', activeProjectId] });
    },
  });

  if (!activeProjectId) {
    return <EmptyState icon={KanbanIcon} title="No Active Capstone Selected" description="Select a project to manage tasks on the real-time Kanban board." />;
  }

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold">Realtime Kanban Board</h1>
        <p className="text-sm text-[#C0C0C0]">Drag and drop cards across columns or update status directly. Updates broadcast live to connected team members.</p>
      </div>

      <ErrorBanner message={err} />

      <Card className="grid grid-cols-1 md:grid-cols-5 gap-3 items-end">
        <div className="md:col-span-2">
          <Input label="Task Title" value={title} onChange={(e) => setTitle(e.target.value)} placeholder="Implement JWT Refresh Endpoint" />
        </div>
        <Select label="Priority" value={priority} onChange={(e) => setPriority(e.target.value as KanbanTask['priority'])}>
          <option value="LOW">LOW</option>
          <option value="MEDIUM">MEDIUM</option>
          <option value="HIGH">HIGH</option>
          <option value="CRITICAL">CRITICAL</option>
        </Select>
        <Input label="Due Date" type="date" value={dueDate} onChange={(e) => setDueDate(e.target.value)} />
        <Button onClick={() => createMut.mutate()} loading={createMut.isPending} disabled={title.trim().length < 2}>
          <Plus className="h-4 w-4" /> Add Task
        </Button>
      </Card>

      {isLoading ? (
        <LoadingSkeleton rows={4} />
      ) : (
        <div className="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-4 gap-4">
          {COLUMNS.map((col) => {
            const colTasks = tasks.filter((t) => t.status === col.id);
            return (
              <div
                key={col.id}
                onDragOver={(e) => e.preventDefault()}
                onDrop={() => {
                  if (dragTaskId) {
                    moveMut.mutate({ id: dragTaskId, status: col.id });
                    setDragTaskId(null);
                  }
                }}
                className="rounded-lg border border-[#555555] bg-[#333333] p-3.5 min-h-[380px] flex flex-col space-y-3"
              >
                <div className="flex items-center justify-between border-b border-[#555555] pb-2">
                  <span className="text-xs font-bold tracking-wider uppercase text-[#F5F5F5]">{col.label}</span>
                  <Badge variant={col.id === 'DONE' ? 'success' : col.id === 'REVIEW' ? 'warning' : 'silver'}>
                    {colTasks.length}
                  </Badge>
                </div>

                <div className="space-y-2.5 flex-1">
                  {colTasks.map((task) => (
                    <div
                      key={task.id}
                      draggable
                      onDragStart={() => setDragTaskId(task.id)}
                      className="cursor-grab rounded-md border border-[#555555] bg-[#383838] p-3 space-y-2 hover:border-[#E10600] transition-colors"
                    >
                      <div className="flex items-start justify-between gap-2">
                        <p className="text-sm font-medium text-[#F5F5F5]">{task.title}</p>
                        <button
                          type="button"
                          onClick={() => deleteMut.mutate(task.id)}
                          className="text-[#C0C0C0] hover:text-[#E10600]"
                          aria-label="Delete task"
                        >
                          <Trash2 className="h-3.5 w-3.5" />
                        </button>
                      </div>
                      <div className="flex flex-wrap items-center justify-between gap-1 text-xs">
                        <Badge variant={task.priority === 'CRITICAL' || task.priority === 'HIGH' ? 'red' : 'neutral'}>
                          {task.priority}
                        </Badge>
                        {task.due_date && <span className="text-[#C0C0C0]">{formatDate(task.due_date)}</span>}
                      </div>
                      <div className="flex items-center justify-between gap-2 pt-1 border-t border-[#555555]/50">
                        <select
                          aria-label={`Move ${task.title}`}
                          value={task.status}
                          onChange={(e) => moveMut.mutate({ id: task.id, status: e.target.value as KanbanTask['status'] })}
                          className="rounded border border-[#555555] bg-[#2A2A2A] px-2 py-1 text-[11px] text-[#F5F5F5]"
                        >
                          {COLUMNS.map((c) => (
                            <option key={c.id} value={c.id}>{c.label}</option>
                          ))}
                        </select>
                        <button
                          type="button"
                          onClick={() => setCommentTask(task)}
                          className="inline-flex items-center gap-1 text-xs text-[#C0C0C0] hover:text-white"
                        >
                          <MessageSquare className="h-3.5 w-3.5" /> {task.comments.length}
                        </button>
                      </div>
                    </div>
                  ))}
                </div>
              </div>
            );
          })}
        </div>
      )}

      <Modal open={!!commentTask} title={commentTask ? `Comments: ${commentTask.title}` : ''} onClose={() => setCommentTask(null)}>
        {commentTask && (
          <div className="space-y-4">
            <div className="space-y-2 max-h-56 overflow-y-auto">
              {commentTask.comments.length === 0 ? (
                <p className="text-xs text-[#C0C0C0]">No comments yet.</p>
              ) : (
                commentTask.comments.map((c) => (
                  <div key={c.id} className="rounded border border-[#555555] bg-[#2A2A2A] p-2.5 text-xs">
                    <span className="font-semibold text-[#E10600]">{c.author_name}:</span>{' '}
                    <span className="text-[#F5F5F5]">{c.content}</span>
                  </div>
                ))
              )}
            </div>
            <Textarea label="Add Comment" rows={2} value={commentText} onChange={(e) => setCommentText(e.target.value)} />
            <div className="flex justify-end gap-2">
              <Button variant="secondary" onClick={() => setCommentTask(null)}>Close</Button>
              <Button onClick={() => commentMut.mutate()} loading={commentMut.isPending} disabled={!commentText.trim()}>Post Comment</Button>
            </div>
          </div>
        )}
      </Modal>
    </div>
  );
}
