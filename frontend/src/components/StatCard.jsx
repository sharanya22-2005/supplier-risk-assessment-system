
import { Users, CheckCircle, Clock, AlertTriangle } from "lucide-react";

const iconMap = {
  total: Users,
  approved: CheckCircle,
  pending: Clock,
  highRisk: AlertTriangle,
};

function StatCard({ title, value, type }) {
  const Icon = iconMap[type] || Users;

  return (
    <div className={`stat-card ${type}`}>
      <div className="stat-card-info">
        <p>{title}</p>
        <h2>{value ?? 0}</h2>
      </div>

      <div className="stat-card-icon">
        <Icon size={28} />
      </div>
    </div>
  );
}

export default StatCard;
