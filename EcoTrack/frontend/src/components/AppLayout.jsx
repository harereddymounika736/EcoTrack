import React, { useState } from 'react';
import { Link, NavLink, Outlet, useLocation, useNavigate } from 'react-router-dom';
import {
  Leaf,
  LayoutDashboard,
  Car,
  UtensilsCrossed,
  Zap,
  Sparkles,
  History,
  Award,
  Settings,
  LogOut,
  Menu,
  X,
  Plus,
} from 'lucide-react';
import { useAuth } from '../context/AuthContext';

const NAV_GROUPS = [
  {
    label: 'Overview',
    items: [
      { to: '/dashboard', label: 'Dashboard', icon: LayoutDashboard },
    ],
  },
  {
    label: 'Track Emissions',
    items: [
      { to: '/transport', label: 'Transportation', icon: Car },
      { to: '/food', label: 'Food Consumption', icon: UtensilsCrossed },
      { to: '/energy', label: 'Household Energy', icon: Zap },
    ],
  },
  {
    label: 'Insights',
    items: [
      { to: '/recommendations', label: 'AI Recommendations', icon: Sparkles },
      { to: '/history', label: 'Emission History', icon: History },
      { to: '/achievements', label: 'Achievements', icon: Award },
    ],
  },
  {
    label: 'Account',
    items: [
      { to: '/settings', label: 'Settings', icon: Settings },
    ],
  },
];

const PAGE_TITLES = {
  '/dashboard': { title: 'Dashboard', subtitle: 'Your personal carbon footprint overview' },
  '/transport': { title: 'Transportation Tracking', subtitle: 'Log cars, transit, flights, and green commutes' },
  '/food': { title: 'Food Tracking', subtitle: 'Measure meals with lifecycle emission factors' },
  '/energy': { title: 'Household Energy', subtitle: 'Monitor kWh consumption by regional power grid' },
  '/recommendations': { title: 'AI Recommendations', subtitle: 'Personalised sustainability coaching powered by Groq AI' },
  '/history': { title: 'Emission History', subtitle: 'Weekly & monthly trends, filters, and CSV export' },
  '/achievements': { title: 'Achievements', subtitle: 'Milestones, streaks, and eco badges' },
  '/settings': { title: 'Profile & Settings', subtitle: 'Budget target, electricity region & backend status' },
};

function SidebarContent({ user, onNavigate, onLogout }) {
  const initials = (user?.name || 'U')
    .split(' ')
    .map((p) => p[0])
    .slice(0, 2)
    .join('')
    .toUpperCase();

  return (
    <div className="flex h-full flex-col bg-white">
      {/* Brand header */}
      <div className="flex h-16 shrink-0 items-center justify-between border-b border-emerald-100 px-5">
        <Link to="/dashboard" onClick={onNavigate} className="flex items-center gap-2.5">
          <div className="flex h-9 w-9 items-center justify-center rounded-xl bg-gradient-to-br from-eco-500 to-emerald-700 text-white shadow-sm">
            <Leaf className="h-5 w-5" />
          </div>
          <div>
            <span className="block text-base font-extrabold leading-none tracking-tight text-slate-900">
              Eco<span className="text-eco-600">Track</span>
            </span>
            <span className="mt-0.5 block text-[10px] font-medium uppercase tracking-wider text-slate-400">
              Carbon Monitor
            </span>
          </div>
        </Link>
      </div>

      {/* Navigation groups */}
      <nav className="flex-1 space-y-5 overflow-y-auto px-3 py-5" aria-label="Sidebar navigation">
        {NAV_GROUPS.map((group) => (
          <div key={group.label}>
            <p className="mb-2 px-3 text-[11px] font-bold uppercase tracking-wider text-slate-400">
              {group.label}
            </p>
            <div className="space-y-1">
              {group.items.map(({ to, label, icon: Icon }) => (
                <NavLink
                  key={to}
                  to={to}
                  onClick={onNavigate}
                  className={({ isActive }) =>
                    `group flex items-center gap-3 rounded-xl px-3 py-2.5 text-sm font-medium transition ${
                      isActive
                        ? 'bg-eco-600 text-white shadow-sm'
                        : 'text-slate-600 hover:bg-eco-50 hover:text-eco-800'
                    }`
                  }
                >
                  {({ isActive }) => (
                    <>
                      <Icon
                        className={`h-4 w-4 shrink-0 ${
                          isActive ? 'text-white' : 'text-slate-400 group-hover:text-eco-600'
                        }`}
                      />
                      <span className="truncate">{label}</span>
                    </>
                  )}
                </NavLink>
              ))}
            </div>
          </div>
        ))}
      </nav>

      {/* User profile & logout footer */}
      <div className="shrink-0 border-t border-emerald-100 p-3">
        <div className="flex items-center gap-3 rounded-xl bg-eco-50/70 p-2.5">
          <div className="flex h-9 w-9 shrink-0 items-center justify-center rounded-lg bg-eco-600 text-xs font-bold text-white">
            {initials}
          </div>
          <div className="min-w-0 flex-1">
            <p className="truncate text-sm font-semibold text-slate-900">{user?.name}</p>
            <p className="truncate text-xs text-slate-500">{user?.email}</p>
          </div>
        </div>
        <button
          type="button"
          onClick={onLogout}
          className="mt-2 flex w-full items-center justify-center gap-2 rounded-xl border border-slate-200 bg-white px-3 py-2 text-xs font-semibold text-slate-600 transition hover:border-red-200 hover:bg-red-50 hover:text-red-600"
        >
          <LogOut className="h-3.5 w-3.5" />
          Log out
        </button>
      </div>
    </div>
  );
}

