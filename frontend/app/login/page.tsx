"use client";

import React, { useEffect, useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { AlertCircle, Sprout, UserCheck } from "lucide-react";
import { useAuth } from "../../hooks/useAuth";
import { apiRequest } from "../../services/api";

export default function LoginPage() {
  const router = useRouter();
  const { token, loginWithToken } = useAuth();
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);

  useEffect(() => {
    if (token) router.replace("/dashboard");
  }, [token, router]);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    setLoading(true);
    try {
      const res = await apiRequest<{ access_token: string }>("/login", {
        method: "POST",
        body: JSON.stringify({ email, password }),
      });
      await loginWithToken(res.access_token);
      router.push("/dashboard");
    } catch (err: any) {
      setError(err.message || "Invalid email or password");
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="min-h-screen bg-field flex flex-col justify-center px-4 py-10">
      <div className="mx-auto w-full max-w-md rounded-2xl border border-canopy/10 bg-white p-7 shadow-soft">
        <Link href="/" className="flex items-center gap-2.5 mb-6">
          <div className="grid h-9 w-9 place-items-center rounded-lg bg-canopy text-white">
            <Sprout className="h-5 w-5 text-emerald-300" />
          </div>
          <div>
            <span className="text-base font-bold text-canopy block leading-none">YieldSense AI</span>
            <span className="text-[11px] text-soil">Sign in to your agricultural workspace</span>
          </div>
        </Link>

        <h1 className="text-xl font-bold text-canopy mb-1">Welcome back</h1>
        <p className="text-xs text-ink/60 mb-5">Enter your registered email and password to continue.</p>

        {error && (
          <div className="mb-4 flex items-center gap-2 rounded-lg border border-rose-200 bg-rose-50 p-3 text-xs font-medium text-rose-800">
            <AlertCircle className="h-4 w-4 shrink-0" />
            <span>{error}</span>
          </div>
        )}

        <form onSubmit={handleSubmit} className="space-y-4">
          <div>
            <label className="block text-xs font-semibold text-ink/75 mb-1">Email Address</label>
            <input
              type="email"
              required
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              placeholder="farmer@yieldsense.ai"
              className="h-11 w-full rounded-lg border border-canopy/15 bg-field px-3.5 text-sm outline-none focus:border-canopy"
            />
          </div>
          <div>
            <label className="block text-xs font-semibold text-ink/75 mb-1">Password</label>
            <input
              type="password"
              required
              minLength={8}
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              placeholder="Minimum 8 characters"
              className="h-11 w-full rounded-lg border border-canopy/15 bg-field px-3.5 text-sm outline-none focus:border-canopy"
            />
          </div>
          <button
            type="submit"
            disabled={loading}
            className="h-11 w-full rounded-lg bg-canopy text-sm font-bold text-white flex items-center justify-center gap-2 hover:bg-canopy/90 disabled:opacity-50"
          >
            <UserCheck className="h-4 w-4" />
            {loading ? "Signing in..." : "Sign In"}
          </button>
        </form>

        <p className="mt-5 text-center text-xs text-ink/65">
          New to YieldSense AI?{" "}
          <Link href="/register" className="font-bold text-canopy hover:underline">
            Create an account
          </Link>
        </p>
      </div>
    </div>
  );
}
