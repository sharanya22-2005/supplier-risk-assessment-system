
function HighRiskAlerts({ alerts = [] }) {
  return (
    <div className="alerts-card">
      <div className="alerts-header">
        <h3>Recent High-Risk Alerts</h3>
        <span>{alerts.length} Alerts</span>
      </div>

      {alerts.length === 0 ? (
        <p className="no-alerts">No high-risk suppliers found.</p>
      ) : (
        <div className="table-wrapper">
          <table>
            <thead>
              <tr>
                <th>Supplier Name</th>
                <th>Category</th>
                <th>Risk Level</th>
                <th>Risk Score</th>
                <th>Approval Status</th>
              </tr>
            </thead>

            <tbody>
              {alerts.map((supplier) => (
                <tr key={supplier.id}>
                  <td>{supplier.supplier_name}</td>
                  <td>{supplier.category}</td>
                  <td>
                    <span className="risk-badge">
                      {supplier.risk_level}
                    </span>
                  </td>
                  <td>{supplier.risk_score}</td>
                  <td>{supplier.approval_status}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
}

export default HighRiskAlerts;
