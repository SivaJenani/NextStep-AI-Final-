import React from "react";

// Keeps an unexpected render error from leaving a blank white page: the shell
// stays up and the person gets a readable message plus a way back.
class ErrorBoundary extends React.Component {
  constructor(props) {
    super(props);
    this.state = { error: null };
  }

  static getDerivedStateFromError(error) {
    return { error };
  }

  componentDidCatch(error, info) {
    console.error("Unhandled UI error:", error, info?.componentStack);
  }

  handleReload = () => {
    window.location.reload();
  };

  handleHome = () => {
    window.location.assign("/");
  };

  render() {
    const { error } = this.state;
    if (!error) {
      return this.props.children;
    }

    return (
      <div className="flex min-h-screen items-center justify-center px-6 py-16">
        <div className="card-panel w-full max-w-lg text-center">
          <p className="text-xs font-semibold uppercase tracking-[0.3em] text-orange-500">Next Step AI</p>
          <h1 className="mt-3 text-2xl font-bold text-slate-900">Something went wrong on this page</h1>
          <p className="mt-3 text-sm text-slate-600">
            The page hit an unexpected error. What you saved earlier is still safe. Reload to carry on, or head back
            to the dashboard.
          </p>
          <p className="mt-4 break-words rounded-xl bg-slate-50 px-3 py-2 text-left text-xs text-slate-500">
            {String(error?.message || error || "Unknown error")}
          </p>
          <div className="mt-6 flex flex-wrap items-center justify-center gap-3">
            <button type="button" className="primary-button" onClick={this.handleReload}>
              Reload the page
            </button>
            <button type="button" className="secondary-button" onClick={this.handleHome}>
              Go to dashboard
            </button>
          </div>
        </div>
      </div>
    );
  }
}

export default ErrorBoundary;
