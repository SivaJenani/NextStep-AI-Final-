import { useEffect, useRef, useState } from "react";
import { useNavigate } from "react-router-dom";
import client, { getApiErrorMessage } from "../api/client";
import { useAuth } from "../context/AuthContext";

// Public OAuth client ID. When it is missing the button renders nothing, so a
// build without the env var looks and behaves exactly as before.
const CLIENT_ID = (import.meta.env.VITE_GOOGLE_CLIENT_ID || "").trim();
const SCRIPT_SRC = "https://accounts.google.com/gsi/client";
const SLOW_HINT_MS = 8000;
const REQUEST_TIMEOUT_MS = 100000;

let scriptPromise = null;

function loadGoogleScript() {
  if (typeof window === "undefined") {
    return Promise.reject(new Error("Google sign-in is unavailable."));
  }
  if (window.google?.accounts?.id) {
    return Promise.resolve();
  }
  if (!scriptPromise) {
    scriptPromise = new Promise((resolve, reject) => {
      const existing = document.querySelector(`script[src="${SCRIPT_SRC}"]`);
      if (existing) {
        existing.addEventListener("load", () => resolve());
        existing.addEventListener("error", () => reject(new Error("Google sign-in could not load.")));
        return;
      }
      const script = document.createElement("script");
      script.src = SCRIPT_SRC;
      script.async = true;
      script.defer = true;
      script.addEventListener("load", () => resolve());
      script.addEventListener("error", () => reject(new Error("Google sign-in could not load.")));
      document.head.appendChild(script);
    });
  }
  return scriptPromise;
}

export default function GoogleSignInButton({ afterLogin = "/dashboard", onMessage, dividerPosition = "above" }) {
  const navigate = useNavigate();
  const { login } = useAuth();
  const holder = useRef(null);
  const messageRef = useRef(onMessage);
  const credentialHandler = useRef(null);
  const [busy, setBusy] = useState(false);
  const [ready, setReady] = useState(false);
  const [slow, setSlow] = useState(false);
  const slowTimer = useRef(null);

  messageRef.current = onMessage;

  credentialHandler.current = async (response) => {
    if (!response?.credential) {
      messageRef.current?.("Google sign-in did not return a token. Please try again.");
      return;
    }
    setBusy(true);
    setSlow(false);
    messageRef.current?.("");
    // The free backend can take up to a minute to wake from idle, so say so
    // instead of leaving the button looking dead.
    slowTimer.current = setTimeout(() => setSlow(true), SLOW_HINT_MS);
    try {
      const { data } = await client.post(
        "/auth/google",
        { credential: response.credential },
        { timeout: REQUEST_TIMEOUT_MS },
      );
      login(data);
      navigate(data.is_new_user ? "/profile" : afterLogin);
    } catch (error) {
      const noResponse = !error.response;
      messageRef.current?.(
        noResponse
          ? "We could not reach the server. It may still be waking up, so please try again in a minute."
          : getApiErrorMessage(error, "Unable to sign in with Google."),
      );
    } finally {
      clearTimeout(slowTimer.current);
      slowTimer.current = null;
      setSlow(false);
      setBusy(false);
    }
  };

  useEffect(() => {
    if (!CLIENT_ID) return undefined;
    let cancelled = false;

    loadGoogleScript()
      .then(() => {
        if (cancelled || !holder.current || !window.google?.accounts?.id) return;
        window.google.accounts.id.initialize({
          client_id: CLIENT_ID,
          callback: (response) => credentialHandler.current?.(response),
          auto_select: false,
          cancel_on_tap_outside: true,
        });
        const width = Math.min(Math.max(holder.current.offsetWidth || 320, 200), 400);
        window.google.accounts.id.renderButton(holder.current, {
          type: "standard",
          theme: "outline",
          size: "large",
          text: "continue_with",
          shape: "rectangular",
          logo_alignment: "left",
          width,
        });
        setReady(true);
      })
      .catch(() => {
        if (!cancelled) {
          messageRef.current?.("Google sign-in could not load. Please sign in with your email and password.");
        }
      });

    return () => {
      cancelled = true;
      clearTimeout(slowTimer.current);
    };
  }, []);

  if (!CLIENT_ID) return null;

  const divider = (
    <div className="flex items-center gap-3" aria-hidden="true">
      <span className="h-px flex-1 bg-slate-200" />
      <span className="font-mono text-[11px] uppercase tracking-[0.2em] text-slate-400">or</span>
      <span className="h-px flex-1 bg-slate-200" />
    </div>
  );

  return (
    <div className="mt-6">
      {dividerPosition === "above" && <div className="mb-4">{divider}</div>}
      <div className={`flex justify-center ${busy ? "pointer-events-none opacity-60" : ""}`} ref={holder} />
      {busy && (
        <p className="mt-3 text-center text-sm font-semibold text-slate-500">
          {slow
            ? "Waking the server, this can take up to a minute. Keep this page open."
            : "Signing you in with Google..."}
        </p>
      )}
      {!busy && !ready && <p className="mt-3 text-center text-sm text-slate-400">Loading Google sign-in...</p>}
      {dividerPosition === "below" && <div className="mt-6">{divider}</div>}
    </div>
  );
}
