import { useEffect, useId, useState } from 'react';
import mermaid from 'mermaid';
import { Download } from 'lucide-react';
import { Button } from '@/components/ui/primitives';

mermaid.initialize({
  startOnLoad: false,
  theme: 'dark',
  securityLevel: 'strict',
  themeVariables: {
    primaryColor: '#383838',
    primaryTextColor: '#F5F5F5',
    primaryBorderColor: '#C0C0C0',
    lineColor: '#C0C0C0',
    secondaryColor: '#414141',
    tertiaryColor: '#2A2A2A',
  },
});

export function MermaidDiagram({ title, code }: { title: string; code: string }) {
  const uid = useId().replace(/:/g, '');
  const [svg, setSvg] = useState<string>('');
  const [showRaw, setShowRaw] = useState(false);

  useEffect(() => {
    let active = true;
    async function render() {
      if (!code) return;
      try {
        const res = await mermaid.render(`mermaid-${uid}`, code);
        if (active) setSvg(res.svg);
      } catch {
        if (active) setSvg('');
      }
    }
    void render();
    return () => {
      active = false;
    };
  }, [code, uid]);

  const exportDiagram = () => {
    const blob = new Blob([code], { type: 'text/plain;charset=utf-8' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = `${title.toLowerCase().replace(/\s+/g, '-')}.mmd`;
    a.click();
    URL.revokeObjectURL(url);
  };

  return (
    <div className="rounded-lg border border-[#555555] bg-[#333333] p-4 space-y-3">
      <div className="flex items-center justify-between">
        <h4 className="text-sm font-semibold text-[#F5F5F5]">{title}</h4>
        <div className="flex items-center gap-2">
          <Button variant="outline" size="sm" onClick={() => setShowRaw((s) => !s)}>
            {showRaw ? 'View Diagram' : 'View Mermaid Code'}
          </Button>
          <Button variant="secondary" size="sm" onClick={exportDiagram}>
            <Download className="h-3.5 w-3.5" /> Export .mmd
          </Button>
        </div>
      </div>

      {showRaw || !svg ? (
        <pre className="overflow-x-auto rounded border border-[#555555] bg-[#2A2A2A] p-3 font-mono text-xs text-[#C0C0C0]">
          {code}
        </pre>
      ) : (
        <div
          className="overflow-x-auto rounded border border-[#555555] bg-[#2A2A2A] p-4 flex justify-center"
          dangerouslySetInnerHTML={{ __html: svg }}
        />
      )}
    </div>
  );
}
