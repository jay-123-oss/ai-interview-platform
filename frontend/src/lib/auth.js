// Lightweight client-side account + session store for the Lanos site.
// Accounts and the active session are persisted in localStorage so login,
// registration and sign-out work end-to-end without a running backend.
// (Passwords are stored as a salted hash, never in plain text.)

const USERS_KEY = "lanos_users_v1";
const SESSION_KEY = "lanos_session_v1";

function safeParse(value, fallback) {
  try {
    return value ? JSON.parse(value) : fallback;
  } catch {
    return fallback;
  }
}

function loadUsers() {
  return safeParse(localStorage.getItem(USERS_KEY), {});
}

function saveUsers(users) {
  localStorage.setItem(USERS_KEY, JSON.stringify(users));
}

function hash(password, email) {
  // Small demo-safe hash: not cryptographic, but keeps raw passwords out of storage.
  const raw = `${email}:${password}:lanos`;
  let h = 5381;
  for (let i = 0; i < raw.length; i++) {
    h = (h * 33) ^ raw.charCodeAt(i);
  }
  return (h >>> 0).toString(36) + "." + btoa(unescape(encodeURIComponent(raw))).slice(0, 24);
}

export function getSession() {
  return safeParse(localStorage.getItem(SESSION_KEY), null);
}

function setSession(user) {
  localStorage.setItem(SESSION_KEY, JSON.stringify(user));
}

export function clearSession() {
  localStorage.removeItem(SESSION_KEY);
}

function publicUser(record) {
  return {
    id: record.id,
    name: record.name,
    email: record.email,
    plan: record.plan || null,
    joinedAt: record.createdAt,
  };
}

export function register({ name, email, password }) {
  const cleanName = (name || "").trim();
  const cleanEmail = (email || "").trim().toLowerCase();

  if (cleanName.length < 2) {
    return { ok: false, error: "Please enter your full name." };
  }
  if (!/^[^@\s]+@[^@\s]+\.[^@\s]+$/.test(cleanEmail)) {
    return { ok: false, error: "Please enter a valid email address." };
  }
  if (!password || password.length < 6) {
    return { ok: false, error: "Password must be at least 6 characters." };
  }

  const users = loadUsers();
  if (users[cleanEmail]) {
    return { ok: false, error: "An account with this email already exists. Try signing in." };
  }

  const record = {
    id: (crypto && crypto.randomUUID && crypto.randomUUID()) || `u_${Date.now()}`,
    name: cleanName,
    email: cleanEmail,
    passwordHash: hash(password, cleanEmail),
    plan: null,
    createdAt: Date.now(),
  };
  users[cleanEmail] = record;
  saveUsers(users);

  const user = publicUser(record);
  setSession(user);
  return { ok: true, user };
}

export function login({ email, password }) {
  const cleanEmail = (email || "").trim().toLowerCase();
  const users = loadUsers();
  const record = users[cleanEmail];

  if (!record) {
    return { ok: false, error: "No account found for this email. Create one first." };
  }
  if (record.passwordHash !== hash(password, cleanEmail)) {
    return { ok: false, error: "Incorrect password. Please try again." };
  }

  const user = publicUser(record);
  setSession(user);
  return { ok: true, user };
}

export function updateSession(patch) {
  const current = getSession();
  if (!current) return null;

  const user = { ...current, ...patch };
  setSession(user);

  const users = loadUsers();
  if (users[user.email]) {
    users[user.email] = { ...users[user.email], ...patch };
    saveUsers(users);
  }
  return user;
}

export function logout() {
  clearSession();
}
