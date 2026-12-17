import { Navigate, Route, Routes } from "react-router-dom";
import Protected from "./components/Protected";
import PublicLayout from "./layouts/PublicLayout";
import UserLayout from "./layouts/UserLayout";
import StaffLayout from "./layouts/StaffLayout";
import AdminLayout from "./layouts/AdminLayout";
import Landing from "./pages/Landing";
import Login from "./pages/Login";
import Register from "./pages/Register";
import NotFound from "./pages/NotFound";
import Dashboard from "./pages/user/Dashboard";
import Discover from "./pages/user/Discover";
import InstitutionDetail from "./pages/user/InstitutionDetail";
import Profile from "./pages/user/Profile";
import Planner from "./pages/user/Planner";
import LiveJourney from "./pages/user/LiveJourney";
import Journeys from "./pages/user/Journeys";
import Notifications from "./pages/user/Notifications";
import Assistance from "./pages/user/Assistance";
import StaffOverview from "./pages/staff/Overview";
import StaffAssistance from "./pages/staff/AssistanceQueue";
import StaffFacilities from "./pages/staff/FacilityStatus";
import StaffReports from "./pages/staff/Reports";
import Analytics from "./pages/admin/Analytics";
import InstitutionsAdmin from "./pages/admin/Institutions";
import BuildingsAdmin from "./pages/admin/Buildings";
import BuildingEditor from "./pages/admin/BuildingEditor";
import ServicesAdmin from "./pages/admin/Services";
import LocationsAdmin from "./pages/admin/Locations";
import FacilitiesAdmin from "./pages/admin/Facilities";
import CheckpointsAdmin from "./pages/admin/Checkpoints";
import ReportsAdmin from "./pages/admin/Reports";

export default function App() {
  return (
    <Routes>
      <Route element={<PublicLayout />}>
        <Route path="/" element={<Landing />} />
        <Route path="/login" element={<Login />} />
        <Route path="/register" element={<Register />} />
      </Route>
      <Route path="/app" element={<Protected roles={["user"]}><UserLayout /></Protected>}>
        <Route index element={<Dashboard />} />
        <Route path="discover" element={<Discover />} />
        <Route path="institutions/:id" element={<InstitutionDetail />} />
        <Route path="profile" element={<Profile />} />
        <Route path="plan" element={<Planner />} />
        <Route path="journey/:id" element={<LiveJourney />} />
        <Route path="journeys" element={<Journeys />} />
        <Route path="notifications" element={<Notifications />} />
        <Route path="assistance" element={<Assistance />} />
      </Route>
      <Route path="/staff" element={<Protected roles={["staff"]}><StaffLayout /></Protected>}>
        <Route index element={<StaffOverview />} />
        <Route path="assistance" element={<StaffAssistance />} />
        <Route path="facilities" element={<StaffFacilities />} />
        <Route path="reports" element={<StaffReports />} />
      </Route>
      <Route path="/admin" element={<Protected roles={["admin"]}><AdminLayout /></Protected>}>
        <Route index element={<Analytics />} />
        <Route path="institutions" element={<InstitutionsAdmin />} />
        <Route path="buildings" element={<BuildingsAdmin />} />
        <Route path="buildings/:id" element={<BuildingEditor />} />
        <Route path="services" element={<ServicesAdmin />} />
        <Route path="locations" element={<LocationsAdmin />} />
        <Route path="facilities" element={<FacilitiesAdmin />} />
        <Route path="checkpoints" element={<CheckpointsAdmin />} />
        <Route path="reports" element={<ReportsAdmin />} />
      </Route>
      <Route path="/home" element={<Navigate to="/app" replace />} />
      <Route path="*" element={<NotFound />} />
    </Routes>
  );
}
