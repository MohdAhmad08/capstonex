import { AnimatedAuthPage } from '@/components/auth/AnimatedAuthPage';

export { AnimatedAuthPage };

export function LoginPage() {
  return <AnimatedAuthPage initialMode="signin" />;
}

export function RegisterPage() {
  return <AnimatedAuthPage initialMode="signup" />;
}
