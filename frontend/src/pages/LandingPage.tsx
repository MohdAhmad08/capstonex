import { Link } from 'react-router-dom';
import {
  ArrowRight,
  Bot,
  Compass,
  FileSearch,
  GitBranch,
  Kanban,
  Layers,
  ShieldAlert,
  Users,
} from 'lucide-react';
import { Button, Card, Badge } from '@/components/ui/primitives';

export function LandingPage() {
  const pillars = [
    { icon: Compass, title: 'AI Project Discovery', desc: 'Generate personalized capstone proposals grounded in your skills, domain, timeline, and research goals.' },
    { icon: FileSearch, title: 'Evidence & Research Engine', desc: 'Validate against public GitHub repositories, OpenAlex papers, and arXiv preprints with zero fabricated citations.' },
    { icon: Layers, title: 'Architecture & MVP Scope', desc: 'Synthesize system components, API contracts, database ERDs, Mermaid diagrams, and constrained MoSCoW MVPs.' },
    { icon: Kanban, title: 'Team & Kanban Execution', desc: 'Collaborate in real time over WebSockets with drag-and-drop tasks, milestone approvals, and adaptive roadmaps.' },
    { icon: ShieldAlert, title: 'Cybersecurity Assessment', desc: 'Run structured threat modeling across 12 AppSec domains and local Bandit static analysis with remediation tracking.' },
    { icon: Bot, title: 'Mentor Lab Helpdesk', desc: 'Send technical or project problems directly to faculty and mentors and receive threaded replies from their portal.' },
  ];

  return (
    <div className="min-h-screen bg-[#2A2A2A] text-[#F5F5F5] flex flex-col">
      <header className="border-b border-[#555555] bg-[#333333]">
        <div className="max-w-7xl mx-auto px-6 py-4 flex items-center justify-between">
          <Link to="/" className="flex items-center gap-2.5">
            <div className="h-8 w-8 rounded bg-[#E10600] flex items-center justify-center font-bold text-white text-sm">CX</div>
            <span className="font-bold text-lg tracking-tight">CAPSTONEX <span className="text-[#E10600]">AI</span></span>
          </Link>
          <nav className="hidden md:flex items-center gap-6 text-sm text-[#C0C0C0]">
            <Link to="/features" className="hover:text-white">Features</Link>
            <Link to="/about" className="hover:text-white">About</Link>
            <Link to="/login" className="hover:text-white">Sign In</Link>
            <Link to="/register">
              <Button size="sm">Get Started</Button>
            </Link>
          </nav>
          <div className="flex md:hidden items-center gap-2">
            <Link to="/login"><Button variant="secondary" size="sm">Sign In</Button></Link>
          </div>
        </div>
      </header>

      <main className="flex-1">
        <section className="border-b border-[#555555] bg-[#2A2A2A] py-20 px-6">
          <div className="max-w-5xl mx-auto text-center space-y-6">
            <Badge variant="red" className="mx-auto">Engineering Capstone Lifecycle Platform</Badge>
            <h1 className="text-4xl md:text-5xl font-bold tracking-tight text-[#F5F5F5] leading-tight">
              From Idea → Validation → Architecture → Implementation → Mentorship
            </h1>
            <p className="text-lg text-[#C0C0C0] max-w-3xl mx-auto">
              Capstonex AI unifies evidence-driven ideation, multi-criteria project evaluation, Mermaid system design,
              real-time Kanban execution, cybersecurity auditing, and faculty mentorship in one dark engineering workspace.
            </p>
            <div className="flex flex-wrap items-center justify-center gap-4 pt-2">
              <Link to="/register">
                <Button size="lg">
                  Launch Workspace <ArrowRight className="h-4 w-4" />
                </Button>
              </Link>
              <Link to="/login">
                <Button variant="secondary" size="lg">
                  Sign In / Demo Mode
                </Button>
              </Link>
            </div>
          </div>
        </section>

        <section className="max-w-7xl mx-auto px-6 py-16 space-y-10">
          <div className="text-center space-y-2">
            <h2 className="text-2xl font-bold text-[#F5F5F5]">Integrated Capstone Engineering Modules</h2>
            <p className="text-sm text-[#C0C0C0]">Built for Students, Team Members, Faculty Advisors, Industry Mentors, and Administrators.</p>
          </div>
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-5">
            {pillars.map((p) => {
              const Icon = p.icon;
              return (
                <Card key={p.title} className="space-y-3 hover:border-[#C0C0C0]/60 transition-colors">
                  <div className="h-10 w-10 rounded-md bg-[#414141] border border-[#555555] flex items-center justify-center">
                    <Icon className="h-5 w-5 text-[#E10600]" />
                  </div>
                  <h3 className="text-base font-semibold text-[#F5F5F5]">{p.title}</h3>
                  <p className="text-sm text-[#C0C0C0] leading-relaxed">{p.desc}</p>
                </Card>
              );
            })}
          </div>
        </section>
      </main>

      <footer className="border-t border-[#555555] bg-[#333333] py-6 px-6 text-center text-xs text-[#C0C0C0]">
        Capstonex AI — Industrial Minimalism Engineering Platform · Charcoal #2A2A2A / Silver #C0C0C0 / Red #E10600
      </footer>
    </div>
  );
}

