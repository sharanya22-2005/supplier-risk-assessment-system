
import {
  Chart as ChartJS,
  ArcElement,
  Tooltip,
  Legend,
} from "chart.js";

import { Doughnut } from "react-chartjs-2";

ChartJS.register(ArcElement, Tooltip, Legend);

function RiskChart({ riskDistribution }) {
  const data = {
    labels: ["Low Risk", "Medium Risk", "High Risk"],
    datasets: [
      {
        label: "Number of Suppliers",
        data: [
          riskDistribution?.low ?? 0,
          riskDistribution?.medium ?? 0,
          riskDistribution?.high ?? 0,
        ],
        backgroundColor: [
          "#22c55e",
          "#f59e0b",
          "#ef4444",
        ],
        borderWidth: 2,
        borderColor: "#ffffff",
      },
    ],
  };

  const options = {
    responsive: true,
    maintainAspectRatio: false,
    plugins: {
      legend: {
        position: "bottom",
      },
    },
  };

  return (
    <div className="chart-card">
      <h3>Risk Distribution</h3>

      <div className="chart-container">
        <Doughnut data={data} options={options} />
      </div>
    </div>
  );
}

export default RiskChart;
