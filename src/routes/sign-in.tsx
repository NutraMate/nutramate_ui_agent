import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { InvalidCredentialsError, useAuthStore } from "@/store/authStore";
import { createFileRoute, useNavigate } from "@tanstack/react-router";
import { useId, useState } from "react";
import { toast } from "sonner";

export const Route = createFileRoute("/sign-in")({
  component: Page,
});

export default function Page() {
  const login = useAuthStore((state) => state.login);
  const navigate = useNavigate();

  const userNameId = useId();
  const passwordId = useId();

  const [userName, setUserName] = useState("");
  const [password, setPassword] = useState("");
  const [isPending, setIsPending] = useState(false);

  return (
    <div>
      <Label htmlFor={userNameId}>User Name</Label>
      <Input
        placeholder="User Name"
        disabled={isPending}
        id={userNameId}
        value={userName}
        onChange={(e) => setUserName(e.target.value)}
      />

      <Label htmlFor={passwordId}>Password</Label>
      <Input
        placeholder="Password"
        disabled={isPending}
        id={passwordId}
        value={password}
        type="password"
        onChange={(e) => setPassword(e.target.value)}
      />

      <Button
        disabled={isPending}
        onClick={async () => {
          setIsPending(true);
          try {
            await login(userName, password);
          } catch (e) {
            console.error(e);
            if (e instanceof InvalidCredentialsError) {
              toast.error("The username or password you entered is incorrect.");
              return;
            }
            toast.error(
              "Something went wrong while signing in. Please try again later.",
            );
            return;
          } finally {
            setIsPending(false);
          }
          await navigate({ to: "/" });
        }}
      >
        Sign In
      </Button>
    </div>
  );
}
