import React, { useEffect, useState } from 'react';
import { Download, Trash2, Filter } from 'lucide-react';
import { api } from '../api/client';
import { CategoryStackedBarChart, EmissionTrendChart } from '../components/EmissionChart';
import LoadingSpinner from '../components/LoadingSpinner';
import Toast from '../components/Toast';
import {
  CATEGORY_META,
  exportEntriesToCSV,
  formatDateShort,
  formatKg,
} from '../utils/formatters';

export default function HistoryPage() {
  const [period, setPeriod] = useState('weekly');
  const [categoryFilter, setCategoryFilter] = useState('');
  const [chartData, setChartData] = useState([]);
  const [entries, setEntries] = useState([]);
  const [totalKg, setTotalKg] = useState(0);
  const [loading, setLoading] = useState(true);
  const [feedback, setFeedback] = useState(null);

  const loadHistory = async () => {
    setLoading(true);
    try {
      const [chartRes, listRes] = await Promise.all([
        api.getHistory(period),
        api.listEmissions({ category: categoryFilter }),
      ]);
      setChartData(chartRes.series || []);
      setEntries(listRes.entries || []);
      setTotalKg(listRes.total_kg || 0);
    } catch (err) {
      setFeedback({ type: 'error', message: err.message || 'Could not load emission history.' });
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadHistory();
  }, [period, categoryFilter]);

  const handleDelete = async (id) => {
    try {
      await api.deleteEmission(id);
      const updated = entries.filter((e) => e.id !== id);
      setEntries(updated);
      setTotalKg(updated.reduce((acc, e) => acc + Number(e.emissions_kg || 0), 0));
      setFeedback({ type: 'info', message: 'Activity deleted.' });
      // Refresh chart too
      const chartRes = await api.getHistory(period);
      setChartData(chartRes.series || []);
    } catch (err) {
      setFeedback({ type: 'error', message: err.message });
    }
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <p className="text-sm text-slate-600">
          Explore weekly and monthly trends across Transport, Food, and Household Energy.
        </p>

        <button
          type="button"
          disabled={entries.length === 0}
          onClick={() => exportEntriesToCSV(entries)}
          className="eco-btn-secondary"
        >
          <Download className="h-4 w-4" />
          Export CSV
        </button>
      </div>

      {feedback && (
        <Toast
          type={feedback.type}
          message={feedback.message}
          onClose={() => setFeedback(null)}
        />
      )}

      {/* Charts */}
      <div className="eco-card p-6">
        <div className="mb-5 flex flex-wrap items-center justify-between gap-3">
          <div>
            <h2 className="text-base font-bold text-slate-900">
              {period === 'weekly' ? 'Last 7 Days Breakdown' : 'Last 6 Months Breakdown'}
            </h2>
            <p className="text-xs text-slate-500">
              Stacked emissions by category (kg CO₂e)
            </p>
          </div>
          <div className="inline-flex rounded-xl border border-emerald-100 bg-eco-50/70 p-1">
            {['weekly', 'monthly'].map((p) => (
              <button
                key={p}
                type="button"
                onClick={() => setPeriod(p)}
                className={`rounded-lg px-4 py-1.5 text-xs font-semibold capitalize transition ${
                  period === p
                    ? 'bg-white text-eco-700 shadow-sm'
                    : 'text-slate-600 hover:text-slate-900'
                }`}
              >
                {p}
              </button>
            ))}
          </div>
        </div>

        {loading ? (
          <LoadingSpinner label="Updating charts..." />
        ) : (
          <div className="space-y-8">
            <CategoryStackedBarChart data={chartData} height={300} />
            <div>
              <h3 className="mb-2 text-sm font-bold text-slate-800">Total Trend Line</h3>
              <EmissionTrendChart data={chartData} height={220} />
            </div>
          </div>
        )}
      </div>

      {/* Activity log table */}
      <div className="eco-card p-6">
        <div className="mb-4 flex flex-wrap items-center justify-between gap-3">
          <div>
            <h2 className="text-base font-bold text-slate-900">
              All Logged Activities ({entries.length})
            </h2>
            <p className="text-xs text-slate-500">
              Filtered total: <strong className="text-slate-800">{formatKg(totalKg)} kg CO₂e</strong>
            </p>
          </div>

          <div className="flex items-center gap-2">
            <Filter className="h-4 w-4 text-slate-400" />
            <select
              value={categoryFilter}
              onChange={(e) => setCategoryFilter(e.target.value)}
              className="eco-input py-2 text-xs"
            >
              <option value="">All Categories</option>
              <option value="transport">Transport</option>
              <option value="food">Food</option>
              <option value="electricity">Electricity</option>
            </select>
          </div>
        </div>

        {entries.length === 0 ? (
          <p className="rounded-xl border border-dashed border-slate-200 py-10 text-center text-sm text-slate-400">
            No matching activities found.
          </p>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full min-w-[700px] text-left text-sm">
              <thead>
                <tr className="border-b border-slate-100 text-xs font-semibold uppercase tracking-wider text-slate-400">
                  <th className="pb-3 pr-4">Date</th>
                  <th className="pb-3 pr-4">Category</th>
                  <th className="pb-3 pr-4">Activity</th>
                  <th className="pb-3 pr-4">Quantity</th>
                  <th className="pb-3 pr-4">Method</th>
                  <th className="pb-3 pr-4 text-right">Emissions</th>
                  <th className="pb-3 text-right">Delete</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {entries.map((entry) => {
                  const meta = CATEGORY_META[entry.category] || CATEGORY_META.general;
                  return (
                    <tr key={entry.id} className="hover:bg-eco-50/30">
                      <td className="py-3 pr-4 text-xs text-slate-600 whitespace-nowrap">
                        {formatDateShort(entry.date)}
                      </td>
                      <td className="py-3 pr-4">
                        <span
                          className={`inline-flex rounded-full border px-2.5 py-0.5 text-xs font-semibold ${meta.bgClass}`}
                        >
                          {meta.label}
                        </span>
                      </td>
                      <td className="py-3 pr-4">
                        <p className="font-medium text-slate-900">{entry.label}</p>
                        {entry.user_note && (
                          <p className="text-xs text-slate-400">{entry.user_note}</p>
                        )}
                      </td>
                      <td className="py-3 pr-4 text-slate-600 whitespace-nowrap">
                        {entry.quantity} {entry.unit}
                      </td>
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
                      <td className="py-3 pr-4 text-right font-bold text-slate-900 whitespace-nowrap">
                        {formatKg(entry.emissions_kg)} kg
                      </td>
                      <td className="py-3 text-right">
                        <button
                          type="button"
                          onClick={() => handleDelete(entry.id)}
                          className="rounded-lg p-1.5 text-slate-400 transition hover:bg-red-50 hover:text-red-600"
                          aria-label={`Delete ${entry.label}`}
                        >
                          <Trash2 className="h-4 w-4" />
                        </button>
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </div>
  );
}
