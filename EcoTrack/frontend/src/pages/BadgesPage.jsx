import React, { useEffect, useState } from 'react';
import { Award, Flame } from 'lucide-react';
import { api } from '../api/client';
import BadgeCard from '../components/BadgeCard';
import LoadingSpinner from '../components/LoadingSpinner';
import Toast from '../components/Toast';

export default function BadgesPage() {
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  useEffect(() => {
    const load = async () => {
      setLoading(true);
      try {
        const res = await api.getBadges();
        setData(res);
      } catch (err) {
        setError(err.message || 'Could not load achievement badges.');
      } finally {
        setLoading(false);
      }
    };
    load();
  }, []);

  if (loading) {
    return <LoadingSpinner label="Evaluating your eco achievements..." />;
  }

  return (
    <div className="space-y-6">
      <div className="eco-card flex flex-wrap items-center justify-between gap-4 bg-gradient-to-r from-white via-eco-50/60 to-emerald-50 p-6">
        <div>
          <h2 className="text-xl font-extrabold tracking-tight text-slate-900">
            Your Eco Milestones
          </h2>
          <p className="mt-1 text-sm text-slate-600">
            Unlock badges through consistent tracking and lower-carbon daily choices.
          </p>
        </div>

        {data && (
          <div className="flex items-center gap-4">
            <div className="rounded-2xl border border-emerald-200 bg-white px-4 py-2.5 text-center shadow-sm">
              <div className="flex items-center justify-center gap-1.5 text-eco-700">
                <Award className="h-4 w-4" />
                <span className="text-xl font-extrabold">
                  {data.earned_count}/{data.total_count}
                </span>
              </div>
              <p className="text-[11px] font-medium text-slate-500">Unlocked</p>
            </div>
            <div className="rounded-2xl border border-amber-200 bg-white px-4 py-2.5 text-center shadow-sm">
              <div className="flex items-center justify-center gap-1.5 text-amber-600">
                <Flame className="h-4 w-4" />
                <span className="text-xl font-extrabold">{data.max_streak_days}</span>
              </div>
              <p className="text-[11px] font-medium text-slate-500">Best Streak (days)</p>
            </div>
          </div>
        )}
      </div>

      {error && <Toast type="error" message={error} />}

      <div className="grid gap-5 sm:grid-cols-2 lg:grid-cols-4">
        {(data?.badges || []).map((badge) => (
          <BadgeCard key={badge.id} badge={badge} />
        ))}
      </div>
    </div>
  );
}
