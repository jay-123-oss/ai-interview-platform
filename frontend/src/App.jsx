import { useCallback, useEffect, useState } from "react";
import "./index.css";
import { getSession, logout as clearAuth, updateSession } from "./lib/auth";
import Navbar from "./components/Navbar";
import Hero from "./components/Hero";
import HangingCards from "./components/HangingCards";
import Plans from "./components/Plans";
import Founder from "./components/Founder";
import MapSection from "./components/MapSection";
import CtaBanner from "./components/CtaBanner";
import Footer from "./components/Footer";
import AuthModal from "./components/AuthModal";
import { Check } from "./components/icons";

function firstName(name = "") {
  return name.trim().split(" ")[0] || "there";
}

export default function App() {
  const [user, setUser] = useState(null);
  const [authOpen, setAuthOpen] = useState(false);
  const [authMode, setAuthMode] = useState("login");
  const [pendingPlan, setPendingPlan] = useState(null);
  const [toast, setToast] = useState(null);

  useEffect(() => {
    setUser(getSession());
  }, []);

  useEffect(() => {
    if (!toast) return;
    const timer = setTimeout(() => setToast(null), 3400);
    return () => clearTimeout(timer);
  }, [toast]);

  const showToast = useCallback((msg) => setToast({ msg, id: Date.now() }), []);

  const openAuth = (mode = "login") => {
    setAuthMode(mode);
    setAuthOpen(true);
  };

  const handleAuthSuccess = (nextUser, mode) => {
    let finalUser = nextUser;
    if (pendingPlan) {
      finalUser = updateSession({ plan: pendingPlan }) || nextUser;
      showToast(`You're all set on the ${pendingPlan} plan.`);
      setPendingPlan(null);
    } else {
      showToast(
        mode === "register"
          ? `Welcome to Lanos, ${firstName(finalUser.name)}!`
          : `Welcome back, ${firstName(finalUser.name)}!`
      );
    }
    setUser(finalUser);
    setAuthOpen(false);
  };

  const handleLogout = () => {
    clearAuth();
    setUser(null);
    showToast("You've been signed out.");
  };

  const choosePlan = (plan) => {
    if (user) {
      const updated = updateSession({ plan: plan.name });
      setUser(updated);
      showToast(`You're now on the ${plan.name} plan.`);
    } else {
      setPendingPlan(plan.name);
      openAuth("register");
    }
  };

  return (
    <>
      <Navbar user={user} onAuth={openAuth} onLogout={handleLogout} />

      <main>
        <Hero onJoin={() => openAuth("register")} />
        <HangingCards />
        <Plans onChoose={choosePlan} user={user} />
        <Founder />
        <MapSection />
        <CtaBanner onJoin={() => openAuth("register")} />
      </main>

      <Footer />

      <AuthModal
        open={authOpen}
        mode={authMode}
        setMode={setAuthMode}
        onClose={() => setAuthOpen(false)}
        onSuccess={handleAuthSuccess}
        pendingPlan={pendingPlan}
      />

      {toast && (
        <div className="toast" role="status" key={toast.id}>
          <Check />
          <span>{toast.msg}</span>
        </div>
      )}
    </>
  );
}
