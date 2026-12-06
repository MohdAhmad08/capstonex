import { useEffect, useRef } from 'react';
import { AuthenticationToggle, type AuthMode } from '@/components/auth/AuthenticationToggle';

interface PromotionalPanelProps {
  panelFor: AuthMode;
  isActive: boolean;
  isLeaving: boolean;
  disabled?: boolean;
  onToggle: (nextMode: AuthMode) => void;
}

export function PromotionalPanel({
  panelFor,
  isActive,
  isLeaving,
  disabled = false,
  onToggle,
}: PromotionalPanelProps) {
  const asideRef = useRef<HTMLElement | null>(null);

  useEffect(() => {
    if (asideRef.current) {
      asideRef.current.inert = !isActive;
    }
  }, [isActive]);

  const isSigninPanel = panelFor === 'signin';

  return (
    <aside
      ref={asideRef}
      aria-hidden={!isActive}
      className={`capx-promo ${isSigninPanel ? 'capx-promo-in' : 'capx-promo-up'} ${
        isLeaving ? 'is-leaving' : ''
      }`}
    >
      <div className="mb-4 inline-flex items-center gap-2 rounded-full bg-white/15 px-3 py-1 text-xs font-semibold tracking-wide text-white">
        <span className="h-2 w-2 rounded-full bg-[#E10600]" />
        CAPSTONEX AI
      </div>

      {isSigninPanel ? (
        <>
          <h2 className="capx-promo-title">New to Capstonex?</h2>
          <p className="capx-promo-copy">
            Launch your engineering capstone workspace—validate ideas against real literature,
            design system architecture, and collaborate with mentors.
          </p>
          <AuthenticationToggle
            targetMode="signup"
            label="Create Account"
            variant="promo"
            direction="forward"
            disabled={disabled || !isActive}
            onToggle={onToggle}
          />
        </>
      ) : (
        <>
          <h2 className="capx-promo-title">Welcome Back!</h2>
          <p className="capx-promo-copy">
            Sign in to continue tracking milestones, Kanban tasks, security assessments, and
            mentor feedback across your active capstone.
          </p>
          <AuthenticationToggle
            targetMode="signin"
            label="Sign In"
            variant="promo"
            direction="back"
            disabled={disabled || !isActive}
            onToggle={onToggle}
          />
        </>
      )}
    </aside>
  );
}
