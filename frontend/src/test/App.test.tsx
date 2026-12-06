import { describe, expect, it, vi } from 'vitest';
import { fireEvent, render, screen } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import { LandingPage } from '@/pages/LandingPage';
import { AnimatedAuthPage, LoginPage, RegisterPage } from '@/pages/AuthPages';
import { MentorLabPage } from '@/pages/MentorLabPage';
import Sidebar from '@/components/Sidebar';
import { AuthProvider } from '@/context/AuthContext';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { Button, Card, ProgressBar } from '@/components/ui/primitives';

function renderWithProviders(ui: React.ReactElement) {
  const qc = new QueryClient({ defaultOptions: { queries: { retry: false } } });
  return render(
    <QueryClientProvider client={qc}>
      <AuthProvider>
        <MemoryRouter>{ui}</MemoryRouter>
      </AuthProvider>
    </QueryClientProvider>,
  );
}

describe('Capstonex AI UI Components & Pages', () => {
  it('renders LandingPage with tagline and theme accent', () => {
    render(
      <MemoryRouter>
        <LandingPage />
      </MemoryRouter>,
    );
    expect(screen.getByText(/From Idea → Validation → Architecture/i)).toBeInTheDocument();
    expect(screen.getByText(/AI Project Discovery/i)).toBeInTheDocument();
  });

  it('renders Animated LoginPage with split-screen promo panel, password toggle, and Demo Mode', () => {
    const { container } = renderWithProviders(<LoginPage />);
    const loginPane = container.querySelector('.capx-pane-in') as HTMLElement;
    const signupPane = container.querySelector('.capx-pane-up') as HTMLElement;
    expect(loginPane).toHaveAttribute('aria-hidden', 'false');
    expect(signupPane).toHaveAttribute('aria-hidden', 'true');
    expect(document.getElementById('login-email')).toBeInTheDocument();
    const pwdInput = document.getElementById('login-password') as HTMLInputElement;
    expect(pwdInput.type).toBe('password');

    const toggleBtn = screen.getAllByRole('button', { name: /Show password/i })[0];
    fireEvent.click(toggleBtn);
    expect(pwdInput.type).toBe('text');

    expect(screen.getByText(/New to Capstonex\?/i)).toBeInTheDocument();
    expect(screen.getByText(/Student Demo/i)).toBeInTheDocument();
  });

  it('renders RegisterPage in signup mode with Welcome Back promo and role selection', () => {
    const { container } = renderWithProviders(<RegisterPage />);
    const loginPane = container.querySelector('.capx-pane-in') as HTMLElement;
    const signupPane = container.querySelector('.capx-pane-up') as HTMLElement;
    expect(loginPane).toHaveAttribute('aria-hidden', 'true');
    expect(signupPane).toHaveAttribute('aria-hidden', 'false');
    expect(document.getElementById('signup-name')).toBeInTheDocument();
    expect(document.getElementById('signup-role')).toBeInTheDocument();
    expect(screen.getByText(/Welcome Back!/i)).toBeInTheDocument();
  });

  it('switches smoothly between Login and Signup when reduced motion is preferred', () => {
    const matchMediaSpy = vi.fn().mockReturnValue({ matches: true });
    vi.stubGlobal('matchMedia', matchMediaSpy);

    const { container } = renderWithProviders(<AnimatedAuthPage initialMode="signin" />);
    const portal = container.querySelector('.capx-portal') as HTMLElement;
    expect(portal.dataset.mode).toBe('signin');

    const promoCreateBtn = container.querySelector('.capx-promo-in .capx-promo-cta') as HTMLButtonElement;
    fireEvent.click(promoCreateBtn);

    expect(portal.dataset.mode).toBe('signup');
    expect(portal.dataset.curtain).toBe('signup');
    vi.unstubAllGlobals();
  });

  it('renders UI primitives accurately', () => {
    const onClick = vi.fn();
    render(
      <Card>
        <Button onClick={onClick}>Launch</Button>
        <ProgressBar value={75} label="Profile" />
      </Card>,
    );
    expect(screen.getByText('Launch')).toBeInTheDocument();
    expect(screen.getByText('75%')).toBeInTheDocument();
  });

  it('renders MentorLabPage human helpdesk request form', () => {
    renderWithProviders(<MentorLabPage />);
    expect(screen.getByText(/Mentor Lab — Direct Helpdesk/i)).toBeInTheDocument();
    expect(screen.getByText(/Send Problem Request to Mentor/i)).toBeInTheDocument();
    expect(screen.getByRole('button', { name: /Send Request to Mentor/i })).toBeInTheDocument();
  });

  it('renders collapsible grouped Sidebar, expands groups, collapses to icon-only, and navigates', () => {
    const onNavigate = vi.fn();
    const { container } = render(
      <MemoryRouter>
        <Sidebar
          activePath="/kanban"
          userRole="STUDENT"
          userName="Aarav Sharma"
          unreadNotifications={2}
          onNavigate={onNavigate}
        />
      </MemoryRouter>,
    );

    // Group containing active route (/kanban) starts expanded
    const execGroupBtn = screen.getByRole('button', { name: /Project Execution/i });
    expect(execGroupBtn).toHaveAttribute('aria-expanded', 'true');

    // Only Kanban Board has active class inside submenu
    const kanbanBtn = screen.getByRole('button', { name: /Kanban Board/i });
    expect(kanbanBtn).toHaveClass('active');

    // Expand Quality & Security independently and click Cybersecurity
    const qualBtn = screen.getByRole('button', { name: /Quality & Security/i });
    expect(qualBtn).toHaveAttribute('aria-expanded', 'false');
    fireEvent.click(qualBtn);
    expect(qualBtn).toHaveAttribute('aria-expanded', 'true');

    fireEvent.click(screen.getByRole('button', { name: /Cybersecurity/i }));
    expect(onNavigate).toHaveBeenCalledWith('/security');

    // Collapse to icon-only mode and verify tooltip titles
    const collapseBtn = screen.getByRole('button', { name: /Collapse sidebar/i });
    fireEvent.click(collapseBtn);
    const aside = container.querySelector('.cx-sidebar') as HTMLElement;
    expect(aside).toHaveClass('collapsed');
    expect(screen.getByTitle('Dashboard')).toBeInTheDocument();
  });
});
