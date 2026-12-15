import { BrowserRouter, Routes, Route, Navigate, useLocation } from "react-router-dom";
import { AuthProvider, useAuth } from "./context/AuthContext";
import Login from "./pages/Login";
import Signup from "./pages/Signup";
import Nexus from "./pages/Nexus";
import SyncStage from "./pages/SyncStage";

function ProtectedRoute({ children }) {
  const { token, authReady } = useAuth();
  const location = useLocation();
  if (!authReady) return null;
  if (!token) return <Navigate to="/login" state={{ from: location }} replace />;
  return children;
}

function PublicOnlyRoute({ children }) {
  const { token, authReady } = useAuth();
  const location = useLocation();
  if (!authReady) return null;
  if (token) return <Navigate to={location.state?.from?.pathname || "/nexus"} replace />;
  return children;
}

function RootRedirect() {
  const { token, authReady } = useAuth();
  if (!authReady) return null;
  return <Navigate to={token ? "/nexus" : "/login"} replace />;
}

function App() {
  return (
    <AuthProvider>
      <BrowserRouter>
        <Routes>
          <Route
            path="/login"
            element={
              <PublicOnlyRoute>
                <Login />
              </PublicOnlyRoute>
            }
          />
          <Route
            path="/signup"
            element={
              <PublicOnlyRoute>
                <Signup />
              </PublicOnlyRoute>
            }
          />
          <Route
            path="/nexus"
            element={
              <ProtectedRoute>
                <Nexus />
              </ProtectedRoute>
            }
          />
          <Route
            path="/stage/:code"
            element={
              <ProtectedRoute>
                <SyncStage />
              </ProtectedRoute>
            }
          />
          <Route path="/" element={<RootRedirect />} />
          <Route path="*" element={<RootRedirect />} />
        </Routes>
      </BrowserRouter>
    </AuthProvider>
  );
}

export default App;
