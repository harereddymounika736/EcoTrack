import React, { createContext, useCallback, useContext, useEffect, useRef, useState } from 'react';
import {
  createUserWithEmailAndPassword,
  onIdTokenChanged,
  signInWithEmailAndPassword,
  signOut,
  updateProfile,
} from 'firebase/auth';
import { api, getToken, setToken } from '../api/client';
import { firebaseAuth, isFirebaseEnabled } from '../firebase';

const AuthContext = createContext(null);

function formatFirebaseError(err) {
  const code = err?.code || '';
  switch (code) {
    case 'auth/email-already-in-use':
      return 'An account with this email already exists.';
    case 'auth/invalid-email':
      return 'Please enter a valid email address.';
    case 'auth/weak-password':
      return 'Password must be at least 6 characters long.';
    case 'auth/invalid-credential':
    case 'auth/wrong-password':
    case 'auth/user-not-found':
      return 'Invalid email or password.';
    case 'auth/too-many-requests':
      return 'Too many attempts. Please wait a moment and try again.';
    case 'auth/network-request-failed':
      return 'Network error contacting Firebase Authentication. Check your connection.';
    case 'auth/operation-not-allowed':
      return 'Email/Password sign-in is not enabled in your Firebase Console.';
    case 'auth/user-disabled':
      return 'This account has been disabled. Please contact support.';
    case 'auth/invalid-api-key':
    case 'auth/configuration-not-found':
      return 'Firebase Authentication is not configured properly on the frontend. Check frontend/.env and restart the dev server.';
    default:
      return err?.message || 'Authentication failed. Please try again.';
  }
}

const MISSING_FRONTEND_FIREBASE_MSG =
  'Firebase Authentication is enabled on the backend, but frontend/.env is missing your Firebase Web App config (VITE_FIREBASE_API_KEY, VITE_FIREBASE_PROJECT_ID, etc.). Add those values to EcoTrack/frontend/.env and restart Vite.';

const MISSING_BACKEND_FIREBASE_MSG =
  'Firebase Authentication is enabled in the frontend, but the backend server is not connected to Firebase Admin SDK. Configure FIREBASE_CREDENTIALS_PATH (or FIREBASE_SERVICE_ACCOUNT_JSON) on the backend and redeploy.';

export function AuthProvider({ children }) {
  const [user, setUser] = useState(null);
  const [loading, setLoading] = useState(true);
  const authActionInFlightRef = useRef(false);

  const ensureFrontendMatchesBackend = useCallback(async () => {
    try {
      const cfg = await api.getAuthConfig();
      if (!isFirebaseEnabled && cfg?.auth_mode === 'firebase_auth') {
        throw new Error(MISSING_FRONTEND_FIREBASE_MSG);
      }
      if (isFirebaseEnabled && cfg?.auth_mode && cfg.auth_mode !== 'firebase_auth') {
        throw new Error(MISSING_BACKEND_FIREBASE_MSG);
      }
    } catch (err) {
      if (
        err?.message === MISSING_FRONTEND_FIREBASE_MSG ||
        err?.message === MISSING_BACKEND_FIREBASE_MSG
      ) {
        throw err;
      }
      // If config endpoint is unreachable, let the subsequent call surface the connection error
    }
  }, []);

  const loadLocalUser = useCallback(async () => {
    try {
      const cfg = await api.getAuthConfig();
      if (cfg?.auth_mode === 'firebase_auth') {
        // Backend expects Firebase ID tokens, so do not call protected endpoints with a stale local JWT
        setToken(null);
        setUser(null);
        setLoading(false);
        return;
      }
    } catch {
      // Proceed to token check if config endpoint is temporarily unavailable
    }

    if (!getToken()) {
      setUser(null);
      setLoading(false);
      return;
    }
    try {
      const data = await api.getMe();
      setUser(data.user);
    } catch {
      setToken(null);
      setUser(null);
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    if (isFirebaseEnabled && firebaseAuth) {
      const unsubscribe = onIdTokenChanged(firebaseAuth, async (fbUser) => {
        if (!fbUser) {
          setToken(null);
          setUser(null);
          setLoading(false);
          return;
        }
        // Let login() / register() finish profile loading or syncing before listener runs
        if (authActionInFlightRef.current) {
          return;
        }
        try {
          await ensureFrontendMatchesBackend();
          const idToken = await fbUser.getIdToken();
          setToken(idToken);
          const data = await api.getMe();
          if (!authActionInFlightRef.current) {
            setUser(data.user);
          }
        } catch {
          if (!authActionInFlightRef.current) {
            setToken(null);
            setUser(null);
          }
        } finally {
          setLoading(false);
        }
      });
      return () => unsubscribe();
    }

    loadLocalUser();
    return undefined;
  }, [loadLocalUser, ensureFrontendMatchesBackend]);

  const login = async (email, password) => {
    await ensureFrontendMatchesBackend();
    if (isFirebaseEnabled && firebaseAuth) {
      authActionInFlightRef.current = true;
      let signedIn = false;
      try {
        const cred = await signInWithEmailAndPassword(firebaseAuth, email, password);
        signedIn = true;
        const idToken = await cred.user.getIdToken();
        setToken(idToken);
        const data = await api.getMe();
        setUser(data.user);
        return data.user;
      } catch (err) {
        if (signedIn) {
          try {
            await signOut(firebaseAuth);
          } catch {
            // Ignore sign-out cleanup error
          }
          setToken(null);
          setUser(null);
        }
        throw new Error(formatFirebaseError(err));
      } finally {
        authActionInFlightRef.current = false;
        setLoading(false);
      }
    }

    const data = await api.login({ email, password });
    setToken(data.token);
    setUser(data.user);
    return data.user;
  };

  const register = async (payload) => {
    await ensureFrontendMatchesBackend();
    if (isFirebaseEnabled && firebaseAuth) {
      authActionInFlightRef.current = true;
      let createdUser = false;
      try {
        const cred = await createUserWithEmailAndPassword(
          firebaseAuth,
          payload.email,
          payload.password
        );
        createdUser = true;
        if (payload.name) {
          await updateProfile(cred.user, { displayName: payload.name });
        }
        const idToken = await cred.user.getIdToken(true);
        setToken(idToken);
        const data = await api.syncProfile({
          name: payload.name,
          electricity_region: payload.electricity_region,
          monthly_budget_kg: payload.monthly_budget_kg,
        });
        setUser(data.user);
        return data.user;
      } catch (err) {
        if (createdUser) {
          try {
            await signOut(firebaseAuth);
          } catch {
            // Ignore sign-out cleanup error
          }
          setToken(null);
          setUser(null);
        }
        throw new Error(formatFirebaseError(err));
      } finally {
        authActionInFlightRef.current = false;
        setLoading(false);
      }
    }

    const data = await api.register(payload);
    setToken(data.token);
    setUser(data.user);
    return data.user;
  };

  const logout = async () => {
    if (isFirebaseEnabled && firebaseAuth) {
      try {
        await signOut(firebaseAuth);
      } catch {
        // Ignore sign-out errors and clear local session
      }
    }
    setToken(null);
    setUser(null);
  };

  const refreshUser = async () => {
    const data = await api.getMe();
    setUser(data.user);
    return data.user;
  };

  return (
    <AuthContext.Provider
      value={{ user, loading, login, register, logout, refreshUser, setUser, isFirebaseEnabled }}
    >
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth() {
  const ctx = useContext(AuthContext);
  if (!ctx) {
    throw new Error('useAuth must be used inside an AuthProvider');
  }
  return ctx;
}
