import { Navigate, Route, Routes, useLocation } from "react-router-dom";
import type { ReactNode } from "react";
import { useAuth } from "./auth";
import { LiveProvider } from "./live";
import { CAMERA_ROLES, MANAGEMENT_ROLES, canAccess, homeFor } from "./lib/roles";
import type { Role } from "./types";
import { Layout } from "./components/Layout";
import { Spinner } from "./components/ui";
import LoginPage from "./pages/LoginPage";
import SecurityPage from "./pages/SecurityPage";
import ManagementPage from "./pages/ManagementPage";
import CameraPage from "./pages/CameraPage";
import CounselorPage from "./pages/CounselorPage";
import DistrictPage from "./pages/DistrictPage";
import Sim112Page from "./pages/Sim112Page";
import TaskPage from "./pages/TaskPage";
import AccountPage from "./pages/AccountPage";

function Protected({ roles, children }: { roles: Role[]; children: ReactNode }) {
  const { user, token, loading } = useAuth();
  const location = useLocation();
  if (loading) return <Spinner label="Oturum denetleniyor…" full />;
  if (!user || !token) return <Navigate to="/giris" replace state={{ from: location.pathname }} />;
  if (!canAccess(user.role, roles)) return <Navigate to={homeFor(user.role)} replace />;
  return (
    <LiveProvider token={token}>
      <Layout>{children}</Layout>
    </LiveProvider>
  );
}

function Home() {
  const { user, loading } = useAuth();
  if (loading) return <Spinner label="Yükleniyor…" full />;
  return <Navigate to={homeFor(user?.role)} replace />;
}

export default function App() {
  return (
    <Routes>
      <Route path="/" element={<Home />} />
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
  );
}
