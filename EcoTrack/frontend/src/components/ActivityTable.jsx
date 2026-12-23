import React from 'react';
import { Trash2 } from 'lucide-react';
import { CATEGORY_META, formatDateShort, formatKg } from '../utils/formatters';

export default function ActivityTable({
  entries = [],
  onDelete,
  showCategory = false,
  showMethod = false,
  emptyTitle = 'No activities logged yet.',
  emptySubtitle = 'Use the form above to record your first entry.',
}) {
  if (entries.length === 0) {
    return (
      <div className="rounded-xl border border-dashed border-emerald-200 bg-eco-50/40 px-6 py-10 text-center">
        <p className="text-sm font-semibold text-slate-700">{emptyTitle}</p>
        <p className="mt-1 text-xs text-slate-500">{emptySubtitle}</p>
      </div>
    );
  }

  return (
    <div className="overflow-x-auto">
      <table className="w-full min-w-[540px] text-left text-sm">
        <thead>
          <tr className="border-b border-slate-100 text-xs font-semibold uppercase tracking-wider text-slate-400">
            <th className="pb-3 pr-4">Date</th>
            {showCategory && <th className="pb-3 pr-4">Category</th>}
            <th className="pb-3 pr-4">Activity</th>
            <th className="pb-3 pr-4">Amount</th>
            {showMethod && <th className="pb-3 pr-4">Method</th>}
            <th className="pb-3 pr-4 text-right">Emissions</th>
            {onDelete && <th className="pb-3 text-right">Action</th>}
          </tr>
        </thead>
        <tbody className="divide-y divide-slate-100">
          {entries.map((entry) => {
            const meta = CATEGORY_META[entry.category] || CATEGORY_META.general;
            return (
              <tr key={entry.id} className="transition hover:bg-eco-50/30">
                <td className="whitespace-nowrap py-3 pr-4 text-xs text-slate-600">
                  {formatDateShort(entry.date)}
                </td>
                {showCategory && (
                  <td className="py-3 pr-4">
                    <span
                      className={`inline-flex rounded-full border px-2.5 py-0.5 text-xs font-semibold ${meta.bgClass}`}
                    >
                      {meta.label}
                    </span>
                  </td>
                )}
                <td className="py-3 pr-4">
                  <p className="font-medium text-slate-900">{entry.label}</p>
                  {entry.user_note && (
                    <p className="text-xs text-slate-400">{entry.user_note}</p>
                  )}
                </td>
                <td className="whitespace-nowrap py-3 pr-4 text-slate-600">
                  {entry.quantity} {entry.unit}
                </td>
                {showMethod && (
                  <td className="py-3 pr-4 text-xs">
                    {entry.calculation_method === 'carbon_interface_api' ? (
                      <span className="inline-flex rounded-full border border-sky-200 bg-sky-50 px-2 py-0.5 font-semibold text-sky-800">
                        Carbon Interface API
                      </span>
                    ) : entry.fallback_used ? (
                      <span
                        className="inline-flex rounded-full border border-amber-200 bg-amber-50 px-2 py-0.5 font-semibold text-amber-800"
                        title={entry.fallback_reason || 'Fallback to local calculation'}
                      >
                        Local (Fallback)
                      </span>
                    ) : (
                      <span className="inline-flex rounded-full border border-emerald-200 bg-emerald-50 px-2 py-0.5 font-semibold text-emerald-800">
                        Local Factor
                      </span>
                    )}
                  </td>
                )}
                <td className="whitespace-nowrap py-3 pr-4 text-right font-bold text-slate-900">
                  {formatKg(entry.emissions_kg)} kg
                </td>
                {onDelete && (
                  <td className="py-3 text-right">
                    <button
                      type="button"
                      onClick={() => onDelete(entry.id)}
                      className="rounded-lg p-1.5 text-slate-400 transition hover:bg-red-50 hover:text-red-600"
                      aria-label={`Delete ${entry.label}`}
                    >
                      <Trash2 className="h-4 w-4" />
                    </button>
                  </td>
                )}
              </tr>
            );
          })}
        </tbody>
      </table>
    </div>
  );
}
