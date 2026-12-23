import React, { useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { Leaf, UserPlus } from 'lucide-react';
import { useAuth } from '../context/AuthContext';
import Toast from '../components/Toast';

export default function RegisterPage() {
  const { register } = useAuth();
  const navigate = useNavigate();

  const [form, setForm] = useState({
    name: '',
    email: '',
    password: '',
    electricity_region: 'IN',
    monthly_budget_kg: '250',
  });
  const [error, setError] = useState('');
  const [submitting, setSubmitting] = useState(false);

  const handleChange = (field) => (e) => {
    setForm((prev) => ({ ...prev, [field]: e.target.value }));
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError('');

    if (form.name.trim().length < 2) {
      setError('Please enter your full name (at least 2 characters).');
      return;
    }
    if (form.password.length < 6) {
      setError('Password must be at least 6 characters long.');
      return;
    }
    const budgetNum = Number(form.monthly_budget_kg);
    if (!Number.isFinite(budgetNum) || budgetNum <= 0) {
      setError('Please enter a valid positive monthly carbon budget.');
      return;
    }

    setSubmitting(true);
    try {
      await register({
        name: form.name.trim(),
        email: form.email.trim(),
        password: form.password,
        electricity_region: form.electricity_region,
        monthly_budget_kg: budgetNum,
      });
      navigate('/dashboard');
    } catch (err) {
      setError(err.message || 'Registration failed.');
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="mx-auto flex min-h-[75vh] max-w-md flex-col justify-center px-4 py-12">
      <div className="eco-card p-8">
        <div className="text-center">
          <div className="mx-auto flex h-12 w-12 items-center justify-center rounded-2xl bg-gradient-to-br from-eco-500 to-emerald-700 text-white shadow-sm">
            <Leaf className="h-6 w-6" />
          </div>
          <h1 className="mt-4 text-2xl font-extrabold text-slate-900">Create your account</h1>
          <p className="mt-1 text-sm text-slate-500">
            Personalise your electricity region and monthly carbon goal.
          </p>
        </div>

        <form onSubmit={handleSubmit} className="mt-6 space-y-4">
          {error && <Toast type="error" message={error} onClose={() => setError('')} />}

          <div>
            <label htmlFor="reg-name" className="eco-label">
              Full Name
            </label>
            <input
              id="reg-name"
              type="text"
              required
              value={form.name}
              onChange={handleChange('name')}
              placeholder="e.g. Aarav Sharma"
              className="eco-input"
            />
          </div>

          <div>
            <label htmlFor="reg-email" className="eco-label">
              Email address
            </label>
            <input
              id="reg-email"
              type="email"
              required
              autoComplete="email"
              value={form.email}
              onChange={handleChange('email')}
              placeholder="you@example.com"
              className="eco-input"
            />
          </div>

          <div>
            <label htmlFor="reg-password" className="eco-label">
              Password (min. 6 characters)
            </label>
            <input
              id="reg-password"
              type="password"
              required
              autoComplete="new-password"
              value={form.password}
              onChange={handleChange('password')}
              placeholder="Create a secure password"
              className="eco-input"
            />
          </div>

          <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
            <div>
              <label htmlFor="reg-region" className="eco-label">
                Electricity Grid
              </label>
              <select
                id="reg-region"
                value={form.electricity_region}
                onChange={handleChange('electricity_region')}
                className="eco-input"
              >
                <option value="IN">India (CEA)</option>
                <option value="US">United States (EPA)</option>
                <option value="GB">United Kingdom (DESNZ)</option>
              </select>
            </div>

            <div>
              <label htmlFor="reg-budget" className="eco-label">
                Monthly Budget (kg)
              </label>
              <input
                id="reg-budget"
                type="number"
                min="1"
                max="50000"
                step="1"
                required
                value={form.monthly_budget_kg}
                onChange={handleChange('monthly_budget_kg')}
                className="eco-input"
              />
            </div>
          </div>

          <button type="submit" disabled={submitting} className="eco-btn-primary w-full py-3">
            <UserPlus className="h-4 w-4" />
            {submitting ? 'Creating account...' : 'Create Account'}
          </button>
        </form>

        <p className="mt-6 text-center text-sm text-slate-600">
          Already have an account?{' '}
          <Link to="/login" className="font-semibold text-eco-700 hover:underline">
            Log in
          </Link>
        </p>
      </div>
    </div>
  );
}
