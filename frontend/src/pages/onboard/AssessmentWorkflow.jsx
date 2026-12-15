import React, { useState } from "react";

export default function AssessmentWorkflow({ supplierId = "SUP-001", managerId = "MGR-101" }) {
  const [formData, setFormData] = useState({
    delivery_capability_score: 8,
    on_time_delivery_rate: 94,
    quality_complaints_count: 0,
    quality_rating: 9,
    financial_stability_rating: "Strong",
    meets_minimum_compliance: true,
    assessor_notes: "",
  });

  const [assessmentResult, setAssessmentResult] = useState(null);
  const [decision, setDecision] = useState("Approved");
  const [remarks, setRemarks] = useState("");
  const [decisionStatus, setDecisionStatus] = useState(null);
  const [error, setError] = useState("");

  const handleAssessmentSubmit = async (e) => {
    e.preventDefault();
    setError("");
    try {
      const res = await fetch(`/api/suppliers/${supplierId}/assessment`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          ...formData,
          delivery_capability_score: Number(formData.delivery_capability_score),
          on_time_delivery_rate: Number(formData.on_time_delivery_rate),
          quality_complaints_count: Number(formData.quality_complaints_count),
          quality_rating: Number(formData.quality_rating),
        }),
      });
      if (!res.ok) throw new Error("Failed to submit assessment");
      const data = await res.json();
      setAssessmentResult(data);
    } catch (err) {
      setError(err.message);
    }
  };

  const handleDecisionSubmit = async (e) => {
    e.preventDefault();
    setError("");
    try {
      const res = await fetch(`/api/suppliers/${supplierId}/decision`, {
        method: "PATCH",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          decision,
          manager_id: managerId,
          remarks,
        }),
      });
      if (!res.ok) throw new Error("Failed to record manager decision");
      const data = await res.json();
      setDecisionStatus(data);
    } catch (err) {
      setError(err.message);
    }
  };

  const badgeColor = {
    "Low Risk": "bg-green-100 text-green-800",
    "Medium Risk": "bg-yellow-100 text-yellow-800",
    "High Risk": "bg-red-100 text-red-800",
  };

  return (
    <div className="max-w-3xl mx-auto p-6 bg-white rounded-lg shadow space-y-6">
      <h2 className="text-xl font-bold">Supplier Assessment & Approval ({supplierId})</h2>
      {error && <div className="p-3 bg-red-50 text-red-700 rounded">{error}</div>}

      {/* Step 1: Performance & Compliance Assessment */}
      <form onSubmit={handleAssessmentSubmit} className="space-y-4">
        <div className="grid grid-cols-2 gap-4">
          <label className="block">
            <span className="text-sm font-medium">Delivery Capability (1-10)</span>
            <input
              type="number"
              min="1"
              max="10"
              value={formData.delivery_capability_score}
              onChange={(e) => setFormData({ ...formData, delivery_capability_score: e.target.value })}
              className="mt-1 block w-full border rounded p-2"
              required
            />
          </label>

          <label className="block">
            <span className="text-sm font-medium">On-Time Delivery Rate (%)</span>
            <input
              type="number"
              min="0"
              max="100"
              step="0.1"
              value={formData.on_time_delivery_rate}
              onChange={(e) => setFormData({ ...formData, on_time_delivery_rate: e.target.value })}
              className="mt-1 block w-full border rounded p-2"
              required
            />
          </label>

          <label className="block">
            <span className="text-sm font-medium">Historical Quality Complaints</span>
            <input
              type="number"
              min="0"
              value={formData.quality_complaints_count}
              onChange={(e) => setFormData({ ...formData, quality_complaints_count: e.target.value })}
              className="mt-1 block w-full border rounded p-2"
              required
            />
          </label>

          <label className="block">
            <span className="text-sm font-medium">Quality Rating (1-10)</span>
            <input
              type="number"
              min="1"
              max="10"
              value={formData.quality_rating}
              onChange={(e) => setFormData({ ...formData, quality_rating: e.target.value })}
              className="mt-1 block w-full border rounded p-2"
              required
            />
          </label>

          <label className="block">
            <span className="text-sm font-medium">Financial Stability</span>
            <select
              value={formData.financial_stability_rating}
              onChange={(e) => setFormData({ ...formData, financial_stability_rating: e.target.value })}
              className="mt-1 block w-full border rounded p-2"
            >
              <option value="Strong">Strong</option>
              <option value="Moderate">Moderate</option>
              <option value="Weak">Weak</option>
            </select>
          </label>

          <label className="flex items-center space-x-2 pt-6">
            <input
              type="checkbox"
              checked={formData.meets_minimum_compliance}
              onChange={(e) => setFormData({ ...formData, meets_minimum_compliance: e.target.checked })}
            />
            <span className="text-sm font-medium">Meets Minimum Compliance Standards</span>
          </label>
        </div>

        <button type="submit" className="px-4 py-2 bg-blue-600 text-white rounded hover:bg-blue-700">
          Submit Assessment & Run Risk Engine
        </button>
      </form>

      {/* Step 2: Automated Risk Classification & Manager Approval */}
      {assessmentResult && (
        <div className="border-t pt-4 space-y-4">
          <div className="flex items-center justify-between">
            <h3 className="font-semibold">Automated Risk Classification</h3>
            <span className={`px-3 py-1 rounded-full text-sm font-semibold ${badgeColor[assessmentResult.risk_evaluation.risk_level]}`}>
              {assessmentResult.risk_evaluation.risk_level} (Score: {assessmentResult.risk_evaluation.risk_score}/100)
            </span>
          </div>

          <ul className="list-disc pl-5 text-sm text-gray-700">
            {assessmentResult.risk_evaluation.reasons.map((reason, idx) => (
              <li key={idx}>{reason}</li>
            ))}
          </ul>

          <form onSubmit={handleDecisionSubmit} className="space-y-3 bg-gray-50 p-4 rounded">
            <h4 className="font-medium">Procurement Manager Decision</h4>
            <select
              value={decision}
              onChange={(e) => setDecision(e.target.value)}
              className="block w-full border rounded p-2"
            >
              <option value="Approved">Approve Supplier</option>
              <option value="Docs Requested">Request Additional Documents</option>
              <option value="Rejected">Reject Supplier</option>
            </select>

            <textarea
              placeholder="Enter mandatory approval/rejection remarks..."
              value={remarks}
              onChange={(e) => setRemarks(e.target.value)}
              className="block w-full border rounded p-2"
              rows="2"
              required
            />

            <button type="submit" className="px-4 py-2 bg-emerald-600 text-white rounded hover:bg-emerald-700">
              Confirm Decision
            </button>
          </form>

          {decisionStatus && (
            <div className="p-3 bg-emerald-50 text-emerald-800 rounded text-sm">
              Status updated from <strong>{decisionStatus.previous_status}</strong> to{" "}
              <strong>{decisionStatus.current_status}</strong>.
            </div>
          )}
        </div>
      )}
    </div>
  );
}
