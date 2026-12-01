import { BrowserRouter, Navigate, Route, Routes } from "react-router-dom";
import { AppProvider } from "./context/AppContext";
import { AuthProvider, useAuth } from "./context/AuthContext";
import { ToastProvider } from "./context/ToastContext";
import { PublicOnly, RequireAuth } from "./components/auth/RouteGuards";
import HomePage from "./pages/HomePage";
import SignInPage from "./pages/SignInPage";
import SignUpPage from "./pages/SignUpPage";
import MyBlogsPage from "./pages/MyBlogsPage";
import AccountPage from "./pages/AccountPage";
import ForgotPasswordPage from "./pages/ForgotPasswordPage";
import ResetPasswordPage from "./pages/ResetPasswordPage";

/** Studio state is keyed by the signed-in user, so signing out (or in
 * as someone else) starts from a clean slate and never shows the
 * previous user's post. */
function UserScopedApp() {
  const { user } = useAuth();
  return (
    <AppProvider key={user?.id ?? "anon"}>
      <Routes>
        <Route path="/signin" element={<PublicOnly><SignInPage /></PublicOnly>} />
        <Route path="/signup" element={<PublicOnly><SignUpPage /></PublicOnly>} />
        <Route path="/forgot-password" element={<PublicOnly><ForgotPasswordPage /></PublicOnly>} />
        {/* Not PublicOnly: a reset link must work even in a browser that's signed in. */}
        <Route path="/reset-password" element={<ResetPasswordPage />} />
        <Route path="/" element={<RequireAuth><HomePage /></RequireAuth>} />
        <Route path="/blogs" element={<RequireAuth><MyBlogsPage /></RequireAuth>} />
        <Route path="/account" element={<RequireAuth><AccountPage /></RequireAuth>} />
        <Route path="*" element={<Navigate to="/" replace />} />
      </Routes>
    </AppProvider>
  );
}

export default function App() {
  return (
    <ToastProvider>
      <BrowserRouter>
        <AuthProvider>
          <UserScopedApp />
        </AuthProvider>
      </BrowserRouter>
    </ToastProvider>
  );
}
