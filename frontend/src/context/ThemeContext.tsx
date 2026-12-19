"use client";

import React, { createContext, useContext, useEffect, useState, useCallback } from "react";
import { ThemeMode } from "@/types";

interface ThemeContextType {
  theme: ThemeMode;
  toggleTheme: () => void;
}

const ThemeContext = createContext<ThemeContextType | undefined>(undefined);

/**
 * Theme provider that manages dark/light mode state.
 * Persists preference to localStorage and applies data-theme attribute to <html>.
 */
export function ThemeProvider({ children }: { children: React.ReactNode }) {
  const hydrated = React.useSyncExternalStore(() => () => {}, () => true, () => false);
  const [theme, setTheme] = useState<ThemeMode>(() => {
    if (typeof window !== "undefined") {
      const saved = localStorage.getItem("airq-theme") as ThemeMode | null;
      if (saved === "light" || saved === "dark") {
        return saved;
      }
    }
    return "dark";
  });

  // Apply theme to document
  useEffect(() => {
    document.documentElement.setAttribute("data-theme", theme);
    localStorage.setItem("airq-theme", theme);
  }, [theme]);

  const toggleTheme = useCallback(() => {
    setTheme((prev) => (prev === "dark" ? "light" : "dark"));
  }, []);

  // Always provide context value — before mount, use defaults to avoid SSR errors
  return (
    <ThemeContext.Provider value={{ theme: hydrated ? theme : "dark", toggleTheme }}>
      {children}
    </ThemeContext.Provider>
  );
}

/**
 * Hook to access theme context
 */
export function useTheme() {
  const context = useContext(ThemeContext);
  if (!context) {
    throw new Error("useTheme must be used within a ThemeProvider");
  }
  return context;
}
