import React from 'react';
import { AlertCircle, CheckCircle2, Info, Loader2 } from 'lucide-react';
import { cn } from '@/lib/utils';

interface ButtonProps extends React.ButtonHTMLAttributes<HTMLButtonElement> {
  variant?: 'primary' | 'secondary' | 'ghost' | 'danger' | 'outline';
  size?: 'sm' | 'md' | 'lg';
  loading?: boolean;
}

export function Button({
  variant = 'primary',
  size = 'md',
  loading = false,
  className,
  children,
  disabled,
  ...props
}: ButtonProps) {
  const variants: Record<string, string> = {
    primary: 'bg-[#E10600] hover:bg-[#FF2520] text-white border border-[#E10600]',
    secondary: 'bg-[#414141] hover:bg-[#4B4B4B] text-[#F5F5F5] border border-[#555555]',
    outline: 'bg-transparent hover:bg-[#383838] text-[#C0C0C0] hover:text-[#F5F5F5] border border-[#555555]',
    ghost: 'bg-transparent hover:bg-[#383838] text-[#C0C0C0] hover:text-[#F5F5F5] border border-transparent',
    danger: 'bg-[#E10600]/20 hover:bg-[#E10600] text-[#F5F5F5] border border-[#E10600]',
  };
  const sizes: Record<string, string> = {
    sm: 'px-3 py-1.5 text-xs',
    md: 'px-4 py-2 text-sm',
    lg: 'px-5 py-2.5 text-base',
  };
  return (
    <button
      disabled={disabled || loading}
      className={cn(
        'inline-flex items-center justify-center gap-2 rounded-md font-medium transition-colors duration-150 focus:outline-none focus:ring-2 focus:ring-[#E10600]/60 disabled:opacity-50 disabled:cursor-not-allowed',
        variants[variant],
        sizes[size],
        className,
      )}
      {...props}
    >
      {loading && <Loader2 className="h-4 w-4 animate-spin" />}
      {children}
    </button>
  );
}

export function Card({
  className,
  children,
  elevated = false,
}: {
  className?: string;
  children: React.ReactNode;
  elevated?: boolean;
}) {
  return (
    <div
      className={cn(
        'rounded-lg border border-[#555555] p-5 shadow-sm',
        elevated ? 'bg-[#414141]' : 'bg-[#383838]',
        className,
      )}
    >
      {children}
    </div>
  );
}

export function Badge({
  children,
  variant = 'neutral',
  className,
}: {
  children: React.ReactNode;
  variant?: 'neutral' | 'red' | 'success' | 'warning' | 'silver';
  className?: string;
}) {
  const styles: Record<string, string> = {
    neutral: 'bg-[#414141] text-[#C0C0C0] border-[#555555]',
    silver: 'bg-[#333333] text-[#C0C0C0] border-[#C0C0C0]/40',
    red: 'bg-[#E10600]/20 text-[#FF6B66] border-[#E10600]/60',
    success: 'bg-[#3DBB78]/15 text-[#3DBB78] border-[#3DBB78]/50',
    warning: 'bg-[#F0B429]/15 text-[#F0B429] border-[#F0B429]/50',
  };
  return (
    <span
      className={cn(
        'inline-flex items-center gap-1 rounded px-2 py-0.5 text-xs font-medium border',
        styles[variant],
        className,
      )}
    >
      {children}
    </span>
  );
}

export const Input = React.forwardRef<
  HTMLInputElement,
  React.InputHTMLAttributes<HTMLInputElement> & { label?: string; error?: string }
>(({ label, error, className, id, ...props }, ref) => {
  const inputId = id || label?.toLowerCase().replace(/\s+/g, '-');
  return (
    <div className="space-y-1.5">
      {label && (
        <label htmlFor={inputId} className="block text-xs font-medium uppercase tracking-wider text-[#C0C0C0]">
          {label}
        </label>
      )}
      <input
        ref={ref}
        id={inputId}
        className={cn(
          'w-full rounded-md border border-[#555555] bg-[#2A2A2A] px-3 py-2 text-sm text-[#F5F5F5] placeholder-[#888888] focus:border-[#E10600] focus:outline-none',
          className,
        )}
        {...props}
      />
      {error && <p className="text-xs text-[#FF6B66]">{error}</p>}
    </div>
  );
});
Input.displayName = 'Input';

export const Textarea = React.forwardRef<
  HTMLTextAreaElement,
  React.TextareaHTMLAttributes<HTMLTextAreaElement> & { label?: string; error?: string }
>(({ label, error, className, id, ...props }, ref) => {
  const inputId = id || label?.toLowerCase().replace(/\s+/g, '-');
  return (
    <div className="space-y-1.5">
      {label && (
        <label htmlFor={inputId} className="block text-xs font-medium uppercase tracking-wider text-[#C0C0C0]">
          {label}
        </label>
      )}
      <textarea
        ref={ref}
        id={inputId}
        className={cn(
          'w-full rounded-md border border-[#555555] bg-[#2A2A2A] px-3 py-2 text-sm text-[#F5F5F5] placeholder-[#888888] focus:border-[#E10600] focus:outline-none',
          className,
        )}
        {...props}
      />
      {error && <p className="text-xs text-[#FF6B66]">{error}</p>}
    </div>
  );
});
Textarea.displayName = 'Textarea';