export default function AppLayout() {
  const { user, logout } = useAuth();
  const navigate = useNavigate();
  const location = useLocation();
  const [mobileOpen, setMobileOpen] = useState(false);

  const meta = PAGE_TITLES[location.pathname] || {
    title: 'EcoTrack',
    subtitle: 'Personal Carbon Footprint Monitoring',
  };

  const handleLogout = async () => {
    await logout();
    setMobileOpen(false);
    navigate('/');
  };

  return (
    <div className="flex min-h-screen bg-eco-50/40">
      {/* Desktop fixed sidebar */}
      <aside className="fixed inset-y-0 left-0 z-30 hidden w-64 border-r border-emerald-100 lg:block">
        <SidebarContent user={user} onLogout={handleLogout} />
      </aside>

      {/* Mobile slide-over drawer */}
      {mobileOpen && (
        <div className="fixed inset-0 z-50 lg:hidden">
          <div
            className="absolute inset-0 bg-slate-900/40 backdrop-blur-sm"
            onClick={() => setMobileOpen(false)}
          />
          <aside className="relative h-full w-72 max-w-[85vw] border-r border-emerald-100 shadow-2xl">
            <button
              type="button"
              onClick={() => setMobileOpen(false)}
              className="absolute right-3 top-4 rounded-lg p-1.5 text-slate-500 hover:bg-eco-50"
              aria-label="Close sidebar"
            >
              <X className="h-5 w-5" />
            </button>
            <SidebarContent
              user={user}
              onNavigate={() => setMobileOpen(false)}
              onLogout={handleLogout}
            />
          </aside>
        </div>
      )}

      {/* Main content area */}
      <div className="flex min-w-0 flex-1 flex-col lg:pl-64">
        {/* Sticky top bar */}
        <header className="sticky top-0 z-20 flex h-16 shrink-0 items-center justify-between gap-4 border-b border-emerald-100 bg-white/90 px-4 backdrop-blur-md sm:px-6 lg:px-8">
          <div className="flex min-w-0 items-center gap-3">
            <button
              type="button"
              onClick={() => setMobileOpen(true)}
              className="inline-flex items-center justify-center rounded-lg border border-slate-200 p-2 text-slate-600 hover:bg-eco-50 lg:hidden"
              aria-label="Open menu"
            >
              <Menu className="h-5 w-5" />
            </button>
            <div className="min-w-0">
              <h1 className="truncate text-base font-extrabold text-slate-900 sm:text-lg">
                {meta.title}
              </h1>
              <p className="hidden truncate text-xs text-slate-500 sm:block">{meta.subtitle}</p>
            </div>
          </div>

          <div className="flex shrink-0 items-center gap-2.5">
            {(user?.monthly_budget_kg != null || user?.daily_budget_kg != null) && (
              <span className="hidden rounded-full border border-emerald-200 bg-eco-50 px-3 py-1 text-xs font-semibold text-eco-700 md:inline-flex">
                {user?.budget_period === 'daily'
                  ? `Budget: ${Number(user.daily_budget_kg ?? 0).toFixed(1)} kg/day`
                  : `Budget: ${Number(user.monthly_budget_kg ?? 0).toFixed(0)} kg/mo`}
              </span>
            )}
            {location.pathname !== '/transport' && location.pathname !== '/food' && location.pathname !== '/energy' && (
              <Link to="/transport" className="eco-btn-primary py-2 text-xs sm:text-sm">
                <Plus className="h-4 w-4" />
                <span className="hidden sm:inline">Log Activity</span>
                <span className="sm:hidden">Log</span>
              </Link>
            )}
          </div>
        </header>

        {/* Active page content */}
        <main className="flex-1 p-4 sm:p-6 lg:p-8">
          <div className="mx-auto max-w-6xl">
            <Outlet />
          </div>
        </main>
      </div>
    </div>
  );
}
