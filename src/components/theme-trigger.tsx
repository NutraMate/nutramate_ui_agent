import { useTheme } from "next-themes";
import { Sun, Moon } from "lucide-react";

export default function ThemeTrigger() {
  const { theme,setTheme } = useTheme();

  const Icon = theme === "dark" ? Sun : Moon;

  return (
    <Icon onClick={() => setTheme(theme === "dark" ? "light" : "dark")} />
  );
}
