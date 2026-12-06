import { ArrowLeft, ArrowRight } from 'lucide-react';

export type AuthMode = 'signin' | 'signup';

interface AuthenticationToggleProps {
  targetMode: AuthMode;
  label: string;
  onToggle: (nextMode: AuthMode) => void;
  variant?: 'promo' | 'link' | 'tab';
  active?: boolean;
  disabled?: boolean;
  direction?: 'forward' | 'back' | 'none';
}

export function AuthenticationToggle({
  targetMode,
  label,
  onToggle,
  variant = 'promo',
  active = false,
  disabled = false,
  direction = 'forward',
}: AuthenticationToggleProps) {
  if (variant === 'link') {
    return (
      <button
        type="button"
        className="capx-link-btn"
        disabled={disabled}
        onClick={() => onToggle(targetMode)}
      >
        {label}
      </button>
    );
  }

  if (variant === 'tab') {
    return (
      <button
        type="button"
        role="tab"
        aria-selected={active}
        disabled={disabled}
        onClick={() => onToggle(targetMode)}
        className={`rounded-lg py-2 text-xs font-semibold transition-colors ${
          active
            ? 'bg-[#6A528F] text-white shadow-sm'
            : 'text-[#4C4757] hover:text-[#141218]'
        }`}
      >
        {label}
      </button>
    );
  }

  return (
    <button
      type="button"
      className="capx-promo-cta"
      disabled={disabled}
      onClick={() => onToggle(targetMode)}
    >
      {direction === 'back' && <ArrowLeft className="h-4 w-4" />}
      <span>{label}</span>
      {direction === 'forward' && <ArrowRight className="h-4 w-4" />}
    </button>
  );
}
