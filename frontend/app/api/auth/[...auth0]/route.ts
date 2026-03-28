import { handleAuth, handleLogin, handleCallback } from "@auth0/nextjs-auth0";

export const GET = handleAuth({
  login: handleLogin({
    authorizationParams: {
      audience: process.env.AUTH0_AUDIENCE,
      scope: "openid profile email",
    },
    returnTo: "/dashboard",
  }),
  callback: handleCallback({
    afterCallback: async (_req: any, session: any) => {
      return session;
    },
  }),
  signup: handleLogin({
    authorizationParams: {
      audience: process.env.AUTH0_AUDIENCE,
      scope: "openid profile email",
      screen_hint: "signup",
    },
    returnTo: "/dashboard",
  }),
});