export function AboutPage() {
  return (
    <div className="min-h-screen bg-[#2A2A2A] text-[#F5F5F5]">
      <header className="border-b border-[#555555] bg-[#333333] px-6 py-4 flex items-center justify-between">
        <Link to="/" className="font-bold text-lg">CAPSTONEX <span className="text-[#E10600]">AI</span></Link>
        <div className="flex gap-3">
          <Link to="/features"><Button variant="ghost" size="sm">Features</Button></Link>
          <Link to="/login"><Button size="sm">Sign In</Button></Link>
        </div>
      </header>
      <div className="max-w-4xl mx-auto px-6 py-14 space-y-6">
        <Badge variant="red">About Capstonex AI</Badge>
        <h1 className="text-3xl font-bold">Engineering Rigor for Academic Capstones</h1>
        <p className="text-[#C0C0C0] leading-relaxed">
          Capstonex AI addresses the fragmented workflow of university engineering capstones. Instead of juggling
          disconnected docs, spreadsheets, chatbots, and issue trackers, teams work through a verifiable lifecycle:
          profiling technical skills, generating and comparing candidate ideas with transparent heuristic rubrics,
          validating against live GitHub, OpenAlex, and arXiv sources, designing system architecture, managing
          dependencies, running security audits, and collaborating directly with faculty and mentors.
        </p>
        <Card className="space-y-3">
          <h2 className="text-lg font-semibold">Core Honesty & Verification Principles</h2>
          <ul className="list-disc pl-5 text-sm text-[#C0C0C0] space-y-1.5">
            <li>Heuristic scores are explicitly labeled separately from empirical ML benchmarks.</li>
            <li>Evidence validation retrieves live metadata and never fabricates citations or repositories.</li>
            <li>Security scans report only tools actually executed on the environment.</li>
            <li>Adaptive roadmap proposals never silently overwrite your baseline schedule.</li>
          </ul>
        </Card>
      </div>
    </div>
  );
}

export function FeaturesPage() {
  const groups = [
    { icon: Compass, title: 'Discovery & Evaluation', items: ['Profile-driven AI ideation', '10-criteria weighted rubric', '2–5 candidate visual comparison'] },
    { icon: FileSearch, title: 'Evidence & Research', items: ['GitHub, OpenAlex, arXiv connectors', 'Semantic TF-IDF / Transformer similarity', 'Source-grounded vs AI gap analysis'] },
    { icon: Layers, title: 'Planning & Architecture', items: ['System, Data Flow & ERD Mermaid diagrams', 'Constrained MoSCoW MVP scope', 'Dependency-aware adaptive roadmaps'] },
    { icon: Users, title: 'Collaboration & Mentorship', items: ['Team invite codes & RBAC roles', 'Realtime WebSocket Kanban board', 'Faculty milestone approvals & feedback'] },
    { icon: GitBranch, title: 'GitHub & Risk Analytics', items: ['Live repo commits, PRs, issues, branches', 'Rule-based schedule/tech/team risk scoring', 'Role-scoped operational dashboards'] },
    { icon: ShieldAlert, title: 'Platform & AppSec', items: ['Argon2id + rotating JWT refresh auth', 'Threat modeling + local Bandit execution', 'Immutable admin audit logs'] },
  ];
  return (
    <div className="min-h-screen bg-[#2A2A2A] text-[#F5F5F5]">
      <header className="border-b border-[#555555] bg-[#333333] px-6 py-4 flex items-center justify-between">
        <Link to="/" className="font-bold text-lg">CAPSTONEX <span className="text-[#E10600]">AI</span></Link>
        <div className="flex gap-3">
          <Link to="/about"><Button variant="ghost" size="sm">About</Button></Link>
          <Link to="/register"><Button size="sm">Create Account</Button></Link>
        </div>
      </header>
      <div className="max-w-6xl mx-auto px-6 py-14 space-y-8">
        <div className="space-y-2">
          <Badge variant="red">Platform Capabilities</Badge>
          <h1 className="text-3xl font-bold">End-to-End Lifecycle Feature Matrix</h1>
        </div>
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-5">
          {groups.map((g) => {
            const Icon = g.icon;
            return (
              <Card key={g.title} className="space-y-3">
                <div className="flex items-center gap-2.5">
                  <Icon className="h-5 w-5 text-[#E10600]" />
                  <h2 className="text-base font-semibold">{g.title}</h2>
                </div>
                <ul className="space-y-1.5 text-sm text-[#C0C0C0]">
                  {g.items.map((item) => (
                    <li key={item}>• {item}</li>
                  ))}
                </ul>
              </Card>
            );
          })}
        </div>
      </div>
    </div>
  );
}
