import React, { useEffect, useState } from 'react';
import { Sparkles, CheckCircle2, Send, Clock, Cpu, Info } from 'lucide-react';
import { api } from '../api/client';
import LoadingSpinner from '../components/LoadingSpinner';
import Toast from '../components/Toast';
import { CATEGORY_META, formatKg } from '../utils/formatters';

const IMPACT_BADGE = {
  High: 'bg-emerald-100 text-emerald-800 border-emerald-200',
  Medium: 'bg-amber-50 text-amber-800 border-amber-200',
  Low: 'bg-slate-100 text-slate-700 border-slate-200',
};

export default function RecommendationsPage() {
  const [history, setHistory] = useState([]);
  const [activeRec, setActiveRec] = useState(null);
  const [groqConfigured, setGroqConfigured] = useState(false);
  const [question, setQuestion] = useState('');
  const [loading, setLoading] = useState(true);
  const [generating, setGenerating] = useState(false);
  const [error, setError] = useState('');

  useEffect(() => {
    const load = async () => {
      setLoading(true);
      try {
        const res = await api.listRecommendations();
        const items = res.history || [];
        setHistory(items);
        setActiveRec(items[0] || null);
        setGroqConfigured(Boolean(res.groq_configured));
      } catch (err) {
        setError(err.message || 'Could not load AI recommendations.');
      } finally {
        setLoading(false);
      }
    };
    load();
  }, []);

  const handleGenerate = async (e) => {
    e?.preventDefault();
    setError('');
    setGenerating(true);
    try {
      const res = await api.generateRecommendations(question.trim());
      const created = res.recommendation;
      setActiveRec(created);
      setHistory((prev) => [created, ...prev]);
      setQuestion('');
    } catch (err) {
      setError(err.message || 'Failed to generate recommendations.');
    } finally {
      setGenerating(false);
    }
  };

  if (loading) {
    return <LoadingSpinner label="Loading EcoTrack AI Coach..." />;
  }

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <p className="text-sm text-slate-600">
          Personalised action plans generated from your last 30 days of logged emissions.
        </p>

        <span
          className={`inline-flex items-center gap-1.5 rounded-full border px-3.5 py-1.5 text-xs font-semibold ${
            groqConfigured
              ? 'border-emerald-200 bg-emerald-50 text-emerald-800'
              : 'border-amber-200 bg-amber-50 text-amber-800'
          }`}
        >
          <Cpu className="h-3.5 w-3.5" />
          {groqConfigured ? 'Groq AI Live' : 'Local Fallback Mode'}
        </span>
      </div>

      {error && <Toast type="error" message={error} onClose={() => setError('')} />}

      {/* Prompt form */}
      <form onSubmit={handleGenerate} className="eco-card p-6">
        <label htmlFor="ai-question" className="eco-label">
          Ask EcoTrack AI a specific question (optional)
        </label>
        <div className="flex flex-col gap-3 sm:flex-row">
          <input
            id="ai-question"
            type="text"
            maxLength={300}
            value={question}
            onChange={(e) => setQuestion(e.target.value)}
            placeholder="e.g. How can I cut my college commute emissions by 30%?"
            className="eco-input flex-1"
          />
          <button type="submit" disabled={generating} className="eco-btn-primary shrink-0 px-6">
            {generating ? (
              <>
                <Sparkles className="h-4 w-4 animate-pulse" />
                Analyzing...
              </>
            ) : (
              <>
                <Send className="h-4 w-4" />
                Generate Plan
              </>
            )}
          </button>
        </div>
        {!groqConfigured && (
          <p className="mt-3 flex items-start gap-1.5 text-xs text-slate-500">
            <Info className="mt-0.5 h-3.5 w-3.5 shrink-0 text-amber-600" />
            Add your <code>GROQ_API_KEY</code> to <code>backend/.env</code> to enable live Groq AI
            responses. Right now EcoTrack runs a data-driven fallback using your logged activities.
          </p>
        )}
      </form>

      {/* Active recommendation display */}
      {activeRec ? (
        <div className="space-y-5">
          {activeRec.notice && <Toast type="info" message={activeRec.notice} />}

          {activeRec.provider === 'groq_ai' && !activeRec.is_fallback ? (
            <div className="rounded-2xl bg-gradient-to-br from-eco-600 to-emerald-800 p-6 text-white shadow-card">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <div className="flex items-center gap-2 text-xs font-bold uppercase tracking-wider text-emerald-200">
                  <Sparkles className="h-4 w-4" />
                  Groq AI · {activeRec.model}
                </div>
                {activeRec.profile_snapshot && (
                  <span className="rounded-full bg-white/15 px-3 py-1 text-xs font-medium">
                    Analyzed {formatKg(activeRec.profile_snapshot.total_kg, 1)} kg CO₂e (
                    {activeRec.profile_snapshot.entry_count} logs)
                  </span>
                )}
              </div>
              <p className="mt-3 text-base font-medium leading-relaxed text-white sm:text-lg">
                {activeRec.summary}
              </p>
              {activeRec.profile_snapshot?.by_category && (
                <div className="mt-4 flex flex-wrap gap-2 text-xs text-emerald-100">
                  <span className="rounded-full bg-white/10 px-2.5 py-1">
                    Transport: {formatKg(activeRec.profile_snapshot.by_category.transport || 0, 1)} kg
                  </span>
                  <span className="rounded-full bg-white/10 px-2.5 py-1">
                    Food: {formatKg(activeRec.profile_snapshot.by_category.food || 0, 1)} kg
                  </span>
                  <span className="rounded-full bg-white/10 px-2.5 py-1">
                    Energy: {formatKg(activeRec.profile_snapshot.by_category.electricity || 0, 1)} kg
                  </span>
                  {activeRec.profile_snapshot.trends?.direction && (
                    <span className="rounded-full bg-white/10 px-2.5 py-1">
                      Trend: {activeRec.profile_snapshot.trends.direction.replace(/_/g, ' ')}
                    </span>
                  )}
                </div>
              )}
            </div>
          ) : (
            <div className="rounded-2xl border border-amber-200 bg-gradient-to-br from-amber-50 to-white p-6 text-slate-900 shadow-card">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <div className="flex items-center gap-2 text-xs font-bold uppercase tracking-wider text-amber-800">
                  <Info className="h-4 w-4" />
                  Fallback Recommendations (Local Rule-Based Engine)
                </div>
                {activeRec.profile_snapshot && (
                  <span className="rounded-full border border-amber-200 bg-white px-3 py-1 text-xs font-medium text-amber-900">
                    Analyzed {formatKg(activeRec.profile_snapshot.total_kg, 1)} kg CO₂e (
                    {activeRec.profile_snapshot.entry_count} logs)
                  </span>
                )}
              </div>
              <p className="mt-3 text-base font-medium leading-relaxed text-slate-800 sm:text-lg">
                {activeRec.summary}
              </p>
              {activeRec.profile_snapshot?.by_category && (
                <div className="mt-4 flex flex-wrap gap-2 text-xs text-slate-700">
                  <span className="rounded-full border border-amber-200 bg-white px-2.5 py-1">
                    Transport: {formatKg(activeRec.profile_snapshot.by_category.transport || 0, 1)} kg
                  </span>
                  <span className="rounded-full border border-amber-200 bg-white px-2.5 py-1">
                    Food: {formatKg(activeRec.profile_snapshot.by_category.food || 0, 1)} kg
                  </span>
                  <span className="rounded-full border border-amber-200 bg-white px-2.5 py-1">
                    Energy: {formatKg(activeRec.profile_snapshot.by_category.electricity || 0, 1)} kg
                  </span>
                </div>
              )}
            </div>
          )}

          <div className="grid gap-5 md:grid-cols-2">
            {(activeRec.recommendations || []).map((rec, idx) => {
              const catMeta = CATEGORY_META[rec.category] || CATEGORY_META.general;
              return (
                <div key={`${rec.title}-${idx}`} className="eco-card flex flex-col p-6">
                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <span
                      className={`inline-flex rounded-full border px-2.5 py-0.5 text-xs font-semibold ${catMeta.bgClass}`}
                    >
                      {catMeta.label}
                    </span>
                    <span
                      className={`inline-flex rounded-full border px-2.5 py-0.5 text-xs font-semibold ${
                        IMPACT_BADGE[rec.impact_level] || IMPACT_BADGE.Medium
                      }`}
                    >
                      {rec.impact_level} Impact
                    </span>
                  </div>

                  <h3 className="mt-3 text-lg font-bold text-slate-900">{rec.title}</h3>

                  {rec.why_it_matters && (
                    <p className="mt-2 rounded-xl bg-slate-50 p-3 text-xs leading-relaxed text-slate-600">
                      <span className="font-semibold text-slate-800">Why it matters: </span>
                      {rec.why_it_matters}
                    </p>
                  )}

                  {rec.estimated_reduction_kg > 0 && (
                    <p className="mt-2 text-xs font-semibold text-eco-700">
                      Approximate potential reduction: ~{formatKg(rec.estimated_reduction_kg, 1)} kg
                      CO₂e/month (not guaranteed)
                    </p>
                  )}

                  <ul className="mt-4 space-y-2 text-sm text-slate-600">
                    {(rec.action_steps || []).map((step, i) => (
                      <li key={i} className="flex items-start gap-2">
                        <CheckCircle2 className="mt-0.5 h-4 w-4 shrink-0 text-eco-600" />
                        <span>{step}</span>
                      </li>
                    ))}
                  </ul>
                </div>
              );
            })}
          </div>

          <p className="text-xs text-slate-500">
            {activeRec.disclaimer ||
              'Estimated emission reductions are approximate illustrations based on typical lifestyle changes and are not guaranteed.'}
          </p>
        </div>
      ) : (
        <div className="eco-card p-10 text-center">
          <div className="mx-auto flex h-14 w-14 items-center justify-center rounded-2xl bg-eco-50 text-eco-600">
            <Sparkles className="h-7 w-7" />
          </div>
          <h2 className="mt-4 text-lg font-bold text-slate-900">No AI plan generated yet</h2>
          <p className="mx-auto mt-1 max-w-md text-sm text-slate-500">
            Click <strong>Generate Plan</strong> above to analyze your emissions and get tailored
            steps to reduce your carbon footprint.
          </p>
        </div>
      )}

      {/* Past sessions */}
      {history.length > 1 && (
        <div className="eco-card p-6">
          <h2 className="mb-3 flex items-center gap-2 text-sm font-bold uppercase tracking-wider text-slate-500">
            <Clock className="h-4 w-4" />
            Previous Recommendation Sessions
          </h2>
          <div className="grid gap-2 sm:grid-cols-2 lg:grid-cols-3">
            {history.map((item) => (
              <button
                key={item.id}
                type="button"
                onClick={() => setActiveRec(item)}
                className={`rounded-xl border p-3 text-left transition ${
                  activeRec?.id === item.id
                    ? 'border-eco-500 bg-eco-50'
                    : 'border-slate-200 bg-white hover:bg-slate-50'
                }`}
              >
                <p className="line-clamp-2 text-xs font-semibold text-slate-800">
                  {item.question || 'General Footprint Review'}
                </p>
                <p className="mt-1 text-[11px] text-slate-500">
                  {item.created_at ? new Date(item.created_at).toLocaleString() : ''}
                </p>
              </button>
            ))}
          </div>

          <p className="text-xs text-slate-500">
            {activeRec.disclaimer ||
              'Estimated emission reductions are approximate illustrations based on typical lifestyle changes and are not guaranteed.'}
          </p>
        </div>
      )}
    </div>
  );
}
