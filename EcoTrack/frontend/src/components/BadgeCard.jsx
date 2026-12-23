import React from 'react';
import {
  Sprout,
  BarChart3,
  Layers,
  Bike,
  Leaf,
  Zap,
  Flame,
  ShieldCheck,
  CheckCircle2,
  Lock,
} from 'lucide-react';

const ICON_MAP = {
  sprout: Sprout,
  chart: BarChart3,
  layers: Layers,
  bike: Bike,
  leaf: Leaf,
  zap: Zap,
  flame: Flame,
  shield: ShieldCheck,
};

export default function BadgeCard({ badge }) {
  const Icon = ICON_MAP[badge.icon] || Leaf;
  const earned = Boolean(badge.earned);

  return (
    <div
      className={`rounded-2xl border p-5 transition ${
        earned
          ? 'border-emerald-200 bg-gradient-to-br from-white to-eco-50/70 shadow-card'
          : 'border-slate-200 bg-white/80 opacity-85'
      }`}
    >
      <div className="flex items-start justify-between gap-3">
        <div
          className={`flex h-12 w-12 items-center justify-center rounded-2xl ${
            earned
              ? 'bg-gradient-to-br from-eco-500 to-emerald-700 text-white shadow-sm'
              : 'bg-slate-100 text-slate-400'
          }`}
        >
          <Icon className="h-6 w-6" />
        </div>

        {earned ? (
          <span className="inline-flex items-center gap-1 rounded-full bg-emerald-100 px-2.5 py-1 text-xs font-semibold text-emerald-800">
            <CheckCircle2 className="h-3.5 w-3.5" />
            Unlocked
          </span>
        ) : (
          <span className="inline-flex items-center gap-1 rounded-full bg-slate-100 px-2.5 py-1 text-xs font-medium text-slate-500">
            <Lock className="h-3 w-3" />
            Locked
          </span>
        )}
      </div>

      <p className="mt-4 text-[11px] font-semibold uppercase tracking-wider text-eco-700">
        {badge.category}
      </p>
      <h3 className="mt-0.5 text-base font-bold text-slate-900">{badge.title}</h3>
      <p className="mt-1 text-xs leading-relaxed text-slate-600">{badge.description}</p>

      <div className="mt-4">
        <div className="mb-1 flex items-center justify-between text-xs font-medium text-slate-600">
          <span>
            {badge.current} / {badge.target} {badge.unit}
          </span>
          <span>{badge.progress_percent}%</span>
        </div>
        <div className="h-2 w-full overflow-hidden rounded-full bg-slate-100">
          <div
            className={`h-full rounded-full transition-all duration-500 ${
              earned ? 'bg-eco-500' : 'bg-slate-300'
            }`}
            style={{ width: `${badge.progress_percent}%` }}
          />
        </div>
        {badge.note && <p className="mt-2 text-xs text-amber-700">{badge.note}</p>}
      </div>
    </div>
  );
}
