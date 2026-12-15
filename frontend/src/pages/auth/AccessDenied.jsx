import React from "react";
import { Link } from "react-router-dom";

export default function AccessDenied() {
  return (
    <main className="denied-page">
      <div className="denied-card">
        <div className="brand-mark">403</div>
        <h1>Access Denied</h1>
        <p>You do not have permission to view this page.</p>
        <Link to="/login">Return to sign in</Link>
      </div>
    </main>
  );
}
