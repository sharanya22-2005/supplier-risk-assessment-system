
import {
  Chart as ChartJS,
  CategoryScale,
  LinearScale,
  BarElement,
  Title,
  Tooltip,
  Legend,
} from "chart.js";

import { Bar } from "react-chartjs-2";

ChartJS.register(
  CategoryScale,
  LinearScale,
  BarElement,
  Title,
  Tooltip,
  Legend
);

function CategoryChart({ categoryDistribution = [] }) {
  const data = {
    labels: categoryDistribution.map((item) => item.category),
    datasets: [
      {
        label: "Number of Suppliers",
        data: categoryDistribution.map((item) => item.count),
        backgroundColor: "#3b82f6",
        borderRadius: 6,
      },
    ],
  };

  const options = {
    responsive: true,
    maintainAspectRatio: false,
    plugins: {
      legend: {
        display: false,
      },
      title: {
        display: false,
      },
    },
    scales: {
      y: {
        beginAtZero: true,
        ticks: {
          precision: 0,
        },
      },
    },
  };

  return (
    <div className="chart-card">
      <h3>Business Category Distribution</h3>

      <div className="chart-container">
        <Bar data={data} options={options} />
      </div>
    </div>
  );
}

export default CategoryChart;
