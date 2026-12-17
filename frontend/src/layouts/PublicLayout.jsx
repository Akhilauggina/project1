import { Outlet } from "react-router-dom";

export default function PublicLayout() {
  return (
    <>
      <a className="skip-link" href="#main">Skip to main content</a>
      <Outlet />
    </>
  );
}
