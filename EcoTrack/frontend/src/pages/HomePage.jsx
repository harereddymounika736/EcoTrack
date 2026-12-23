import React from 'react';
import { Link } from 'react-router-dom';
import {
  Leaf,
  Car,
  UtensilsCrossed,
  Zap,
  Sparkles,
  BarChart3,
  Award,
  ShieldCheck,
  ArrowRight,
  CheckCircle2,
  Database,
} from 'lucide-react';
import { useAuth } from '../context/AuthContext';

const FEATURES = [
  {
    icon: Car,
    title: 'Transportation Tracking',
    desc: 'Log cars (petrol, diesel, hybrid, EV), motorcycles, buses, trains, metro, flights, and zero-carbon commutes.',
  },
  {
    icon: UtensilsCrossed,
    title: 'Food Consumption',
    desc: 'Measure meals in grams or kg using full supply-chain lifecycle factors across 24 common food products.',
  },
  {
    icon: Zap,
    title: 'Household Electricity',
    desc: 'Track kWh usage with regional grid factors for India (CEA), the US (EPA), and the UK (DESNZ).',
  },
  {
    icon: Sparkles,
    title: 'Groq AI Coach',
    desc: 'Receive tailored sustainability action plans generated from your real logged emission data.',
  },
  {
    icon: BarChart3,
    title: 'Weekly & Monthly Analytics',
    desc: 'Interactive Recharts visualizations showing trends, category breakdowns, and monthly budget status.',
  },
  {
    icon: Award,
    title: 'Achievement Badges',
    desc: 'Stay motivated with real milestones, consecutive eco streaks, and an Eco Warrior badge.',
  },
];

const SOURCES = [
  {
    name: 'UK DESNZ / DEFRA (2024)',
    scope: 'Transportation & UK Grid Electricity',
    note: 'Official government conversion factors for cars, transit, rail, flights (with RF), and electricity.',
  },
  {
    name: 'Poore & Nemecek (2018) / Our World in Data',
    scope: 'Food Supply-Chain Lifecycle',
    note: 'Peer-reviewed meta-analysis covering farming, land use change, processing, transport, and retail.',
  },
  {
    name: 'India CEA v20.0 (FY 2023–24)',
    scope: 'Indian Electricity Grid',
    note: 'All-India weighted average emission factor of 0.727 kg CO₂/kWh including renewable generation.',
  },
  {
    name: 'US EPA eGRID & Carbon Interface API',
    scope: 'US Grid & Optional Live Estimates',
    note: 'Documented benchmark plus optional live Carbon Interface API v1 integration for supported queries.',
  },
];

