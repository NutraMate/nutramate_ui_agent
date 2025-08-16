import { useState, useId } from "react";
import logo from "@/assets/logo.webp";
import bgImage from "@/assets/sign-in-background.webp";
import { ArrowRight, Shield, Zap, LoaderCircle } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Label } from "@/components/ui/label";
import { InvalidCredentialsError, useAuthStore } from "@/stores/auth-store";
import { createFileRoute, useNavigate } from "@tanstack/react-router";
import { toast } from "sonner";
import { Input } from "@/components/ui/input";
import { error } from "@tauri-apps/plugin-log";

export const Route = createFileRoute("/sign-in")({
  component: Page,
});

export default function Page() {
  const login = useAuthStore((state) => state.login);
  const navigate = useNavigate();

  const usernameId = useId();
  const passwordId = useId();

  const [username, setUsername] = useState("");
  const [password, setPassword] = useState("");
  const [isPending, setIsPending] = useState(false);

  async function handleSignIn() {
    if (isPending || username.trim() === "" || password.trim() === "") {
      return;
    }

    setIsPending(true);
    try {
      await login(username, password);
      await navigate({ to: "/" });
    } catch (e) {
      if (e instanceof InvalidCredentialsError) {
        toast.error("The username or password you entered is incorrect.");
        return;
      }
      toast.error(
        "Something went wrong while signing in. Please try again later.",
      );
      console.error(e);
      error(`Failed to sign in: ${e}`);
      return;
    } finally {
      setIsPending(false);
    }
  }

  return (
    <div className="relative flex min-h-screen items-center justify-center overflow-hidden p-4">
      <img
        src={bgImage}
        alt="Background"
        className="-z-10 absolute inset-0 h-full w-full object-cover brightness-40"
      />

      {/* Main container */}
      <div className="relative grid w-full max-w-6xl grid-cols-2 items-center gap-x-8">
        {/* Left side - Branding */}
        <div className="space-y-8 text-white">
          <div className="space-y-2">
            <img src={logo} alt="NutraMate Logo" className="w-xs" />
            <p className="text-white/80 text-xl leading-relaxed">
              Empowering pharmacies with AI
            </p>
          </div>

          <div className="space-y-6">
            <div className="flex items-center space-x-4 rounded-xl border border-white/10 bg-white/5 p-4 backdrop-blur-sm">
              <div className="flex h-10 w-10 items-center justify-center rounded-lg bg-emerald-500/20">
                <Shield className="h-5 w-5 text-emerald-400" />
              </div>
              <div>
                <h3 className="font-semibold text-white">Secure & Private</h3>
                <p className="text-sm text-white/70">
                  Your data is encrypted and protected
                </p>
              </div>
            </div>

            <div className="flex items-center space-x-4 rounded-xl border border-white/10 bg-white/5 p-4 backdrop-blur-sm">
              <div className="flex h-10 w-10 items-center justify-center rounded-lg bg-blue-500/20">
                <Zap className="h-5 w-5 text-blue-400" />
              </div>
              <div>
                <h3 className="font-semibold text-white">AI-Powered Agent</h3>
                <p className="text-sm text-white/70">
                  Automated prescription handling with precision
                </p>
              </div>
            </div>
          </div>
        </div>

        {/* Right side - Sign in form */}
        <div className="mx-auto flex w-full max-w-md flex-col gap-y-4">
          <div className="rounded-2xl border border-white/20 bg-white/10 p-8 shadow-2xl backdrop-blur-xl">
            <div className="space-y-6">
              <div className="space-y-2 text-center">
                <h2 className="font-bold text-2xl text-white">Welcome Back!</h2>
                <p className="text-white/80">Sign in to continue</p>
              </div>

              <div className="space-y-6">
                <div className="space-y-4">
                  <div className="space-y-2">
                    <Label
                      htmlFor={usernameId}
                      className="font-medium text-sm text-white/80"
                    >
                      Username
                    </Label>
                    <Input
                      id={usernameId}
                      placeholder="Enter your username"
                      disabled={isPending}
                      value={username}
                      required
                      onKeyDown={(e) => {
                        if (e.key === "Enter") {
                          handleSignIn();
                        }
                      }}
                      onChange={(e) => setUsername(e.target.value)}
                      className="w-full rounded-xl border border-white/20 bg-white/5 px-4 py-3 text-white placeholder-slate-400 transition-all duration-200 focus:border-transparent focus:outline-none focus:ring-2 focus:ring-emerald-500"
                    />
                  </div>

                  <div className="space-y-2">
                    <Label
                      htmlFor={passwordId}
                      className="font-medium text-sm text-white/80"
                    >
                      Password
                    </Label>
                    <div className="relative">
                      <Input
                        id={passwordId}
                        type="password"
                        placeholder="Enter your password"
                        disabled={isPending}
                        value={password}
                        required
                        onKeyDown={(e) => {
                          if (e.key === "Enter") {
                            handleSignIn();
                          }
                        }}
                        onChange={(e) => setPassword(e.target.value)}
                        className="w-full rounded-xl border border-white/20 bg-white/5 px-4 py-3 pr-12 text-white placeholder-slate-400 transition-all duration-200 focus:border-transparent focus:outline-none focus:ring-2 focus:ring-emerald-500"
                      />
                    </div>
                  </div>
                </div>

                <Button
                  onClick={handleSignIn}
                  disabled={
                    username.trim() === "" ||
                    password.trim() === "" ||
                    isPending
                  }
                  className="group flex w-full transform items-center justify-center gap-2 rounded-xl bg-gradient-to-r from-emerald-500 to-blue-600 font-semibold text-white transition-all duration-300 hover:scale-105 hover:from-emerald-600 hover:to-blue-700 hover:shadow-lg disabled:transform-none disabled:cursor-not-allowed disabled:opacity-50"
                >
                  {isPending ? (
                    <LoaderCircle className="animate-spin" />
                  ) : (
                    <>
                      <span>Sign In</span>
                      <ArrowRight className="translate-y-px transition-transform duration-200 group-hover:translate-x-1" />
                    </>
                  )}
                </Button>
              </div>
            </div>
          </div>

          <p className="text-center text-sm text-white/90">
            © 2025 NutraMate Technologies Inc. - All rights reserved.
          </p>
        </div>
      </div>
    </div>
  );
}