export const Select = React.forwardRef<
  HTMLSelectElement,
  React.SelectHTMLAttributes<HTMLSelectElement> & { label?: string }
>(({ label, className, id, children, ...props }, ref) => {
  const inputId = id || label?.toLowerCase().replace(/\s+/g, '-');
  return (
    <div className="space-y-1.5">
      {label && (
        <label htmlFor={inputId} className="block text-xs font-medium uppercase tracking-wider text-[#C0C0C0]">
          {label}
        </label>
      )}
      <select
        ref={ref}
        id={inputId}
        className={cn(
          'w-full rounded-md border border-[#555555] bg-[#2A2A2A] px-3 py-2 text-sm text-[#F5F5F5] focus:border-[#E10600] focus:outline-none',
          className,
        )}
        {...props}
      >
        {children}
      </select>
    </div>
  );
});
Select.displayName = 'Select';

export function ProgressBar({ value, label }: { value: number; label?: string }) {
  const clamped = Math.max(0, Math.min(100, value));
  return (
    <div className="space-y-1">
      {label && (
        <div className="flex justify-between text-xs text-[#C0C0C0]">
          <span>{label}</span>
          <span className="font-mono text-[#F5F5F5]">{clamped}%</span>
        </div>
      )}
      <div className="h-2 w-full overflow-hidden rounded-full bg-[#2A2A2A] border border-[#555555]">
        <div
          className="h-full bg-[#E10600] transition-all duration-300"
          style={{ width: `${clamped}%` }}
        />
      </div>
    </div>
  );
}

export function Tabs({
  tabs,
  active,
  onChange,
}: {
  tabs: Array<{ id: string; label: string }>;
  active: string;
  onChange: (id: string) => void;
}) {
  return (
    <div className="flex flex-wrap gap-1 border-b border-[#555555] pb-2">
      {tabs.map((tab) => {
        const isActive = tab.id === active;
        return (
          <button
            key={tab.id}
            type="button"
            onClick={() => onChange(tab.id)}
            className={cn(
              'rounded-md px-3.5 py-1.5 text-sm font-medium transition-colors',
              isActive
                ? 'bg-[#E10600] text-white'
                : 'text-[#C0C0C0] hover:bg-[#414141] hover:text-[#F5F5F5]',
            )}
          >
            {tab.label}
          </button>
        );
      })}
    </div>
  );
}

export function Modal({
  open,
  title,
  onClose,
  children,
}: {
  open: boolean;
  title: string;
  onClose: () => void;
  children: React.ReactNode;
}) {
  if (!open) return null;
  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/70 p-4">
      <div className="w-full max-w-lg rounded-lg border border-[#555555] bg-[#333333] p-6 shadow-xl">
        <div className="mb-4 flex items-center justify-between border-b border-[#555555] pb-3">
          <h3 className="text-lg font-semibold text-[#F5F5F5]">{title}</h3>
          <button
            type="button"
            onClick={onClose}
            className="rounded px-2 py-1 text-sm text-[#C0C0C0] hover:bg-[#414141] hover:text-white"
          >
            ✕
          </button>
        </div>
        {children}
      </div>
    </div>
  );
}

export function EmptyState({
  icon: Icon = Info,
  title,
  description,
  action,
}: {
  icon?: React.ComponentType<{ className?: string }>;
  title: string;
  description: string;
  action?: React.ReactNode;
}) {
  return (
    <Card className="flex flex-col items-center justify-center py-12 text-center">
      <Icon className="mb-3 h-10 w-10 text-[#C0C0C0]" />
      <h3 className="text-base font-semibold text-[#F5F5F5]">{title}</h3>
      <p className="mt-1 max-w-md text-sm text-[#C0C0C0]">{description}</p>
      {action && <div className="mt-4">{action}</div>}
    </Card>
  );
}

export function LoadingSkeleton({ rows = 3 }: { rows?: number }) {
  return (
    <div className="space-y-3">
      {Array.from({ length: rows }).map((_, idx) => (
        <div key={idx} className="h-16 animate-pulse rounded-lg border border-[#555555] bg-[#383838]" />
      ))}
    </div>
  );
}

export function ErrorBanner({ message }: { message?: string | null }) {
  if (!message) return null;
  return (
    <div className="flex items-start gap-2.5 rounded-md border border-[#E10600] bg-[#E10600]/15 p-3 text-sm text-[#F5F5F5]">
      <AlertCircle className="mt-0.5 h-4 w-4 shrink-0 text-[#E10600]" />
      <span>{message}</span>
    </div>
  );
}

export function SuccessBanner({ message }: { message?: string | null }) {
  if (!message) return null;
  return (
    <div className="flex items-start gap-2.5 rounded-md border border-[#3DBB78]/60 bg-[#3DBB78]/15 p-3 text-sm text-[#F5F5F5]">
      <CheckCircle2 className="mt-0.5 h-4 w-4 shrink-0 text-[#3DBB78]" />
      <span>{message}</span>
    </div>
  );
}
