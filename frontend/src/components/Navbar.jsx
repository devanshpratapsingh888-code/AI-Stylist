import { useState, useEffect } from 'react';
import { Link, useLocation, useNavigate } from 'react-router-dom';
import {
  Sparkles,
  Shirt,
  Plus,
  Shuffle,
  BookOpen,
  Bookmark,
  Menu,
  X,
  AlertTriangle,
  LogIn,
  LogOut,
} from 'lucide-react';
import { useSavedLooks } from '../context/SavedLooksContext';
import { useAuth } from '../context/AuthContext';
import { API_BASE_URL } from '../constants';

const NAV_ITEMS = [
  { path: '/stylist', label: 'AI Stylist', icon: Sparkles },
  { path: '/wardrobe', label: 'Wardrobe', icon: Shirt },
  { path: '/upload', label: 'Add Item', icon: Plus },
  { path: '/recommend', label: 'Outfit Matcher', icon: Shuffle },
  { path: '/catalog', label: 'Catalog', icon: BookOpen },
  { path: '/saved', label: 'Saved', icon: Bookmark },
];

export default function Navbar() {
  const location = useLocation();
  const navigate = useNavigate();
  const { savedLooks } = useSavedLooks();
  const { isAuthenticated, user, logout } = useAuth();
  const [mobileMenuOpen, setMobileMenuOpen] = useState(false);
  const [apiError, setApiError] = useState(false);

  const handleLogout = async () => {
    await logout();
    navigate('/login');
  };

  useEffect(() => {
    setMobileMenuOpen(false);
  }, [location.pathname]);

  useEffect(() => {
    let active = true;
    const checkApi = async () => {
      try {
        const res = await fetch(`${API_BASE_URL}/`, { method: 'GET' });
        if (active) setApiError(!res.ok);
      } catch {
        if (active) setApiError(true);
      }
    };
    checkApi();
    const interval = setInterval(checkApi, 30000);
    return () => {
      active = false;
      clearInterval(interval);
    };
  }, []);

  const isCurrentActive = (path) => {
    if (path === '/stylist' && (location.pathname === '/' || location.pathname === '/stylist')) {
      return true;
    }
    return location.pathname === path;
  };

  return (
    <header className="sticky top-0 z-40 bg-surface border-b border-border">
      <div className="app-container">
        <div className="flex items-center justify-between h-16 gap-4">
          {/* Brand wordmark */}
          <Link
            to="/stylist"
            className="flex items-center gap-2.5 min-h-[44px] shrink-0"
          >
            <span className="w-8 h-8 rounded-[8px] bg-primary text-surface flex items-center justify-center font-serif font-semibold text-lg">
              F
            </span>
            <span className="font-serif font-semibold text-xl text-ink tracking-tight">
              FitSense
            </span>
          </Link>

          {/* Desktop Navigation */}
          <nav aria-label="Primary" className="hidden lg:flex items-center gap-1">
            {NAV_ITEMS.map((item) => {
              const active = isCurrentActive(item.path);
              const Icon = item.icon;
              const isSavedItem = item.path === '/saved';

              return (
                <Link
                  key={item.path}
                  to={item.path}
                  aria-current={active ? 'page' : undefined}
                  className={`relative min-h-[44px] px-3.5 py-2 rounded-[8px] text-sm font-medium inline-flex items-center gap-2 transition-colors whitespace-nowrap ${
                    active
                      ? 'bg-primary text-surface'
                      : 'text-ink-muted hover:text-ink hover:bg-surface-muted'
                  }`}
                >
                  <Icon
                    className={`w-4 h-4 shrink-0 ${
                      active ? 'text-accent' : 'text-ink-muted'
                    }`}
                  />
                  <span>{item.label}</span>
                  {isSavedItem && savedLooks.length > 0 && (
                    <span
                      className={`px-1.5 py-0.5 rounded-[8px] text-xs font-medium tabular-nums ${
                        active
                          ? 'bg-surface/15 text-surface'
                          : 'bg-surface-muted text-ink'
                      }`}
                    >
                      {savedLooks.length}
                    </span>
                  )}
                </Link>
              );
            })}
          </nav>

          {/* Right side: only show AI status when something is wrong + mobile menu button */}
          <div className="flex items-center gap-2">
            {apiError && (
              <div
                role="status"
                className="inline-flex items-center gap-1.5 min-h-[36px] px-3 py-1 rounded-[8px] bg-danger-soft border border-danger-border text-danger text-xs font-medium"
                title="Cannot reach the FitSense backend API on port 8000"
              >
                <AlertTriangle className="w-3.5 h-3.5 shrink-0" />
                <span className="hidden sm:inline">Backend offline</span>
              </div>
            )}

            {isAuthenticated ? (
              <div className="hidden lg:flex items-center gap-2">
                <span className="text-xs text-ink-muted max-w-[140px] truncate" title={user?.email}>
                  {user?.email}
                </span>
                <button
                  type="button"
                  onClick={handleLogout}
                  className="min-h-[44px] px-3 py-2 rounded-[8px] border border-border bg-surface text-sm font-medium text-ink hover:bg-surface-muted inline-flex items-center gap-1.5 transition-colors"
                >
                  <LogOut className="w-4 h-4 text-ink-muted" />
                  <span>Log out</span>
                </button>
              </div>
            ) : (
              <Link
                to="/login"
                className="hidden lg:inline-flex min-h-[44px] px-3.5 py-2 rounded-[8px] border border-border bg-surface text-sm font-medium text-ink hover:bg-surface-muted items-center gap-1.5 transition-colors"
              >
                <LogIn className="w-4 h-4 text-ink-muted" />
                <span>Sign in</span>
              </Link>
            )}

            <button
              type="button"
              onClick={() => setMobileMenuOpen((v) => !v)}
              className="lg:hidden w-11 h-11 rounded-[8px] border border-border bg-surface text-ink hover:bg-surface-muted flex items-center justify-center transition-colors"
              aria-label="Toggle navigation menu"
              aria-expanded={mobileMenuOpen}
            >
              {mobileMenuOpen ? <X className="w-5 h-5" /> : <Menu className="w-5 h-5" />}
            </button>
          </div>
        </div>
      </div>

      {/* Mobile / Tablet Navigation Drawer */}
      {mobileMenuOpen && (
        <nav
          aria-label="Mobile primary"
          className="lg:hidden border-t border-border bg-surface px-4 py-3 space-y-1"
        >
          {NAV_ITEMS.map((item) => {
            const active = isCurrentActive(item.path);
            const Icon = item.icon;
            const isSavedItem = item.path === '/saved';

            return (
              <Link
                key={item.path}
                to={item.path}
                aria-current={active ? 'page' : undefined}
                className={`min-h-[44px] px-3 py-2 rounded-[8px] text-sm font-medium flex items-center justify-between transition-colors ${
                  active
                    ? 'bg-primary text-surface'
                    : 'text-ink hover:bg-surface-muted'
                }`}
              >
                <span className="flex items-center gap-3">
                  <Icon
                    className={`w-4 h-4 ${active ? 'text-accent' : 'text-ink-muted'}`}
                  />
                  <span>{item.label}</span>
                </span>
                {isSavedItem && savedLooks.length > 0 && (
                  <span
                    className={`px-2 py-0.5 rounded-[8px] text-xs font-medium tabular-nums ${
                      active ? 'bg-surface/15 text-surface' : 'bg-surface-muted text-ink'
                    }`}
                  >
                    {savedLooks.length}
                  </span>
                )}
              </Link>
            );
          })}

          <div className="pt-2 mt-2 border-t border-border">
            {isAuthenticated ? (
              <button
                type="button"
                onClick={handleLogout}
                className="w-full min-h-[44px] px-3 py-2 rounded-[8px] text-sm font-medium text-ink hover:bg-surface-muted flex items-center justify-between transition-colors"
              >
                <span className="flex items-center gap-3">
                  <LogOut className="w-4 h-4 text-ink-muted" />
                  <span>Log out</span>
                </span>
                <span className="text-xs text-ink-muted truncate max-w-[160px]">{user?.email}</span>
              </button>
            ) : (
              <Link
                to="/login"
                className="min-h-[44px] px-3 py-2 rounded-[8px] text-sm font-medium text-ink hover:bg-surface-muted flex items-center gap-3 transition-colors"
              >
                <LogIn className="w-4 h-4 text-ink-muted" />
                <span>Sign in</span>
              </Link>
            )}
          </div>
        </nav>
      )}
    </header>
  );
}
