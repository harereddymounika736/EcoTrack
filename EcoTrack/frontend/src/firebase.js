/**
 * Optional Firebase Web SDK initialization for Firebase Authentication.
 *
 * When VITE_FIREBASE_API_KEY and VITE_FIREBASE_PROJECT_ID are configured in
 * frontend/.env, EcoTrack uses Firebase Authentication (Email/Password) and
 * sends the verified Firebase ID token to the Flask backend on every request.
 *
 * When those variables are not set, `isFirebaseEnabled` is false and the app
 * cleanly falls back to the Flask backend's local JWT authentication.
 */

import { initializeApp, getApps } from 'firebase/app';
import { browserLocalPersistence, getAuth, setPersistence } from 'firebase/auth';

const firebaseConfig = {
  apiKey: import.meta.env.VITE_FIREBASE_API_KEY,
  authDomain: import.meta.env.VITE_FIREBASE_AUTH_DOMAIN,
  projectId: import.meta.env.VITE_FIREBASE_PROJECT_ID,
  storageBucket: import.meta.env.VITE_FIREBASE_STORAGE_BUCKET,
  messagingSenderId: import.meta.env.VITE_FIREBASE_MESSAGING_SENDER_ID,
  appId: import.meta.env.VITE_FIREBASE_APP_ID,
};

const hasPartialConfig = Boolean(
  (firebaseConfig.apiKey && !firebaseConfig.projectId) ||
    (!firebaseConfig.apiKey && firebaseConfig.projectId)
);

if (hasPartialConfig && import.meta.env.DEV) {
  console.warn(
    'EcoTrack Firebase config is incomplete: both VITE_FIREBASE_API_KEY and VITE_FIREBASE_PROJECT_ID are required.'
  );
}

export const isFirebaseEnabled = Boolean(
  firebaseConfig.apiKey && firebaseConfig.projectId
);

let app = null;
let firebaseAuth = null;

if (isFirebaseEnabled) {
  app = getApps().length ? getApps()[0] : initializeApp(firebaseConfig);
  firebaseAuth = getAuth(app);
  // Persist Firebase session reliably across browser refreshes and restarts
  setPersistence(firebaseAuth, browserLocalPersistence).catch(() => {
    // Ignore persistence errors in restricted browser storage environments
  });
}

export { app, firebaseAuth };
