import { useEffect, useRef, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { useForm } from 'react-hook-form';
import { zodResolver } from '@hookform/resolvers/zod';
import { z } from 'zod';
import { AlertCircle, ArrowRight, Eye, EyeOff, Loader2 } from 'lucide-react';
import { useAuth } from '@/context/AuthContext';
import { AuthenticationToggle, type AuthMode } from '@/components/auth/AuthenticationToggle';

const signupSchema = z.object({
  full_name: z.string().min(2, 'Full name must be at least 2 characters'),
  email: z.string().email('Enter a valid email address'),
  password: z
    .string()
    .min(8, 'Password must be at least 8 characters')
    .regex(/[A-Za-z]/, 'Must include at least one letter')
    .regex(/[0-9]/, 'Must include at least one number'),
  role: z.enum(['STUDENT', 'TEAM_MEMBER', 'FACULTY', 'MENTOR']),
});

type SignupValues = z.infer<typeof signupSchema>;

interface SignupFormProps {
  isActive: boolean;
  isLeaving: boolean;
  onSwitchMode: (next: AuthMode) => void;
}

export function SignupForm({ isActive, isLeaving, onSwitchMode }: SignupFormProps) {
  const { register: registerUser } = useAuth();
  const navigate = useNavigate();
  const sectionRef = useRef<HTMLElement | null>(null);
  const [showPassword, setShowPassword] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const {
    register,
    handleSubmit,
    formState: { errors, isSubmitting },
  } = useForm<SignupValues>({
    resolver: zodResolver(signupSchema),
    defaultValues: { role: 'STUDENT' },
  });

  useEffect(() => {
    if (sectionRef.current) {
      sectionRef.current.inert = !isActive;
    }
  }, [isActive]);

  const onSubmit = async (values: SignupValues) => {
    setError(null);
    try {
      await registerUser(values.full_name, values.email, values.password, values.role);
      navigate('/dashboard');
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Registration failed');
    }
  };

  return (
    <section
      ref={sectionRef}
      aria-hidden={!isActive}
      className={`capx-pane capx-pane-up ${isLeaving ? 'is-leaving' : ''}`}
    >
      <h1 className="capx-title">Create Account</h1>
      <p className="capx-sub">Start your Capstonex AI engineering lifecycle workspace.</p>

      {error && (
        <div
          role="alert"
          className="mb-3 flex items-start gap-2 rounded-lg border border-[#E10600]/40 bg-[#E10600]/10 p-2.5 text-xs text-[#9E0B07]"
        >
          <AlertCircle className="mt-0.5 h-4 w-4 shrink-0 text-[#E10600]" />
          <span>{error}</span>
        </div>
      )}

      <form onSubmit={handleSubmit(onSubmit)} className="capx-form" noValidate>
        <div>
          <label htmlFor="signup-name" className="capx-label">
            Full Name
          </label>
          <input
            id="signup-name"
            type="text"
            autoComplete="name"
            placeholder="Aarav Sharma"
            className="capx-input"
            aria-invalid={!!errors.full_name}
            {...register('full_name')}
          />
          {errors.full_name && (
            <p className="mt-1 text-xs text-[#E10600]">{errors.full_name.message}</p>
          )}
        </div>

        <div>
          <label htmlFor="signup-email" className="capx-label">
            Email
          </label>
          <input
            id="signup-email"
            type="email"
            autoComplete="email"
            placeholder="aarav@university.edu"
            className="capx-input"
            aria-invalid={!!errors.email}
            {...register('email')}
          />
          {errors.email && (
            <p className="mt-1 text-xs text-[#E10600]">{errors.email.message}</p>
          )}
        </div>

        <div>
          <label htmlFor="signup-password" className="capx-label">
            Password
          </label>
          <div className="capx-input-wrap">
            <input
              id="signup-password"
              type={showPassword ? 'text' : 'password'}
              autoComplete="new-password"
              placeholder="Min 8 chars, letters + numbers"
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

        <div>
          <label htmlFor="signup-role" className="capx-label">
            Role
          </label>
          <select id="signup-role" className="capx-input" {...register('role')}>
            <option value="STUDENT">Student (Capstone Owner)</option>
            <option value="TEAM_MEMBER">Team Member</option>
            <option value="FACULTY">Faculty Advisor</option>
            <option value="MENTOR">Technical Mentor</option>
          </select>
        </div>

        <button type="submit" className="capx-btn-primary" disabled={isSubmitting}>
          {isSubmitting ? (
            <>
              <Loader2 className="h-4 w-4 animate-spin" />
              <span>Creating Account...</span>
            </>
          ) : (
            <>
              <span>Create Account</span>
              <ArrowRight className="h-4 w-4" />
            </>
          )}
        </button>
      </form>

      <p className="capx-foot">
        Already registered?{' '}
        <AuthenticationToggle
          targetMode="signin"
          label="Sign In"
          variant="link"
          onToggle={onSwitchMode}
        />
      </p>
    </section>
  );
}
