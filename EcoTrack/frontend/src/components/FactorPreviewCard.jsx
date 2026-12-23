import React from 'react';
import { Info } from 'lucide-react';
import { formatKg } from '../utils/formatters';

/**
 * Reusable side panel showing the live calculated emission preview
 * alongside the exact documented scientific emission factor and source.
 */
export default function FactorPreviewCard({ preview, factorMeta }) {
  const isExternalApi = preview?.calculation_method === 'carbon_interface_api';
  const usedFallback = Boolean(preview?.fallback_used);

  return (
    <div className="space-y-5">
      <div className="eco-card p-6">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <h2 className="text-xs font-bold uppercase tracking-wider text-slate-500">
            Calculated Estimate
          </h2>
          {preview && (
            <span
              className={`inline-flex rounded-full border px-2 py-0.5 text-[10px] font-bold uppercase tracking-wide ${
                isExternalApi
                  ? 'border-sky-200 bg-sky-50 text-sky-800'
                  : usedFallback
                    ? 'border-amber-200 bg-amber-50 text-amber-800'
                    : 'border-emerald-200 bg-emerald-50 text-emerald-800'
              }`}
            >
              {isExternalApi
                ? 'External API Estimate'
                : usedFallback
                  ? 'Local Fallback'
                  : 'Local Calculation'}
            </span>
          )}
        </div>
        {preview ? (
          <div className="mt-3">
            <p className="text-4xl font-extrabold tracking-tight text-eco-700">
              {formatKg(preview.emissions_kg)}{' '}
              <span className="text-sm font-semibold text-slate-500">kg CO₂e</span>
            </p>
            <p className="mt-2 text-xs font-semibold text-slate-800">{preview.label}</p>
            <p className="mt-1 text-xs text-slate-500">
              Source:{' '}
              <span className="font-medium text-slate-700">
                {isExternalApi
                  ? 'Carbon Interface API v1 (live external estimate)'
                  : 'Documented Local Factor (Python engine)'}
              </span>
            </p>
            {preview.external_estimate_id && (
              <p className="mt-1 text-[11px] text-sky-700">
                Estimate ID: <code>{preview.external_estimate_id}</code>
              </p>
            )}
            {usedFallback && preview.fallback_reason && (
              <p className="mt-2 rounded-lg border border-amber-200 bg-amber-50 p-2.5 text-xs text-amber-900">
                <strong>Fallback used:</strong> {preview.fallback_reason}
              </p>
            )}
            {preview.notes && (
              <p className="mt-2 rounded-lg bg-slate-50 p-2.5 text-xs text-slate-600">
                {preview.notes}
              </p>
            )}
          </div>
        ) : (
          <p className="mt-3 text-sm leading-relaxed text-slate-400">
            Fill in the form and click <strong>Preview Calculation</strong> or{' '}
            <strong>Save Activity</strong> to calculate emissions from your real input.
          </p>
        )}
      </div>

      {factorMeta && (
        <div className="rounded-2xl border border-emerald-200/80 bg-eco-50/70 p-5">
          <div className="flex items-center gap-2 text-xs font-bold uppercase tracking-wider text-eco-800">
            <Info className="h-4 w-4" />
            Documented Emission Factor
          </div>
          <p className="mt-2 text-xl font-extrabold text-slate-900">
            {factorMeta.factor}{' '}
            <span className="text-xs font-semibold text-slate-600">
              {factorMeta.metric || `kg CO₂e / ${factorMeta.unit}`}
            </span>
          </p>
          <p className="mt-2 text-xs leading-relaxed text-slate-600">
            <strong>Source:</strong> {factorMeta.source}
          </p>
          {factorMeta.notes && (
            <p className="mt-1.5 text-xs text-slate-500">{factorMeta.notes}</p>
          )}
        </div>
      )}
    </div>
  );
}
