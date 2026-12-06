import { useEffect, useRef, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { useForm } from 'react-hook-form';
import { zodResolver } from '@hookform/resolvers/zod';
import { z } from 'zod';
import { AlertCircle, ArrowRight, CheckCircle2, Eye, EyeOff, Loader2 } from 'lucide-react';
import { apiRequest } from '@/api/client';
import { useAuth } from '@/context/AuthContext';
import { AuthenticationToggle, type AuthMode } from '@/components/auth/AuthenticationToggle';

const loginSchema = z.object({
  email: z.string().email('Enter a valid email address'),
  password: z.string().min(1, 'Password is required'),
});

type LoginValues = z.infer<typeof loginSchema>;

interface LoginFormProps {
  isActive: boolean;
  isLeaving: boolean;
  onSwitchMode: (next: AuthMode) => void;
}

export function LoginForm({ isActive, isLeaving, onSwitchMode }: LoginFormProps) {
  const { login } = useAuth();
  const navigate = useNavigate();
  const sectionRef = useRef<HTMLElement | null>(null);
  const [showPassword, setShowPassword] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [demoNotice, setDemoNotice] = useState<string | null>(null);
  const [seeding, setSeeding] = useState(false);

  const {
    register,
    handleSubmit,
    setValue,
    formState: { errors, isSubmitting },
  } = useForm<LoginValues>({ resolver: zodResolver(loginSchema) });

  useEffect(() => {
    if (sectionRef.current) {
      sectionRef.current.inert = !isActive;
    }
  }, [isActive]);

  const onSubmit = async (values: LoginValues) => {
    setError(null);
    try {
      await login(values.email, values.password);
      navigate('/dashboard');
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Login failed');
    }
  };

  const handleSeedDemo = async (email: string, password: string) => {
    setSeeding(true);
    setError(null);
    try {
      await apiRequest('/auth/demo-seed', { method: 'POST' });
      setValue('email', email, { shouldValidate: true });
      setValue('password', password, { shouldValidate: true });
      setDemoNotice(`Demo credentials loaded for ${email}. Click Sign In to enter.`);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to initialize demo accounts');
    } finally {
      setSeeding(false);
    }
  };

  return (
    <section
      ref={sectionRef}
      aria-hidden={!isActive}
      className={`capx-pane capx-pane-in ${isLeaving ? 'is-leaving' : ''}`}
    >
      <h1 className="capx-title">Sign In</h1>
      <p className="capx-sub">Enter your Capstonex AI account details to continue.</p>

      {error && (
        <div
          role="alert"
          className="mb-3 flex items-start gap-2 rounded-lg border border-[#E10600]/40 bg-[#E10600]/10 p-2.5 text-xs text-[#9E0B07]"
        >
          <AlertCircle className="mt-0.5 h-4 w-4 shrink-0 text-[#E10600]" />
          <span>{error}</span>
        </div>
      )}

      {demoNotice && (
        <div
          role="status"
          className="mb-3 flex items-start gap-2 rounded-lg border border-[#3DBB78]/50 bg-[#3DBB78]/10 p-2.5 text-xs text-[#19613B]"
        >
          <CheckCircle2 className="mt-0.5 h-4 w-4 shrink-0 text-[#3DBB78]" />
          <span>{demoNotice}</span>
        </div>
      )}

      <form onSubmit={handleSubmit(onSubmit)} className="capx-form" noValidate>
        <div>
          <label htmlFor="login-email" className="capx-label">
            Email
          </label>
          <input
            id="login-email"
            type="email"
            autoComplete="email"
            placeholder="student@university.edu"
            className="capx-input"
            aria-invalid={!!errors.email}
            {...register('email')}
          />
          {errors.email && (
            <p className="mt-1 text-xs text-[#E10600]">{errors.email.message}</p>
          )}
        </div>

        <div>
          <label htmlFor="login-password" className="capx-label">
            Password
          </label>
          <div className="capx-input-wrap">
            <input
              id="login-password"
              type={showPassword ? 'text' : 'password'}
              autoComplete="current-password"
              placeholder="Enter your password"
              className="capx-input capx-input-has-toggle"
              aria-invalid={!!errors.password}
              {...register('password')}
            />
            <button
              type="button"
              onClick={() => setShowPassword((prev) => !prev)}
              className="capx-eye-btn"
              aria-label={showPassword ? 'Hide password' : 'Show password'}
              aria-pressed={showPassword}
            >
              {showPassword ? <EyeOff className="h-4 w-4" /> : <Eye className="h-4 w-4" />}
            </button>
          </div>
          {errors.password && (
            <p className="mt-1 text-xs text-[#E10600]">{errors.password.message}</p>
          )}
        </div>

        <button type="submit" className="capx-btn-primary" disabled={isSubmitting}>
          {isSubmitting ? (
            <>
              <Loader2 className="h-4 w-4 animate-spin" />
              <span>Signing In...</span>
            </>
          ) : (
            <>
              <span>Sign In</span>
              <ArrowRight className="h-4 w-4" />
            </>
          )}
        </button>
      </form>

      <div className="mt-4 border-t border-[#E4DDEC] pt-3 space-y-2">
        <div className="flex items-center justify-between">
          <span className="text-[11px] font-semibold uppercase tracking-wider text-[#5C556B]">
            Demo Mode Accounts
          </span>
          <span className="rounded bg-[#F2EFF7] px-2 py-0.5 text-[10px] font-medium text-[#6A528F]">
            Dev Seed
          </span>
        </div>
        <div className="grid grid-cols-2 gap-1.5">
          <button
            type="button"
            disabled={seeding}
            onClick={() => handleSeedDemo('student.demo@capstonex.ai', 'DemoPass123!')}
            className="rounded-lg border border-[#DFDAE8] bg-[#F8F7FA] px-2.5 py-1.5 text-xs font-medium text-[#2B2635] hover:border-[#6A528F] hover:bg-[#F2EFF7] transition-colors disabled:opacity-50"
          >
            Student Demo
          </button>
          <button
            type="button"
            disabled={seeding}
            onClick={() => handleSeedDemo('faculty.demo@capstonex.ai', 'DemoPass123!')}
            className="rounded-lg border border-[#DFDAE8] bg-[#F8F7FA] px-2.5 py-1.5 text-xs font-medium text-[#2B2635] hover:border-[#6A528F] hover:bg-[#F2EFF7] transition-colors disabled:opacity-50"
          >
            Faculty Demo
          </button>
          <button
            type="button"
            disabled={seeding}
            onClick={() => handleSeedDemo('mentor.demo@capstonex.ai', 'DemoPass123!')}
            className="rounded-lg border border-[#DFDAE8] bg-[#F8F7FA] px-2.5 py-1.5 text-xs font-medium text-[#2B2635] hover:border-[#6A528F] hover:bg-[#F2EFF7] transition-colors disabled:opacity-50"
          >
            Mentor Demo
          </button>
          <button
            type="button"
            disabled={seeding}
            onClick={() => handleSeedDemo('admin.demo@capstonex.ai', 'AdminPass123!')}
            className="rounded-lg border border-[#DFDAE8] bg-[#F8F7FA] px-2.5 py-1.5 text-xs font-medium text-[#2B2635] hover:border-[#6A528F] hover:bg-[#F2EFF7] transition-colors disabled:opacity-50"
          >
            Admin Demo
          </button>
        </div>
      </div>

      <p className="capx-foot">
        New to Capstonex AI?{' '}
        <AuthenticationToggle
          targetMode="signup"
          label="Create Account"
          variant="link"
          onToggle={onSwitchMode}
        />
      </p>
    </section>
  );
}
