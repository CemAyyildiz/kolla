import { Navigate, Route, Routes, useLocation } from "react-router-dom";
import { Suspense, lazy, type ReactNode } from "react";
import { useAuth } from "./auth";
import { LiveProvider } from "./live";
import { CAMERA_ROLES, MANAGEMENT_ROLES, canAccess, homeFor } from "./lib/roles";
import type { Role } from "./types";
import { Layout } from "./components/Layout";
import { Spinner } from "./components/ui";
const LandingPage = lazy(() => import("./pages/LandingPage"));
const LoginPage = lazy(() => import("./pages/LoginPage"));
const SecurityPage = lazy(() => import("./pages/SecurityPage"));
const ManagementPage = lazy(() => import("./pages/ManagementPage"));
const CameraPage = lazy(() => import("./pages/CameraPage"));
const CounselorPage = lazy(() => import("./pages/CounselorPage"));
const DistrictPage = lazy(() => import("./pages/DistrictPage"));
const Sim112Page = lazy(() => import("./pages/Sim112Page"));
const TaskPage = lazy(() => import("./pages/TaskPage"));
const AccountPage = lazy(() => import("./pages/AccountPage"));

function Protected({ roles, children }: { roles: Role[]; children: ReactNode }) {
  const { user, token, loading } = useAuth();
  const location = useLocation();
  if (loading) return <Spinner label="Oturum denetleniyor…" full />;
  if (!user || !token) return <Navigate to="/giris" replace state={{ from: location.pathname }} />;
  if (!canAccess(user.role, roles)) return <Navigate to={homeFor(user.role)} replace />;
  return (
    <LiveProvider token={token}>
      <Layout>
        <Suspense fallback={<Spinner />}>{children}</Suspense>
      </Layout>
    </LiveProvider>
  );
}

function Home() {
  const { user, loading } = useAuth();
  if (loading) return <Spinner label="Yükleniyor…" full />;
  return <Navigate to={user ? homeFor(user.role) : "/"} replace />;
}

/** Giriş yapmamış ziyaretçi tanıtım sayfasını görür; oturumu açık olan kendi ekranına gider. */
function Start() {
  const { user, loading } = useAuth();
  if (loading) return <Spinner label="Yükleniyor…" full />;
  if (user) return <Navigate to={homeFor(user.role)} replace />;
  return <LandingPage />;
}

export default function App() {
  return (
    <Suspense fallback={<Spinner label="Yükleniyor…" full />}>
    <Routes>
      <Route path="/" element={<Start />} />
      <Route path="/giris" element={<LoginPage />} />
      <Route path="/112" element={<Sim112Page />} />
      <Route path="/gorev/:token" element={<TaskPage />} />
      <Route path="/guvenlik" element={<Protected roles={["security"]}><SecurityPage /></Protected>} />
      <Route path="/yonetim" element={<Protected roles={MANAGEMENT_ROLES}><ManagementPage /></Protected>} />
      <Route path="/kamera" element={<Protected roles={CAMERA_ROLES}><CameraPage /></Protected>} />
      <Route path="/rehberlik" element={<Protected roles={["counselor"]}><CounselorPage /></Protected>} />
      <Route path="/ilce" element={<Protected roles={["district"]}><DistrictPage /></Protected>} />
      <Route
        path="/hesap"
        element={<Protected roles={[...CAMERA_ROLES, "counselor", "district"]}><AccountPage /></Protected>}
      />
      <Route path="*" element={<Home />} />
    </Routes>
    </Suspense>
  );
}
