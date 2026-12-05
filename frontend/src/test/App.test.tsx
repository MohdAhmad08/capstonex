import { describe, expect, it, vi } from 'vitest';
import { render, screen } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import { LandingPage } from '@/pages/LandingPage';
import { LoginPage, RegisterPage } from '@/pages/AuthPages';
import { MentorLabPage } from '@/pages/MentorLabPage';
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

  it('renders LoginPage with Demo Mode controls and email/password inputs', () => {
    renderWithProviders(<LoginPage />);
    expect(screen.getByLabelText(/Email/i)).toBeInTheDocument();
    expect(screen.getByLabelText(/Password/i)).toBeInTheDocument();
    expect(screen.getByText(/Student Demo/i)).toBeInTheDocument();
  });

  it('renders RegisterPage with role selection', () => {
    renderWithProviders(<RegisterPage />);
    expect(screen.getByLabelText(/Full Name/i)).toBeInTheDocument();
    expect(screen.getByLabelText(/Role/i)).toBeInTheDocument();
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
});
