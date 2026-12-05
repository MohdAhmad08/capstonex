import { useMutation, useQuery } from '@tanstack/react-query';
import { Download, Layers, RefreshCw } from 'lucide-react';
import { apiRequest } from '@/api/client';
import { useAuth } from '@/context/AuthContext';
import type { ProjectArchitecture } from '@/types';
import { MermaidDiagram } from '@/components/MermaidDiagram';
import { Badge, Button, Card, EmptyState, ErrorBanner, LoadingSkeleton } from '@/components/ui/primitives';
import { useState } from 'react';

export function ArchitecturePage() {
  const { activeProjectId } = useAuth();
  const [errorMsg, setErrorMsg] = useState<string | null>(null);

  const { data: arch, isLoading, refetch } = useQuery({
    queryKey: ['architecture', activeProjectId],
    queryFn: () => apiRequest<ProjectArchitecture | null>(`/projects/${activeProjectId}/architecture`),
    enabled: !!activeProjectId,
  });

  const generateMutation = useMutation({
    mutationFn: () =>
      apiRequest<ProjectArchitecture>(`/projects/architecture?project_id=${activeProjectId}`, { method: 'POST' }),
    onSuccess: () => {
      setErrorMsg(null);
      void refetch();
    },
    onError: (err) => setErrorMsg(err instanceof Error ? err.message : 'Architecture generation failed'),
  });

  const exportMarkdown = () => {
    if (!arch) return;
    const content = [
      `# System Architecture (v${arch.version})`,
      `Mode: ${arch.generation_mode}`,
      `\n## System Architecture\n${arch.system_architecture}`,
      `\n## Frontend Architecture\n${arch.frontend_architecture}`,
      `\n## Backend Architecture\n${arch.backend_architecture}`,
      `\n## Database Design\n${arch.database_design}`,
      `\n## Data Flow\n${arch.data_flow}`,
      `\n## AI Pipeline\n${arch.ai_pipeline}`,
      `\n## Deployment Architecture\n${arch.deployment_architecture}`,
      `\n## Security Architecture\n${arch.security_architecture}`,
      ...Object.entries(arch.mermaid_diagrams).map(([k, v]) => `\n## Diagram: ${k}\n\`\`\`mermaid\n${v}\n\`\`\``),
    ].join('\n');
    const blob = new Blob([content], { type: 'text/markdown;charset=utf-8' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = `architecture-v${arch.version}.md`;
    a.click();
    URL.revokeObjectURL(url);
  };

  if (!activeProjectId) {
    return <EmptyState icon={Layers} title="No Active Capstone Selected" description="Select a project to generate and inspect its system architecture." />;
  }

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold">Architecture Generator</h1>
          <p className="text-sm text-[#C0C0C0]">Project-specific system, component, API, database, AI pipeline, and Mermaid blueprints.</p>
        </div>
        <div className="flex gap-2">
          {arch && (
            <Button variant="secondary" onClick={exportMarkdown}>
              <Download className="h-4 w-4" /> Export Markdown
            </Button>
          )}
          <Button onClick={() => generateMutation.mutate()} loading={generateMutation.isPending}>
            <RefreshCw className="h-4 w-4" /> {arch ? 'Regenerate Architecture' : 'Generate Architecture'}
          </Button>
        </div>
      </div>

      <ErrorBanner message={errorMsg} />

      {isLoading ? (
        <LoadingSkeleton rows={4} />
      ) : !arch ? (
        <EmptyState
          icon={Layers}
          title="Architecture Not Generated Yet"
          description="Click 'Generate Architecture' to build component specs, API contracts, and interactive Mermaid diagrams."
        />
      ) : (
        <div className="space-y-6">
          <div className="flex flex-wrap gap-2 items-center">
            <Badge variant="red">Version {arch.version}</Badge>
            <Badge variant="silver">{arch.generation_mode}</Badge>
          </div>

          {arch.mentor_review_notes && (
            <Card elevated className="border-[#3DBB78]">
              <p className="text-xs font-semibold uppercase text-[#3DBB78]">Faculty / Mentor Architecture Review</p>
              <p className="text-sm text-[#F5F5F5] mt-1">{arch.mentor_review_notes}</p>
            </Card>
          )}

          <div className="grid grid-cols-1 lg:grid-cols-2 gap-5">
            {[
              { title: 'System Architecture', text: arch.system_architecture },
              { title: 'Frontend Architecture', text: arch.frontend_architecture },
              { title: 'Backend Architecture', text: arch.backend_architecture },
              { title: 'Database Design', text: arch.database_design },
              { title: 'Data Flow', text: arch.data_flow },
              { title: 'AI Pipeline', text: arch.ai_pipeline },
              { title: 'Deployment Architecture', text: arch.deployment_architecture },
              { title: 'Security Architecture', text: arch.security_architecture },
            ].map((sec) => (
              <Card key={sec.title} className="space-y-2">
                <h3 className="text-sm font-semibold text-[#F5F5F5] border-b border-[#555555] pb-1.5">{sec.title}</h3>
                <p className="text-sm text-[#C0C0C0] leading-relaxed">{sec.text}</p>
              </Card>
            ))}
          </div>

          <Card className="space-y-3">
            <h3 className="text-base font-semibold">Component Responsibilities</h3>
            <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
              {Object.entries(arch.component_architecture || {}).map(([comp, desc]) => (
                <div key={comp} className="rounded border border-[#555555] bg-[#333333] p-3">
                  <p className="text-xs font-mono uppercase text-[#E10600]">{comp}</p>
                  <p className="text-sm text-[#C0C0C0] mt-1">{desc}</p>
                </div>
              ))}
            </div>
          </Card>

          <Card className="space-y-3">
            <h3 className="text-base font-semibold">Core API Structure</h3>
            <div className="space-y-2">
              {(arch.api_structure || []).map((ep, idx) => (
                <div key={idx} className="flex flex-wrap items-center justify-between gap-2 rounded border border-[#555555] bg-[#333333] px-3 py-2 text-xs">
                  <div className="flex items-center gap-2.5">
                    <Badge variant="red">{ep.method}</Badge>
                    <code className="font-mono text-[#F5F5F5]">{ep.path}</code>
                  </div>
                  <span className="text-[#C0C0C0]">{ep.purpose}</span>
                </div>
              ))}
            </div>
          </Card>

          <div className="space-y-4">
            <h2 className="text-lg font-semibold">Mermaid Architecture Blueprints</h2>
            {Object.entries(arch.mermaid_diagrams || {}).map(([name, code]) => (
              <MermaidDiagram key={name} title={`${name.replace(/_/g, ' ').toUpperCase()} Diagram`} code={code} />
            ))}
          </div>
        </div>
      )}
    </div>
  );
}
