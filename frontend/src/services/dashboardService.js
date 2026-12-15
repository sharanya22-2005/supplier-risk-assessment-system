
import axios from "axios";

// Temporary sample data for dashboard development
const mockDashboardData = {
  summary: {
    total_suppliers: 200,
    approved_suppliers: 120,
    pending_suppliers: 50,
    high_risk_suppliers: 30,
  },

  risk_distribution: {
    low: 100,
    medium: 70,
    high: 30,
  },

  category_distribution: [
    { category: "Raw Materials", count: 80 },
    { category: "Spare Parts", count: 70 },
    { category: "Electronics", count: 50 },
  ],

  high_risk_alerts: [
    {
      id: 1,
      supplier_name: "ABC Metals",
      category: "Raw Materials",
      risk_level: "High Risk",
      risk_score: 85,
      approval_status: "Pending",
    },
    {
      id: 2,
      supplier_name: "Global Auto Parts",
      category: "Spare Parts",
      risk_level: "High Risk",
      risk_score: 92,
      approval_status: "Pending",
    },
    {
      id: 3,
      supplier_name: "Tech Electronics Ltd",
      category: "Electronics",
      risk_level: "High Risk",
      risk_score: 78,
      approval_status: "Under Review",
    },
    {
      id: 4,
      supplier_name: "Prime Components",
      category: "Spare Parts",
      risk_level: "High Risk",
      risk_score: 88,
      approval_status: "Pending",
    },
  ],
};

const API = axios.create({
  baseURL: import.meta.env.VITE_API_BASE_URL || "http://127.0.0.1:5000",
  timeout: 10000,
});

export const getDashboardOverview = async () => {
  // Use sample data while the backend is unavailable
  if (import.meta.env.VITE_USE_MOCK_DATA === "true") {
    return mockDashboardData;
  }

  const response = await API.get("/api/dashboard/overview");
  return response.data;
};
