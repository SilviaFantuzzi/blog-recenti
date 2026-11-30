import { SignIn, SignUp } from "@clerk/react";

export const SignInPage = () => (
  <main className="auth-page" data-testid="sign-in-page">
    <SignIn routing="path" path="/sign-in" signUpUrl="/sign-up" withSignUp />
  </main>
);

export const SignUpPage = () => (
  <main className="auth-page" data-testid="sign-up-page">
    <SignUp routing="path" path="/sign-up" signInUrl="/sign-in" />
  </main>
);
