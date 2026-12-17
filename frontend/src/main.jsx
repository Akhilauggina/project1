import React from "react";
import ReactDOM from "react-dom/client";
import { BrowserRouter } from "react-router-dom";
import App from "./App";
import { AuthProvider } from "./context/AuthContext";
import { ToastProvider } from "./context/ToastContext";
import "./index.css";

class AppErrorBoundary extends React.Component {
  constructor(props) {
    super(props);
    this.state = { error: null };
  }
  static getDerivedStateFromError(error) {
    return { error };
  }
  render() {
    if (this.state.error) {
      return (
        <main id="main" className="mx-auto max-w-xl p-8">
          <h1 className="font-display text-4xl text-navy">This page stopped while loading</h1>
          <p className="mt-3 text-lg">Reload and try the action again. The detail below is for support.</p>
          <button className="btn btn-primary mt-6" type="button" onClick={() => window.location.reload()}>Reload</button>
          <p className="mt-6 rounded-2xl bg-white p-4 text-slate-800">{typeof this.state.error === "string" ? this.state.error : (this.state.error?.stack || this.state.error?.message || "Unknown error")}</p>
        </main>
      );
    }
    return this.props.children;
  }
}

ReactDOM.createRoot(document.getElementById("root")).render(
  <React.StrictMode>
    <AppErrorBoundary>
    <BrowserRouter>
      <ToastProvider>
        <AuthProvider>
          <App />
        </AuthProvider>
      </ToastProvider>
    </BrowserRouter>
    </AppErrorBoundary>
  </React.StrictMode>,
);
