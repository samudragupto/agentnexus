"use client";

export default function LoginButton() {
  return (
    <a
      href="/api/auth/login"
      className="inline-flex h-10 items-center justify-center rounded-lg bg-primary px-6 text-sm font-medium text-primary-foreground transition-colors hover:bg-primary/90"
    >
      Sign In
    </a>
  );
}