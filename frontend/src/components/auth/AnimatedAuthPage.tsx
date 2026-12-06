import { useEffect, useRef, useState } from 'react';
import { Link } from 'react-router-dom';
import { ArrowLeft } from 'lucide-react';
import { AuthenticationToggle, type AuthMode } from '@/components/auth/AuthenticationToggle';
import { LoginForm } from '@/components/auth/LoginForm';
import { PromotionalPanel } from '@/components/auth/PromotionalPanel';
import { SignupForm } from '@/components/auth/SignupForm';
import '@/components/auth/animated-auth.css';

interface AnimatedAuthPageProps {
  initialMode?: AuthMode;
}

export function AnimatedAuthPage({ initialMode = 'signin' }: AnimatedAuthPageProps) {
  const [mode, setMode] = useState<AuthMode>(initialMode);
  const [curtain, setCurtain] = useState<AuthMode>(initialMode);
  const [leavingMode, setLeavingMode] = useState<AuthMode | null>(null);
  const [isTransitioning, setIsTransitioning] = useState(false);
  const timerRef = useRef<ReturnType<typeof setTimeout> | null>(null);

  useEffect(() => {
    setMode(initialMode);
    setCurtain(initialMode);
    setLeavingMode(null);
    setIsTransitioning(false);
  }, [initialMode]);

  useEffect(() => {
    return () => {
      if (timerRef.current) clearTimeout(timerRef.current);
    };
  }, []);

  const switchMode = (nextMode: AuthMode) => {
    if (isTransitioning || nextMode === mode) return;

    const prefersReducedMotion =
      typeof window !== 'undefined' &&
      typeof window.matchMedia === 'function' &&
      window.matchMedia('(prefers-reduced-motion: reduce)').matches;

    if (prefersReducedMotion) {
      setCurtain(nextMode);
      setMode(nextMode);
      return;
    }

    setIsTransitioning(true);
    setLeavingMode(mode);
    setCurtain(nextMode);

    timerRef.current = setTimeout(() => {
      setLeavingMode(null);
      setMode(nextMode);
      setIsTransitioning(false);
    }, 580);
  };

  return (
    <div className="capx-auth-shell">
      <div className="w-full max-w-[880px] mb-4 flex items-center justify-between px-1">
        <Link to="/" className="inline-flex items-center gap-2.5 text-[#141218] hover:opacity-80">
          <div className="h-8 w-8 rounded-md bg-[#E10600] flex items-center justify-center font-bold text-white text-sm">
            CX
          </div>
          <span className="font-bold text-lg tracking-tight">
            CAPSTONEX <span className="text-[#E10600]">AI</span>
          </span>
        </Link>
        <Link
          to="/"
          className="inline-flex items-center gap-1.5 text-xs font-medium text-[#4C4757] hover:text-[#141218]"
        >
          <ArrowLeft className="h-3.5 w-3.5" /> Back to Home
        </Link>
      </div>

      <main className="capx-portal" data-mode={mode} data-curtain={curtain}>
        <div className="capx-mobile-toggle" role="tablist" aria-label="Authentication mode">
          <AuthenticationToggle
            targetMode="signin"
            label="Sign In"
            variant="tab"
            active={mode === 'signin'}
            disabled={isTransitioning}
            onToggle={switchMode}
          />
          <AuthenticationToggle
            targetMode="signup"
            label="Create Account"
            variant="tab"
            active={mode === 'signup'}
            disabled={isTransitioning}
            onToggle={switchMode}
          />
        </div>

        <LoginForm
          isActive={mode === 'signin'}
          isLeaving={leavingMode === 'signin'}
          onSwitchMode={switchMode}
        />

        <SignupForm
          isActive={mode === 'signup'}
          isLeaving={leavingMode === 'signup'}
          onSwitchMode={switchMode}
        />

        <div className="capx-curtain" aria-hidden="true" />

        <PromotionalPanel
          panelFor="signin"
          isActive={mode === 'signin'}
          isLeaving={leavingMode === 'signin'}
          disabled={isTransitioning}
          onToggle={switchMode}
        />

        <PromotionalPanel
          panelFor="signup"
          isActive={mode === 'signup'}
          isLeaving={leavingMode === 'signup'}
          disabled={isTransitioning}
          onToggle={switchMode}
        />
      </main>
    </div>
  );
}