export default function HomePage() {
  const { user } = useAuth();

  return (
    <div>
      {/* Hero section */}
      <section className="relative overflow-hidden border-b border-emerald-100 bg-gradient-to-b from-white via-eco-50/70 to-white">
        <div className="pointer-events-none absolute -right-24 -top-24 h-80 w-80 rounded-full bg-eco-200/40 blur-3xl" />
        <div className="pointer-events-none absolute -left-24 bottom-0 h-72 w-72 rounded-full bg-teal-100/50 blur-3xl" />

        <div className="relative mx-auto grid max-w-7xl items-center gap-12 px-4 py-16 sm:px-6 md:py-24 lg:grid-cols-2 lg:px-8">
          <div>
            <span className="inline-flex items-center gap-2 rounded-full border border-emerald-200 bg-white px-3.5 py-1.5 text-xs font-semibold text-eco-700 shadow-sm">
              <Leaf className="h-3.5 w-3.5" />
              AI-Powered Sustainability Monitoring
            </span>

            <h1 className="mt-5 text-4xl font-extrabold leading-tight tracking-tight text-slate-900 sm:text-5xl">
              Understand Your Carbon Footprint.{' '}
              <span className="text-eco-600">Act With Clarity.</span>
            </h1>

            <p className="mt-5 max-w-xl text-base leading-relaxed text-slate-600 sm:text-lg">
              EcoTrack helps you measure everyday emissions from transport, food, and
              household electricity using documented scientific factors — then turns your
              data into personalised AI sustainability recommendations.
            </p>

            <div className="mt-8 flex flex-wrap items-center gap-3">
              <Link to={user ? '/dashboard' : '/register'} className="eco-btn-primary px-6 py-3">
                {user ? 'Open My Dashboard' : 'Start Tracking Free'}
                <ArrowRight className="h-4 w-4" />
              </Link>
              {!user && (
                <Link to="/login" className="eco-btn-secondary px-6 py-3">
                  Log in
                </Link>
              )}
            </div>

            <div className="mt-8 flex flex-wrap items-center gap-x-6 gap-y-2 text-xs font-medium text-slate-600">
              <span className="inline-flex items-center gap-1.5">
                <CheckCircle2 className="h-4 w-4 text-eco-600" />
                Documented Emission Factors
              </span>
              <span className="inline-flex items-center gap-1.5">
                <ShieldCheck className="h-4 w-4 text-eco-600" />
                API Keys Protected on Backend
              </span>
              <span className="inline-flex items-center gap-1.5">
                <Database className="h-4 w-4 text-eco-600" />
                Firebase Firestore Ready
              </span>
            </div>
          </div>

          {/* Preview visual card */}
          <div className="eco-card relative p-6 sm:p-8">
            <div className="flex items-center justify-between border-b border-slate-100 pb-4">
              <div>
                <p className="text-xs font-semibold uppercase tracking-wider text-slate-400">
                  Sample Monthly Snapshot
                </p>
                <p className="mt-1 text-2xl font-extrabold text-slate-900">142.6 kg CO₂e</p>
              </div>
              <span className="rounded-full bg-emerald-50 px-3 py-1 text-xs font-semibold text-eco-700">
                57% of budget
              </span>
            </div>

            <div className="mt-5 space-y-4">
              {[
                { label: 'Transportation', pct: 48, kg: '68.4 kg', color: 'bg-eco-500' },
                { label: 'Food Consumption', pct: 29, kg: '41.3 kg', color: 'bg-teal-500' },
                { label: 'Household Electricity', pct: 23, kg: '32.9 kg', color: 'bg-amber-500' },
              ].map((row) => (
                <div key={row.label}>
                  <div className="mb-1.5 flex items-center justify-between text-xs font-semibold">
                    <span className="text-slate-700">{row.label}</span>
                    <span className="text-slate-900">{row.kg}</span>
                  </div>
                  <div className="h-2.5 w-full overflow-hidden rounded-full bg-slate-100">
                    <div
                      className={`h-full rounded-full ${row.color}`}
                      style={{ width: `${row.pct}%` }}
                    />
                  </div>
                </div>
              ))}
            </div>

            <div className="mt-6 rounded-xl border border-emerald-100 bg-eco-50 p-4">
              <div className="flex items-center gap-2 text-xs font-bold text-eco-800">
                <Sparkles className="h-4 w-4" />
                EcoTrack AI Insight
              </div>
              <p className="mt-1.5 text-xs leading-relaxed text-eco-900/80">
                Switching 2 weekly solo petrol commutes to metro rail could cut approximately{' '}
                <strong>18.5 kg CO₂e</strong> this month while moving you closer to the{' '}
                <strong>Green Commuter</strong> badge.
              </p>
            </div>
          </div>
        </div>
      </section>

      {/* Features */}
      <section id="features" className="mx-auto max-w-7xl px-4 py-16 sm:px-6 lg:px-8">
        <div className="mx-auto max-w-2xl text-center">
          <p className="text-xs font-bold uppercase tracking-widest text-eco-600">
            Everything You Need
          </p>
          <h2 className="mt-2 text-3xl font-extrabold tracking-tight text-slate-900">
            Built for Real Sustainability Insights
          </h2>
          <p className="mt-3 text-sm text-slate-600 sm:text-base">
            A complete full-stack web app combining React, Flask REST APIs, Firebase Firestore,
            a documented Python calculation engine, and Groq AI.
          </p>
        </div>

        <div className="mt-12 grid gap-6 sm:grid-cols-2 lg:grid-cols-3">
          {FEATURES.map(({ icon: Icon, title, desc }) => (
            <div key={title} className="eco-card p-6 transition hover:-translate-y-0.5">
              <div className="flex h-11 w-11 items-center justify-center rounded-xl bg-eco-50 text-eco-700">
                <Icon className="h-5 w-5" />
              </div>
              <h3 className="mt-4 text-base font-bold text-slate-900">{title}</h3>
              <p className="mt-2 text-sm leading-relaxed text-slate-600">{desc}</p>
            </div>
          ))}
        </div>
      </section>

      {/* Scientific sources */}
      <section id="methodology" className="border-y border-emerald-100 bg-white">
        <div className="mx-auto max-w-7xl px-4 py-16 sm:px-6 lg:px-8">
          <div className="mx-auto max-w-2xl text-center">
            <p className="text-xs font-bold uppercase tracking-widest text-eco-600">
              Transparent Methodology
            </p>
            <h2 className="mt-2 text-3xl font-extrabold tracking-tight text-slate-900">
              Zero Invented Emission Factors
            </h2>
            <p className="mt-3 text-sm text-slate-600">
              Every calculation records its exact factor, unit, method, and authoritative source.
            </p>
          </div>

          <div className="mt-10 grid gap-5 sm:grid-cols-2">
            {SOURCES.map((source) => (
              <div
                key={source.name}
                className="rounded-2xl border border-emerald-100 bg-eco-50/40 p-5"
              >
                <p className="text-xs font-bold uppercase tracking-wider text-eco-700">
                  {source.scope}
                </p>
                <h3 className="mt-1 text-base font-bold text-slate-900">{source.name}</h3>
                <p className="mt-1.5 text-sm text-slate-600">{source.note}</p>
              </div>
            ))}
          </div>
        </div>
      </section>

      {/* CTA */}
      <section className="mx-auto max-w-5xl px-4 py-16 sm:px-6 lg:px-8">
        <div className="rounded-3xl bg-gradient-to-br from-eco-600 via-eco-700 to-emerald-900 p-8 text-center text-white shadow-glow sm:p-12">
          <h2 className="text-2xl font-extrabold sm:text-3xl">
            Ready to measure and lower your impact?
          </h2>
          <p className="mx-auto mt-3 max-w-xl text-sm text-emerald-100 sm:text-base">
            Create your free EcoTrack account, set a monthly carbon budget, and log your first
            activity in under a minute.
          </p>
          <div className="mt-7 flex justify-center gap-3">
            <Link
              to={user ? '/transport' : '/register'}
              className="inline-flex items-center gap-2 rounded-xl bg-white px-6 py-3 text-sm font-bold text-eco-800 shadow transition hover:bg-eco-50"
            >
              {user ? 'Log an Activity' : 'Create Free Account'}
              <ArrowRight className="h-4 w-4" />
            </Link>
          </div>
        </div>
      </section>
    </div>
  );
}
