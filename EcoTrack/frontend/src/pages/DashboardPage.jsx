import React, { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import {
  Leaf,
  Car,
  UtensilsCrossed,
  Zap,
  Sparkles,
  Award,
  ArrowRight,
  RefreshCw,
} from 'lucide-react';
import { api } from '../api/client';
import { useAuth } from '../context/AuthContext';
import StatCard from '../components/StatCard';
import BudgetProgress from '../components/BudgetProgress';
import {
  CategoryPieChart,
  CategoryStackedBarChart,
  EmissionTrendChart,
} from '../components/EmissionChart';
import BadgeCard from '../components/BadgeCard';
import ActivityTable from '../components/ActivityTable';
import LoadingSpinner from '../components/LoadingSpinner';
import Toast from '../components/Toast';
import { CATEGORY_META, formatKg } from '../utils/formatters';

export default function DashboardPage() {
  const { user } = useAuth();
  const [summary, setSummary] = useState(null);
  const [weeklySeries, setWeeklySeries] = useState([]);
  const [monthlySeries, setMonthlySeries] = useState([]);
  const [badgesData, setBadgesData] = useState(null);
  const [latestRec, setLatestRec] = useState(null);
  const [loading, setLoading] = useState(true);
  const [refreshing, setRefreshing] = useState(false);
  const [generatingAI, setGeneratingAI] = useState(false);
  const [error, setError] = useState('');

  const loadDashboard = async (isManualRefresh = false) => {
    if (isManualRefresh) {
      setRefreshing(true);
    } else {
      setLoading(true);
    }
    setError('');
    try {
      const [sumRes, weekRes, monthRes, badgeRes, recRes] = await Promise.allSettled([
        api.getSummary(),
        api.getHistory('weekly'),
        api.getHistory('monthly'),
        api.getBadges(),
        api.listRecommendations(),
      ]);

      const failures = [];

      if (sumRes.status === 'fulfilled') {
        setSummary(sumRes.value);
      } else {
        failures.push(sumRes.reason?.message || 'summary');
      }

      if (weekRes.status === 'fulfilled') {
        setWeeklySeries(weekRes.value.series || []);
      } else {
        failures.push('weekly chart');
      }

      if (monthRes.status === 'fulfilled') {
        setMonthlySeries(monthRes.value.series || []);
      } else {
        failures.push('monthly chart');
      }

      if (badgeRes.status === 'fulfilled') {
        setBadgesData(badgeRes.value);
      } else {
        failures.push('badges');
      }

      if (recRes.status === 'fulfilled') {
        setLatestRec((recRes.value.history || [])[0] || null);
      } else {
        failures.push('recommendations');
      }

      if (failures.length > 0) {
        setError(
          failures.length === 5
            ? 'Unable to load dashboard data from the backend API. Please try again.'
            : `Some dashboard sections could not be loaded: ${failures.join(', ')}.`
        );
      }
    } finally {
      setLoading(false);
      setRefreshing(false);
    }
  };

  useEffect(() => {
    loadDashboard();
  }, []);

  const handleDeleteActivity = async (id) => {
    setError('');
    try {
      await api.deleteEmission(id);
      await loadDashboard(true);
    } catch (err) {
      setError(err.message || 'Could not delete activity.');
    }
  };

  const handleQuickGenerateAI = async () => {
    setGeneratingAI(true);
    setError('');
    try {
      const res = await api.generateRecommendations('');
      setLatestRec(res.recommendation);
    } catch (err) {
      setError(err.message || 'Could not generate AI recommendations.');
    } finally {
      setGeneratingAI(false);
    }
  };

  if (loading && !summary) {
    return <LoadingSpinner label="Loading your sustainability dashboard..." />;
  }

  const byCat = summary?.by_category || { transport: 0, food: 0, electricity: 0 };
  const monthTotal = Number(summary?.monthly_total_kg || 0);
  const pctShare = (val) =>
    monthTotal > 0 ? `${((Number(val || 0) / monthTotal) * 100).toFixed(0)}% of month` : 'No logs yet';

  // Prioritise earned badges first, then closest to unlocking
  const spotlightBadges = [...(badgesData?.badges || [])]
    .sort((a, b) => Number(b.earned) - Number(a.earned) || b.progress_percent - a.progress_percent)
    .slice(0, 4);

  return (
    <div className="space-y-6">
      {/* Greeting banner */}
      <div className="eco-card flex flex-wrap items-center justify-between gap-4 bg-gradient-to-r from-white via-eco-50/70 to-emerald-50 p-6">
        <div>
          <p className="text-xs font-bold uppercase tracking-wider text-eco-700">
            Welcome back
          </p>
          <h2 className="mt-1 text-2xl font-extrabold tracking-tight text-slate-900">
            {user?.name || 'EcoTrack User'}
          </h2>
          <p className="mt-1 text-sm text-slate-600">
            {user?.email ? `${user.email} · ` : ''}
            {user?.electricity_region ? `Grid: ${user.electricity_region} · ` : ''}
            {summary?.budget?.period === 'daily' ? 'Daily goal: ' : 'Monthly goal: '}
            <strong>
              {Number(summary?.budget?.limit_kg ?? user?.monthly_budget_kg ?? 0).toFixed(
                summary?.budget?.period === 'daily' ? 1 : 0
              )}{' '}
              kg CO₂e
            </strong>
          </p>
        </div>

        <div className="flex flex-wrap gap-2">
          <button
            type="button"
            onClick={() => loadDashboard(true)}
            disabled={refreshing}
            className="eco-btn-secondary py-2 text-xs"
            title="Refresh dashboard from Firestore"
          >
            <RefreshCw className={`h-3.5 w-3.5 ${refreshing ? 'animate-spin' : ''}`} />
            {refreshing ? 'Refreshing...' : 'Refresh'}
          </button>
          <Link to="/transport" className="eco-btn-secondary py-2 text-xs">
            <Car className="h-3.5 w-3.5" />+ Transport
          </Link>
          <Link to="/food" className="eco-btn-secondary py-2 text-xs">
            <UtensilsCrossed className="h-3.5 w-3.5" />+ Food
          </Link>
          <Link to="/energy" className="eco-btn-secondary py-2 text-xs">
            <Zap className="h-3.5 w-3.5" />+ Energy
          </Link>
        </div>
      </div>

      {error && (
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div className="flex-1">
            <Toast type="error" message={error} onClose={() => setError('')} />
          </div>
          {!summary && (
            <button
              type="button"
              onClick={() => loadDashboard(false)}
              className="eco-btn-secondary shrink-0 py-2 text-xs"
            >
              Retry
            </button>
          )}
        </div>
      )}

      {summary && (
        <>
          {/* 4 Required KPI Cards: Total, Transport, Food, Household Energy */}
          <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
            <StatCard
              title="Total CO₂ Emissions"
              value={formatKg(summary.monthly_total_kg, 1)}
              unit="kg CO₂e"
              subtitle={`This month · ${formatKg(summary.all_time_total_kg, 1)} kg all-time`}
              icon={Leaf}
              accent="emerald"
            />
            <StatCard
              title="Transportation"
              value={formatKg(byCat.transport, 1)}
              unit="kg CO₂e"
              subtitle={pctShare(byCat.transport)}
              icon={Car}
              accent="emerald"
            />
            <StatCard
              title="Food Emissions"
              value={formatKg(byCat.food, 1)}
              unit="kg CO₂e"
              subtitle={pctShare(byCat.food)}
              icon={UtensilsCrossed}
              accent="teal"
            />
            <StatCard
              title="Household Energy"
              value={formatKg(byCat.electricity, 1)}
              unit="kg CO₂e"
              subtitle={pctShare(byCat.electricity)}
              icon={Zap}
              accent="amber"
            />
          </div>

          {/* Carbon budget progress + Category pie chart */}
          <div className="grid gap-6 lg:grid-cols-3">
            <div className="lg:col-span-2">
              <BudgetProgress budget={summary.budget} />
            </div>
            <div className="eco-card p-6">
              <h3 className="text-base font-bold text-slate-900">Category Share</h3>
              <p className="mb-2 text-xs text-slate-500">Current month breakdown</p>
              <CategoryPieChart byCategory={byCat} height={190} />
            </div>
          </div>

          {/* Weekly AND Monthly Emission Charts side-by-side */}
          <div className="grid gap-6 lg:grid-cols-2">
            <div className="eco-card p-6">
              <div className="mb-4 flex items-center justify-between">
                <div>
                  <h3 className="text-base font-bold text-slate-900">Weekly Emission Chart</h3>
                  <p className="text-xs text-slate-500">
                    Daily CO₂e over the last 7 days ({formatKg(summary.weekly_total_kg, 1)} kg total)
                  </p>
                </div>
                <Link to="/history" className="text-xs font-semibold text-eco-700 hover:underline">
                  Details →
                </Link>
              </div>
              <EmissionTrendChart data={weeklySeries} height={260} />
            </div>

            <div className="eco-card p-6">
              <div className="mb-4 flex items-center justify-between">
                <div>
                  <h3 className="text-base font-bold text-slate-900">Monthly Emission Chart</h3>
                  <p className="text-xs text-slate-500">
                    Stacked by category over the last 6 months
                  </p>
                </div>
                <Link to="/history" className="text-xs font-semibold text-eco-700 hover:underline">
                  Export →
                </Link>
              </div>
              <CategoryStackedBarChart data={monthlySeries} height={260} />
            </div>
          </div>

          {/* AI Recommendation Cards */}
          <div className="eco-card p-6">
            <div className="mb-4 flex flex-wrap items-center justify-between gap-3">
              <div className="flex items-center gap-2.5">
                <div className="flex h-9 w-9 items-center justify-center rounded-xl bg-eco-50 text-eco-700">
                  <Sparkles className="h-5 w-5" />
                </div>
                <div>
                  <div className="flex flex-wrap items-center gap-2">
                    <h3 className="text-base font-bold text-slate-900">AI Sustainability Recommendations</h3>
                    {latestRec && (
                      <span
                        className={`inline-flex rounded-full border px-2 py-0.5 text-[10px] font-bold uppercase tracking-wide ${
                          latestRec.provider === 'groq_ai' && !latestRec.is_fallback
                            ? 'border-emerald-200 bg-emerald-50 text-emerald-700'
                            : 'border-amber-200 bg-amber-50 text-amber-800'
                        }`}
                      >
                        {latestRec.provider === 'groq_ai' && !latestRec.is_fallback
                          ? 'Groq AI'
                          : 'Fallback Recommendations'}
                      </span>
                    )}
                  </div>
                  <p className="text-xs text-slate-500">
                    {latestRec
                      ? latestRec.provider === 'groq_ai' && !latestRec.is_fallback
                        ? `Powered by Groq AI (${latestRec.model})`
                        : 'Fallback mode — based on your logged data (not live AI)'
                      : 'Generate personalised suggestions based on your logged data'}
                  </p>
                </div>
              </div>

              <div className="flex items-center gap-2">
                <button
                  type="button"
                  onClick={handleQuickGenerateAI}
                  disabled={generatingAI}
                  className="eco-btn-secondary py-2 text-xs"
                >
                  <RefreshCw className={`h-3.5 w-3.5 ${generatingAI ? 'animate-spin' : ''}`} />
                  {generatingAI ? 'Analyzing...' : latestRec ? 'Refresh Plan' : 'Generate AI Plan'}
                </button>
                <Link to="/recommendations" className="text-xs font-semibold text-eco-700 hover:underline">
                  Open AI Coach →
                </Link>
              </div>
            </div>

            {latestRec?.notice && (
              <div className="mb-4">
                <Toast type="info" message={latestRec.notice} />
              </div>
            )}

            {latestRec?.recommendations?.length > 0 ? (
              <>
                {latestRec.summary && (
                  <p className="mb-4 rounded-xl bg-slate-50 px-4 py-3 text-xs leading-relaxed text-slate-700">
                    {latestRec.summary}
                  </p>
                )}
                <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-3">
                  {latestRec.recommendations.slice(0, 5).map((rec, idx) => {
                    const cat = CATEGORY_META[rec.category] || CATEGORY_META.general;
                    return (
                      <div
                        key={`${rec.title}-${idx}`}
                        className="flex flex-col rounded-2xl border border-emerald-100 bg-eco-50/40 p-4"
                      >
                        <div className="flex items-center justify-between gap-2">
                          <span
                            className={`inline-flex rounded-full border px-2 py-0.5 text-[11px] font-semibold ${cat.bgClass}`}
                          >
                            {cat.label}
                          </span>
                          <span className="text-[11px] font-semibold text-eco-700">
                            {rec.impact_level} Impact
                          </span>
                        </div>
                        <h4 className="mt-2.5 text-sm font-bold text-slate-900">{rec.title}</h4>
                        {rec.why_it_matters && (
                          <p className="mt-1.5 text-xs leading-relaxed text-slate-600">
                            <span className="font-semibold text-slate-700">Why it matters: </span>
                            {rec.why_it_matters}
                          </p>
                        )}
                        {rec.action_steps?.[0] && (
                          <p className="mt-2 flex-1 text-xs leading-relaxed text-slate-600">
                            <span className="font-semibold text-slate-700">Try: </span>
                            {rec.action_steps[0]}
                          </p>
                        )}
                        {rec.estimated_reduction_kg > 0 && (
                          <p className="mt-3 text-[11px] font-semibold text-eco-700">
                            Approx. potential: ~{formatKg(rec.estimated_reduction_kg, 1)} kg/mo (not guaranteed)
                          </p>
                        )}
                      </div>
                    );
                  })}
                </div>
                <p className="mt-3 text-[11px] text-slate-400">
                  {latestRec.disclaimer ||
                    'Estimated emission reductions are approximate illustrations and are not guaranteed.'}
                </p>
              </>
            ) : (
              <div className="rounded-xl border border-dashed border-emerald-200 bg-eco-50/40 p-6 text-center">
                <p className="text-sm font-medium text-slate-700">No recommendation cards yet.</p>
                <p className="mt-1 text-xs text-slate-500">
                  Click <strong>Generate AI Plan</strong> above to analyze your real emission data.
                </p>
              </div>
            )}
          </div>

          {/* Achievement Badges preview */}
          <div className="eco-card p-6">
            <div className="mb-4 flex flex-wrap items-center justify-between gap-3">
              <div className="flex items-center gap-2.5">
                <div className="flex h-9 w-9 items-center justify-center rounded-xl bg-eco-50 text-eco-700">
                  <Award className="h-5 w-5" />
                </div>
                <div>
                  <h3 className="text-base font-bold text-slate-900">Achievement Badges</h3>
                  <p className="text-xs text-slate-500">
                    {badgesData?.earned_count || 0} of {badgesData?.total_count || 0} badges unlocked
                    · Best streak: {badgesData?.max_streak_days || 0} day(s)
                  </p>
                </div>
              </div>
              <Link
                to="/achievements"
                className="inline-flex items-center gap-1 text-xs font-semibold text-eco-700 hover:underline"
              >
                View all achievements
                <ArrowRight className="h-3.5 w-3.5" />
              </Link>
            </div>

            <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
              {spotlightBadges.map((badge) => (
                <BadgeCard key={badge.id} badge={badge} />
              ))}
            </div>
          </div>

          {/* Recent activities */}
          <div className="eco-card p-6">
            <div className="mb-4 flex items-center justify-between">
              <h3 className="text-base font-bold text-slate-900">Recent Activities</h3>
              <Link
                to="/history"
                className="inline-flex items-center gap-1 text-xs font-semibold text-eco-700 hover:underline"
              >
                View full history
                <ArrowRight className="h-3.5 w-3.5" />
              </Link>
            </div>
            <ActivityTable
              entries={summary.recent_entries}
              showCategory
              showMethod
              onDelete={handleDeleteActivity}
              emptyTitle="No activities logged yet."
              emptySubtitle="Use the sidebar to log Transportation, Food, or Household Energy."
            />
          </div>
        </>
      )}
    </div>
  );
}
