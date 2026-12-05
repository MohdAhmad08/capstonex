import { useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { useForm } from 'react-hook-form';
import { zodResolver } from '@hookform/resolvers/zod';
import { z } from 'zod';
import { apiRequest } from '@/api/client';
import { useAuth } from '@/context/AuthContext';
import { Button, Card, ErrorBanner, Input, Select, SuccessBanner, Badge } from '@/components/ui/primitives';

const loginSchema = z.object({
  email: z.string().email('Enter a valid email address'),
  password: z.string().min(1, 'Password is required'),
});

type LoginValues = z.infer<typeof loginSchema>;

export function LoginPage() {
  const { login } = useAuth();
  const navigate = useNavigate();
  const [error, setError] = useState<string | null>(null);
  const [demoNotice, setDemoNotice] = useState<string | null>(null);
  const [seeding, setSeeding] = useState(false);

  const {
    register,
    handleSubmit,
    setValue,
    formState: { errors, isSubmitting },
  } = useForm<LoginValues>({ resolver: zodResolver(loginSchema) });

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
      setValue('email', email);
      setValue('password', password);
      setDemoNotice(`Demo Mode credentials loaded for ${email}. Click Sign In to enter.`);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to initialize demo accounts');
    } finally {
      setSeeding(false);
    }
  };

  return (
    <div className="min-h-screen bg-[#2A2A2A] flex items-center justify-center px-4 py-10">
      <div className="w-full max-w-md space-y-5">
        <div className="text-center space-y-1">
          <Link to="/" className="inline-flex items-center gap-2">
            <div className="h-8 w-8 rounded bg-[#E10600] flex items-center justify-center font-bold text-white text-sm">CX</div>
            <span className="font-bold text-xl">CAPSTONEX <span className="text-[#E10600]">AI</span></span>
          </Link>
          <p className="text-sm text-[#C0C0C0]">Sign in to your engineering workspace</p>
        </div>

        <Card className="space-y-4">
          <ErrorBanner message={error} />
          <SuccessBanner message={demoNotice} />
          <form onSubmit={handleSubmit(onSubmit)} className="space-y-4">
            <Input
              label="Email"
              type="email"
              placeholder="student@university.edu"
              error={errors.email?.message}
              {...register('email')}
            />
            <Input
              label="Password"
              type="password"
              placeholder="••••••••"
              error={errors.password?.message}
              {...register('password')}
            />
            <Button type="submit" className="w-full" loading={isSubmitting}>
              Sign In
            </Button>
          </form>

          <div className="border-t border-[#555555] pt-4 space-y-2.5">
            <div className="flex items-center justify-between">
              <span className="text-xs font-semibold uppercase tracking-wider text-[#C0C0C0]">Demo Mode Accounts</span>
              <Badge variant="warning">Sample Dev Credentials</Badge>
            </div>
            <div className="grid grid-cols-2 gap-2">
              <Button
                type="button"
                variant="secondary"
                size="sm"
                loading={seeding}
                onClick={() => handleSeedDemo('student.demo@capstonex.ai', 'DemoPass123!')}
              >
                Student Demo
              </Button>
              <Button
                type="button"
                variant="secondary"
                size="sm"
                loading={seeding}
                onClick={() => handleSeedDemo('faculty.demo@capstonex.ai', 'DemoPass123!')}
              >
                Faculty Demo
              </Button>
              <Button
                type="button"
                variant="secondary"
                size="sm"
                loading={seeding}
                onClick={() => handleSeedDemo('mentor.demo@capstonex.ai', 'DemoPass123!')}
              >
                Mentor Demo
              </Button>
              <Button
                type="button"
                variant="secondary"
                size="sm"
                loading={seeding}
                onClick={() => handleSeedDemo('admin.demo@capstonex.ai', 'AdminPass123!')}
              >
                Admin Demo
              </Button>
            </div>
          </div>

          <p className="text-center text-xs text-[#C0C0C0]">
            New to Capstonex AI?{' '}
            <Link to="/register" className="text-[#E10600] hover:underline font-medium">
              Create an account
            </Link>
          </p>
        </Card>
      </div>
    </div>
  );
}

const registerSchema = z.object({
  full_name: z.string().min(2, 'Full name must be at least 2 characters'),
  email: z.string().email('Enter a valid email address'),
  password: z
    .string()
    .min(8, 'Password must be at least 8 characters')
    .regex(/[A-Za-z]/, 'Must include a letter')
    .regex(/[0-9]/, 'Must include a number'),
  role: z.enum(['STUDENT', 'TEAM_MEMBER', 'FACULTY', 'MENTOR']),
});

type RegisterValues = z.infer<typeof registerSchema>;

export function RegisterPage() {
  const { register: registerUser } = useAuth();
  const navigate = useNavigate();
  const [error, setError] = useState<string | null>(null);

  const {
    register,
    handleSubmit,
    formState: { errors, isSubmitting },
  } = useForm<RegisterValues>({
    resolver: zodResolver(registerSchema),
    defaultValues: { role: 'STUDENT' },
  });

  const onSubmit = async (values: RegisterValues) => {
    setError(null);
    try {
      await registerUser(values.full_name, values.email, values.password, values.role);
      navigate('/dashboard');
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Registration failed');
    }
  };

  return (
    <div className="min-h-screen bg-[#2A2A2A] flex items-center justify-center px-4 py-10">
      <div className="w-full max-w-md space-y-5">
        <div className="text-center space-y-1">
          <Link to="/" className="inline-flex items-center gap-2">
            <div className="h-8 w-8 rounded bg-[#E10600] flex items-center justify-center font-bold text-white text-sm">CX</div>
            <span className="font-bold text-xl">CAPSTONEX <span className="text-[#E10600]">AI</span></span>
          </Link>
          <p className="text-sm text-[#C0C0C0]">Create your capstone account</p>
        </div>

        <Card className="space-y-4">
          <ErrorBanner message={error} />
          <form onSubmit={handleSubmit(onSubmit)} className="space-y-4">
            <Input
              label="Full Name"
              placeholder="Aarav Sharma"
              error={errors.full_name?.message}
              {...register('full_name')}
            />
            <Input
              label="Email"
              type="email"
              placeholder="aarav@university.edu"
              error={errors.email?.message}
              {...register('email')}
            />
            <Input
              label="Password"
              type="password"
              placeholder="Min 8 chars, letters + numbers"
              error={errors.password?.message}
              {...register('password')}
            />
            <Select label="Role" {...register('role')}>
              <option value="STUDENT">Student (Capstone Owner)</option>
              <option value="TEAM_MEMBER">Team Member</option>
              <option value="FACULTY">Faculty Advisor</option>
              <option value="MENTOR">Technical Mentor</option>
            </Select>
            <Button type="submit" className="w-full" loading={isSubmitting}>
              Register & Enter Workspace
            </Button>
          </form>
          <p className="text-center text-xs text-[#C0C0C0]">
            Already registered?{' '}
            <Link to="/login" className="text-[#E10600] hover:underline font-medium">
              Sign in
            </Link>
          </p>
        </Card>
      </div>
    </div>
  );
}
