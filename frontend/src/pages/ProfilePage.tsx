import { useEffect, useState } from 'react';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { Save } from 'lucide-react';
import { apiRequest } from '@/api/client';
import type { StudentProfile } from '@/types';
import {
  Button,
  Card,
  ErrorBanner,
  Input,
  LoadingSkeleton,
  ProgressBar,
  Select,
  SuccessBanner,
  Textarea,
} from '@/components/ui/primitives';

function splitCsv(val: string): string[] {
  return val
    .split(',')
    .map((s) => s.trim())
    .filter(Boolean);
}

export function ProfilePage() {
  const queryClient = useQueryClient();
  const { data: profile, isLoading } = useQuery({
    queryKey: ['my-profile'],
    queryFn: () => apiRequest<StudentProfile>('/profiles/me'),
  });

  const [form, setForm] = useState({
    university: '',
    course: '',
    branch: '',
    year: '',
    bio: '',
    programming_languages: '',
    frameworks: '',
    databases: '',
    ai_ml_skills: '',
    cloud_skills: '',
    cybersecurity_skills: '',
    interests: '',
    preferred_domain: '',
    project_duration_weeks: 16,
    team_size: 4,
    budget_tier: 'Free / Open Source',
    available_resources: '',
    difficulty_preference: 'Intermediate',
    research_goals: '',
    career_goals: '',
  });
  const [savedMsg, setSavedMsg] = useState<string | null>(null);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);

  useEffect(() => {
    if (profile) {
      setForm({
        university: profile.university || '',
        course: profile.course || '',
        branch: profile.branch || '',
        year: profile.year || '',
        bio: profile.bio || '',
        programming_languages: (profile.programming_languages || []).join(', '),
        frameworks: (profile.frameworks || []).join(', '),
        databases: (profile.databases || []).join(', '),
        ai_ml_skills: (profile.ai_ml_skills || []).join(', '),
        cloud_skills: (profile.cloud_skills || []).join(', '),
        cybersecurity_skills: (profile.cybersecurity_skills || []).join(', '),
        interests: (profile.interests || []).join(', '),
        preferred_domain: profile.preferred_domain || '',
        project_duration_weeks: profile.project_duration_weeks || 16,
        team_size: profile.team_size || 4,
        budget_tier: profile.budget_tier || 'Free / Open Source',
        available_resources: (profile.available_resources || []).join(', '),
        difficulty_preference: profile.difficulty_preference || 'Intermediate',
        research_goals: profile.research_goals || '',
        career_goals: profile.career_goals || '',
      });
    }
  }, [profile]);

  const mutation = useMutation({
    mutationFn: () =>
      apiRequest<StudentProfile>('/profiles/me', {
        method: 'PUT',
        body: JSON.stringify({
          university: form.university || null,
          course: form.course || null,
          branch: form.branch || null,
          year: form.year || null,
          bio: form.bio || null,
          programming_languages: splitCsv(form.programming_languages),
          frameworks: splitCsv(form.frameworks),
          databases: splitCsv(form.databases),
          ai_ml_skills: splitCsv(form.ai_ml_skills),
          cloud_skills: splitCsv(form.cloud_skills),
          cybersecurity_skills: splitCsv(form.cybersecurity_skills),
          interests: splitCsv(form.interests),
          preferred_domain: form.preferred_domain || null,
          project_duration_weeks: Number(form.project_duration_weeks),
          team_size: Number(form.team_size),
          budget_tier: form.budget_tier,
          available_resources: splitCsv(form.available_resources),
          difficulty_preference: form.difficulty_preference,
          research_goals: form.research_goals || null,
          career_goals: form.career_goals || null,
        }),
      }),
    onSuccess: (updated) => {
      queryClient.setQueryData(['my-profile'], updated);
      setSavedMsg(`Profile saved (${updated.completion_percentage}% complete). Recommendations will now use these preferences.`);
      setErrorMsg(null);
    },
    onError: (err) => {
      setErrorMsg(err instanceof Error ? err.message : 'Failed to save profile');
    },
  });

  if (isLoading) return <LoadingSkeleton rows={5} />;

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold">Student Profile Engine</h1>
          <p className="text-sm text-[#C0C0C0]">Your academic context, technical stack, and constraints drive personalized project recommendations.</p>
        </div>
        <div className="w-56">
          <ProgressBar value={profile?.completion_percentage ?? 0} label="Profile Completion" />
        </div>
      </div>

      <ErrorBanner message={errorMsg} />
      <SuccessBanner message={savedMsg} />

      <form
        onSubmit={(e) => {
          e.preventDefault();
          mutation.mutate();
        }}
        className="space-y-6"
      >
        <Card className="space-y-4">
          <h2 className="text-base font-semibold border-b border-[#555555] pb-2">Academic Information</h2>
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4">
            <Input label="University" value={form.university} onChange={(e) => setForm({ ...form, university: e.target.value })} placeholder="MIT / IIT / State Univ" />
            <Input label="Course" value={form.course} onChange={(e) => setForm({ ...form, course: e.target.value })} placeholder="B.Tech / M.S." />
            <Input label="Branch" value={form.branch} onChange={(e) => setForm({ ...form, branch: e.target.value })} placeholder="Computer Science" />
            <Input label="Academic Year" value={form.year} onChange={(e) => setForm({ ...form, year: e.target.value })} placeholder="Final Year" />
          </div>
          <Textarea label="Short Bio" rows={2} value={form.bio} onChange={(e) => setForm({ ...form, bio: e.target.value })} />
        </Card>

        <Card className="space-y-4">
          <h2 className="text-base font-semibold border-b border-[#555555] pb-2">Technical Skill Matrix (comma-separated)</h2>
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            <Input label="Programming Languages" value={form.programming_languages} onChange={(e) => setForm({ ...form, programming_languages: e.target.value })} placeholder="Python, TypeScript, Go" />
            <Input label="Frameworks" value={form.frameworks} onChange={(e) => setForm({ ...form, frameworks: e.target.value })} placeholder="React, FastAPI, Next.js" />
            <Input label="Databases" value={form.databases} onChange={(e) => setForm({ ...form, databases: e.target.value })} placeholder="PostgreSQL, Redis, pgvector" />
            <Input label="AI / ML Skills" value={form.ai_ml_skills} onChange={(e) => setForm({ ...form, ai_ml_skills: e.target.value })} placeholder="PyTorch, RAG, Scikit-learn" />
            <Input label="Cloud & DevOps Skills" value={form.cloud_skills} onChange={(e) => setForm({ ...form, cloud_skills: e.target.value })} placeholder="Docker, GitHub Actions, AWS" />
            <Input label="Cybersecurity Skills" value={form.cybersecurity_skills} onChange={(e) => setForm({ ...form, cybersecurity_skills: e.target.value })} placeholder="JWT, OWASP Top 10, Bandit" />
          </div>
        </Card>

        <Card className="space-y-4">
          <h2 className="text-base font-semibold border-b border-[#555555] pb-2">Capstone Preferences & Goals</h2>
          <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
            <Input label="Preferred Domain" value={form.preferred_domain} onChange={(e) => setForm({ ...form, preferred_domain: e.target.value })} placeholder="AI & Cybersecurity" />
            <Input label="Interests (comma-separated)" value={form.interests} onChange={(e) => setForm({ ...form, interests: e.target.value })} placeholder="Developer Tools, AppSec, FinTech" />
            <Input label="Available Resources" value={form.available_resources} onChange={(e) => setForm({ ...form, available_resources: e.target.value })} placeholder="Local GPU, University Cloud" />
            <Input label="Duration (Weeks)" type="number" min={4} max={52} value={form.project_duration_weeks} onChange={(e) => setForm({ ...form, project_duration_weeks: Number(e.target.value) })} />
            <Input label="Team Size" type="number" min={1} max={10} value={form.team_size} onChange={(e) => setForm({ ...form, team_size: Number(e.target.value) })} />
            <Select label="Difficulty Preference" value={form.difficulty_preference} onChange={(e) => setForm({ ...form, difficulty_preference: e.target.value })}>
              <option value="Beginner">Beginner</option>
              <option value="Intermediate">Intermediate</option>
              <option value="Advanced">Advanced</option>
            </Select>
          </div>
          <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
            <Select label="Budget Tier" value={form.budget_tier} onChange={(e) => setForm({ ...form, budget_tier: e.target.value })}>
              <option value="Free / Open Source">Free / Open Source</option>
              <option value="Low (< $50)">Low (&lt; \$50)</option>
              <option value="Funded Lab Grant">Funded Lab Grant</option>
            </Select>
            <Input label="Research Goals" value={form.research_goals} onChange={(e) => setForm({ ...form, research_goals: e.target.value })} placeholder="Benchmark accuracy & reproducible paper" />
            <Input label="Career Goals" value={form.career_goals} onChange={(e) => setForm({ ...form, career_goals: e.target.value })} placeholder="AI Systems Architect" />
          </div>
          <div className="pt-2">
            <Button type="submit" loading={mutation.isPending}>
              <Save className="h-4 w-4" /> Save Profile
            </Button>
          </div>
        </Card>
      </form>
    </div>
  );
}
