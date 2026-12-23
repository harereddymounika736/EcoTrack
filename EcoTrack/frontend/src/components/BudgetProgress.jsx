import React from 'react';
import { Link } from 'react-router-dom';
import { Target, AlertTriangle, CheckCircle2 } from 'lucide-react';
import { formatKg } from '../utils/formatters';

export default function BudgetProgress({ budget }) {
  if (!budget) return null;

  const isDaily = budget.period === 'daily';
  const periodLabel = isDaily ? 'Daily' : 'Monthly';
  const periodUnit = isDaily ? 'today' : 'this month';
  const pct = Math.max(0, Number(budget.percent_used || 0));
  const clampedWidth = Math.min(pct, 100);
  const status = budget.status || 'on_track';

  const statusConfig = {
    on_track: {
      bar: 'bg-gradient-to-r from-eco-500 to-emerald-400',
      badge: 'bg-emerald-50 text-emerald-700 border-emerald-200',
      label: 'On Track',
      icon: CheckCircle2,
    },
    warning: {
      bar: 'bg-gradient-to-r from-amber-500 to-orange-400',
      badge: 'bg-amber-50 text-amber-700 border-amber-200',
      label: 'Approaching Limit',
      icon: AlertTriangle,
    },
    exceeded: {
      bar: 'bg-gradient-to-r from-red-500 to-rose-500',
      badge: 'bg-red-50 text-red-700 border-red-200',
      label: 'Budget Exceeded',
      icon: AlertTriangle,
    },
  }[status];

  const StatusIcon = statusConfig.icon;
  const secondary = isDaily ? budget.monthly : budget.daily;
  const secondaryLabel = isDaily ? 'This month' : 'Today';

  return (
    <div className="eco-card p-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div className="flex items-center gap-2.5">
          <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-eco-50 text-eco-700">
            <Target className="h-5 w-5" />
          </div>
          <div>
            <h3 className="text-base font-bold text-slate-900">{periodLabel} Carbon Budget</h3>
            <p className="text-xs text-slate-500">
              {formatKg(budget.used_kg, 1)} kg of {formatKg(budget.limit_kg, 1)} kg CO₂e used{' '}
              {periodUnit}
            </p>
          </div>
        </div>

        <span
          className={`inline-flex items-center gap-1.5 rounded-full border px-3 py-1 text-xs font-semibold ${statusConfig.badge}`}
        >
          <StatusIcon className="h-3.5 w-3.5" />
          {statusConfig.label} ({pct.toFixed(1)}%)
        </span>
      </div>

      <div className="mt-5 h-3.5 w-full overflow-hidden rounded-full bg-slate-100">
        <div
          className={`h-full rounded-full transition-all duration-500 ${statusConfig.bar}`}
          style={{ width: `${clampedWidth}%` }}
        />
      </div>

      <div className="mt-3 flex flex-wrap items-center justify-between gap-2 text-xs">
        <span className="font-medium text-slate-600">
          {budget.remaining_kg >= 0
            ? `${formatKg(budget.remaining_kg, 1)} kg CO₂e remaining ${periodUnit}`
            : `${formatKg(Math.abs(budget.remaining_kg), 1)} kg CO₂e over your ${periodLabel.toLowerCase()} budget`}
        </span>
        <Link to="/settings" className="font-semibold text-eco-700 hover:underline">
          Switch daily/monthly →
        </Link>
      </div>

      {status === 'exceeded' && (
        <div className="mt-4 flex items-start gap-2 rounded-xl border border-red-200 bg-red-50 px-3.5 py-2.5 text-xs font-medium text-red-800">
          <AlertTriangle className="mt-0.5 h-4 w-4 shrink-0 text-red-600" />
          <span>
            Warning: You have exceeded your {periodLabel.toLowerCase()} carbon budget by{' '}
            <strong>{formatKg(Math.abs(budget.remaining_kg), 1)} kg CO₂e</strong>. Check your AI
            Recommendations for practical ways to reduce emissions.
          </span>
        </div>
      )}

      {status === 'warning' && (
        <div className="mt-4 flex items-start gap-2 rounded-xl border border-amber-200 bg-amber-50 px-3.5 py-2.5 text-xs font-medium text-amber-900">
          <AlertTriangle className="mt-0.5 h-4 w-4 shrink-0 text-amber-600" />
          <span>
            Heads up: You have used <strong>{pct.toFixed(1)}%</strong> of your{' '}
            {periodLabel.toLowerCase()} carbon budget ({formatKg(budget.remaining_kg, 1)} kg
            remaining).
          </span>
        </div>
      )}

      {secondary && (
        <p className="mt-3 border-t border-slate-100 pt-2.5 text-[11px] text-slate-500">
          {secondaryLabel}:{' '}
          <strong className="text-slate-700">
            {formatKg(secondary.used_kg, 1)} / {formatKg(secondary.limit_kg, 1)} kg CO₂e
          </strong>{' '}
          ({Number(secondary.percent_used || 0).toFixed(1)}%)
        </p>
      )}
    </div>
  );
}
