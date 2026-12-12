import { useEffect, useState } from 'react';
import { useLocation, useNavigate } from 'react-router-dom';
import { AlertCircle, Lock } from 'lucide-react';
import { Button } from '../components/ui';
import { useAuth } from '../context/AuthContext';
import { useToast } from '../context/ToastContext';

export default function LoginPage() {
  const { isAuthenticated, sessionExpired, login, register, clearSessionExpired } = useAuth();
  const { addToast } = useToast();
  const navigate = useNavigate();
  const location = useLocation();

  const [mode, setMode] = useState('login');
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [error, setError] = useState('');
  const [submitting, setSubmitting] = useState(false);

  const redirectTo = location.state?.from || '/wardrobe';

  useEffect(() => {
    if (isAuthenticated) {
      navigate(redirectTo, { replace: true });
    }
  }, [isAuthenticated, navigate, redirectTo]);

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError('');
    clearSessionExpired();
    setSubmitting(true);
    try {
      if (mode === 'login') {
        await login(email, password);
        addToast('Signed in.', 'success');
      } else {
        await register(email, password);
        addToast('Account created.', 'success');
      }
      navigate(redirectTo, { replace: true });
    } catch (err) {
      setError(err.message || 'Authentication failed.');
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="page-shell">
      <div className="max-w-md mx-auto py-8">
        <div className="rounded-[14px] bg-surface border border-border p-6 sm:p-8 shadow-subtle space-y-6">
          <div className="space-y-2">
            <div className="w-10 h-10 rounded-[8px] bg-primary/10 text-primary flex items-center justify-center">
              <Lock className="w-5 h-5" />
            </div>
            <h1 className="font-serif text-[28px] leading-tight text-ink">
              {mode === 'login' ? 'Sign in to FitSense' : 'Create your account'}
            </h1>
            <p className="text-sm text-ink-muted">
              {mode === 'login'
                ? 'Access your personal wardrobe, outfit matcher, and saved preferences.'
                : 'Start building your private wardrobe and outfit pairings.'}
            </p>
          </div>

          {sessionExpired && (
            <div
              role="alert"
              className="rounded-[8px] border border-danger-border bg-danger-soft px-3.5 py-2.5 text-sm text-danger flex items-start gap-2"
            >
              <AlertCircle className="w-4 h-4 shrink-0 mt-0.5" />
              <span>Your session has expired. Please sign in again to continue.</span>
            </div>
          )}

          {error && (
            <div
              role="alert"
              className="rounded-[8px] border border-danger-border bg-danger-soft px-3.5 py-2.5 text-sm text-danger flex items-start gap-2"
            >
              <AlertCircle className="w-4 h-4 shrink-0 mt-0.5" />
              <span>{error}</span>
            </div>
          )}

          <div className="grid grid-cols-2 gap-2 p-1 rounded-[8px] bg-surface-muted border border-border">
            <button
              type="button"
              onClick={() => {
                setMode('login');
                setError('');
              }}
              className={`min-h-[40px] rounded-[6px] text-sm font-medium transition-colors ${
                mode === 'login' ? 'bg-surface text-ink shadow-subtle' : 'text-ink-muted hover:text-ink'
              }`}
            >
              Sign in
            </button>
            <button
              type="button"
              onClick={() => {
                setMode('register');
                setError('');
              }}
              className={`min-h-[40px] rounded-[6px] text-sm font-medium transition-colors ${
                mode === 'register' ? 'bg-surface text-ink shadow-subtle' : 'text-ink-muted hover:text-ink'
              }`}
            >
              Create account
            </button>
          </div>

          <form onSubmit={handleSubmit} className="space-y-4">
            <div className="space-y-1.5">
              <label htmlFor="auth-email" className="block text-sm font-medium text-ink">
                Email
              </label>
              <input
                id="auth-email"
                type="email"
                required
                autoComplete="email"
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                placeholder="you@example.com"
                className="w-full min-h-[44px] px-3.5 rounded-[8px] border border-border bg-surface text-ink text-sm focus:outline-none focus:ring-2 focus:ring-primary/30"
              />
            </div>

            <div className="space-y-1.5">
              <label htmlFor="auth-password" className="block text-sm font-medium text-ink">
                Password
              </label>
              <input
                id="auth-password"
                type="password"
                required
                minLength={6}
                autoComplete={mode === 'login' ? 'current-password' : 'new-password'}
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                placeholder="At least 6 characters"
                className="w-full min-h-[44px] px-3.5 rounded-[8px] border border-border bg-surface text-ink text-sm focus:outline-none focus:ring-2 focus:ring-primary/30"
              />
            </div>

            <Button type="submit" disabled={submitting} className="w-full justify-center">
              {submitting
                ? 'Please wait...'
                : mode === 'login'
                ? 'Sign in'
                : 'Create account'}
            </Button>
          </form>
        </div>
      </div>
    </div>
  );
}
