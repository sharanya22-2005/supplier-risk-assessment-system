
import { useEffect, useState } from "react";

import StatCard from "../../components/StatCard";
import RiskChart from "../../components/RiskChart";
import CategoryChart from "../../components/CategoryChart";
import HighRiskAlerts from "../../components/HighRiskAlerts";

import { getDashboardOverview } from "../../services/dashboardService";

import "./Dashboard.css";

function Dashboard() {
  const [dashboardData, setDashboardData] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  const fetchDashboard = async () => {
    try {
      const data = await getDashboardOverview();
      setDashboardData(data);
      setError("");
    } catch (err) {
      console.error("Dashboard loading error:", err);
      setError("Unable to load dashboard data. Please try again.");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchDashboard();

    const interval = setInterval(fetchDashboard, 30000);

    return () => clearInterval(interval);
  }, []);

  if (loading) {
    return <div className="dashboard-message">Loading dashboard...</div>;
  }

  if (error && !dashboardData) {
    return (
      <div className="dashboard-message">
        <p>{error}</p>
        <button onClick={fetchDashboard}>Retry</button>
      </div>
    );
  }

  const summary = dashboardData?.summary || {};

  return (
    <div className="dashboard">
      <div className="dashboard-header">
        <div>
          <h1>Executive Dashboard</h1>
          <p>Supplier Due Diligence & Risk Overview</p>
        </div>

        <button className="refresh-button" onClick={fetchDashboard}>
          Refresh Data
        </button>
      </div>

      {error && <p className="dashboard-error">{error}</p>}

      <div className="stats-grid">
        <StatCard
          title="Total Suppliers"
          value={summary.total_suppliers}
          type="total"
        />

        <StatCard
          title="Approved Suppliers"
          value={summary.approved_suppliers}
          type="approved"
        />

        <StatCard
          title="Pending Suppliers"
          value={summary.pending_suppliers}
          type="pending"
        />

        <StatCard
          title="High-Risk Suppliers"
          value={summary.high_risk_suppliers}
          type="highRisk"
        />
      </div>

      <div className="charts-grid">
        <RiskChart
          riskDistribution={dashboardData?.risk_distribution}
        />

        <CategoryChart
          categoryDistribution={dashboardData?.category_distribution}
        />
      </div>

      <HighRiskAlerts
        alerts={dashboardData?.high_risk_alerts}
      />
    </div>
  );
}

export default Dashboard;
