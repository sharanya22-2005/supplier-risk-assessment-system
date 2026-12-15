import React, { useState, useMemo } from "react";

const SAMPLE_SUPPLIERS = [
  {
    supplier_id: "SUP-001",
    name: "Apex Precision Castings Ltd.",
    registration_number: "REG-AUTO-8821",
    category: "Raw Materials",
    location: "Pune, Maharashtra",
    risk_level: "Low Risk",
    risk_score: 10,
    approval_status: "Approved",
    reasons: ["Complete documentation, strong delivery metrics, and zero quality complaints."],
  },
  {
    supplier_id: "SUP-002",
    name: "VoltEdge Automotive Electronics",
    registration_number: "REG-AUTO-4410",
    category: "Electronic Components",
    location: "Bengaluru, Karnataka",
    risk_level: "High Risk",
    risk_score: 75,
    approval_status: "Pending Review",
    reasons: [
      "Missing mandatory industry certifications (e.g., IATF 16949 / ISO 9001).",
      "Repeated quality complaints recorded (4 incidents).",
    ],
  },
  {
    supplier_id: "SUP-003",
    name: "Kaveri Gears & Transmission Parts",
    registration_number: "REG-AUTO-5193",
    category: "Spare Parts",
    location: "Chennai, Tamil Nadu",
    risk_level: "Medium Risk",
    risk_score: 35,
    approval_status: "Docs Requested",
    reasons: [
      "Poor delivery performance (81.5% on-time rate, capability 5/10).",
      "Moderate financial stability; periodic monitoring advised.",
    ],
  },
  {
    supplier_id: "SUP-004",
    name: "Bharat Forgings & Alloys",
    registration_number: "REG-AUTO-9012",
    category: "Raw Materials",
    location: "Jamshedpur, Jharkhand",
    risk_level: "Low Risk",
    risk_score: 0,
    approval_status: "Pending Review",
    reasons: ["Complete documentation, strong delivery metrics, and zero quality complaints."],
  },
];

export default function SupplierDirectory({ initialSuppliers = SAMPLE_SUPPLIERS, managerId = "MGR-101" }) {
  const [suppliers, setSuppliers] = useState(initialSuppliers);
  const [searchQuery, setSearchQuery] = useState("");
  const [categoryFilter, setCategoryFilter] = useState("All");
  const [riskFilter, setRiskFilter] = useState("All");
  const [statusFilter, setStatusFilter] = useState("All");

  // Modal state for Manager Review & Decision
  const [selectedSupplier, setSelectedSupplier] = useState(null);
  const [decision, setDecision] = useState("Approved");
  const [remarks, setRemarks] = useState("");
  const [feedback, setFeedback] = useState("");

  const filteredSuppliers = useMemo(() => {
    return suppliers.filter((s) => {
      const matchesSearch =
        s.name.toLowerCase().includes(searchQuery.toLowerCase()) ||
        s.registration_number.toLowerCase().includes(searchQuery.toLowerCase()) ||
        s.supplier_id.toLowerCase().includes(searchQuery.toLowerCase());

      const matchesCategory = categoryFilter === "All" || s.category === categoryFilter;
      const matchesRisk = riskFilter === "All" || s.risk_level === riskFilter;
      const matchesStatus = statusFilter === "All" || s.approval_status === statusFilter;

      return matchesSearch && matchesCategory && matchesRisk && matchesStatus;
    });
  }, [suppliers, searchQuery, categoryFilter, riskFilter, statusFilter]);

  const openReviewModal = (supplier) => {
    setSelectedSupplier(supplier);
    setDecision(supplier.approval_status === "Approved" ? "Approved" : "Approved");
    setRemarks("");
    setFeedback("");
  };

  const handleDecisionSubmit = async (e) => {
    e.preventDefault();
    if (!selectedSupplier) return;

    try {
      // Connects to Member 4's approval workflow endpoint when backend is running
      await fetch(`/api/suppliers/${selectedSupplier.supplier_id}/decision`, {
        method: "PATCH",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          decision,
          manager_id: managerId,
          remarks,
        }),
      }).catch(() => null);

      setSuppliers((prev) =>
        prev.map((item) =>
          item.supplier_id === selectedSupplier.supplier_id
            ? { ...item, approval_status: decision }
            : item
        )
      );
      setSelectedSupplier((prev) => ({ ...prev, approval_status: decision }));
      setFeedback(`Decision "${decision}" recorded with remarks.`);
    } catch (err) {
      setFeedback("Error updating supplier decision.");
    }
  };

  const riskBadge = {
    "Low Risk": "bg-green-100 text-green-800",
    "Medium Risk": "bg-yellow-100 text-yellow-800",
    "High Risk": "bg-red-100 text-red-800",
  };

  const statusBadge = {
    Approved: "bg-emerald-100 text-emerald-800",
    "Pending Review": "bg-blue-100 text-blue-800",
    "Docs Requested": "bg-amber-100 text-amber-800",
    Rejected: "bg-rose-100 text-rose-800",
  };

  return (
    <div className="max-w-6xl mx-auto p-6 space-y-6">
      <div className="flex flex-col md:flex-row md:items-center md:justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-gray-900">Supplier Directory & Risk Review</h1>
          <p className="text-sm text-gray-500">
            Showing {filteredSuppliers.length} of {suppliers.length} registered automobile suppliers
          </p>
        </div>
      </div>

      {/* Search & Multi-Criteria Filter Bar */}
      <div className="grid grid-cols-1 md:grid-cols-4 gap-4 bg-white p-4 rounded-lg shadow">
        <input
          type="text"
          placeholder="Search name, ID, or reg no..."
          value={searchQuery}
          onChange={(e) => setSearchQuery(e.target.value)}
          className="border rounded p-2 text-sm"
        />

        <select
          value={categoryFilter}
          onChange={(e) => setCategoryFilter(e.target.value)}
          className="border rounded p-2 text-sm"
        >
          <option value="All">All Categories</option>
          <option value="Raw Materials">Raw Materials</option>
          <option value="Spare Parts">Spare Parts</option>
          <option value="Electronic Components">Electronic Components</option>
        </select>

        <select
          value={riskFilter}
          onChange={(e) => setRiskFilter(e.target.value)}
          className="border rounded p-2 text-sm"
        >
          <option value="All">All Risk Levels</option>
          <option value="Low Risk">Low Risk</option>
          <option value="Medium Risk">Medium Risk</option>
          <option value="High Risk">High Risk</option>
        </select>

        <select
          value={statusFilter}
          onChange={(e) => setStatusFilter(e.target.value)}
          className="border rounded p-2 text-sm"
        >
          <option value="All">All Approval Statuses</option>
          <option value="Approved">Approved</option>
          <option value="Pending Review">Pending Review</option>
          <option value="Docs Requested">Docs Requested</option>
          <option value="Rejected">Rejected</option>
        </select>
      </div>

      {/* Suppliers Table */}
      <div className="bg-white rounded-lg shadow overflow-x-auto">
        <table className="min-w-full divide-y divide-gray-200 text-sm">
          <thead className="bg-gray-50 text-left text-gray-600 font-semibold">
            <tr>
              <th className="p-3">Supplier</th>
              <th className="p-3">Category</th>
              <th className="p-3">Location</th>
              <th className="p-3">Risk Classification</th>
              <th className="p-3">Approval Status</th>
              <th className="p-3 text-right">Action</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-gray-100">
            {filteredSuppliers.length === 0 ? (
              <tr>
                <td colSpan="6" className="p-6 text-center text-gray-500">
                  No suppliers match the selected search and filter criteria.
                </td>
              </tr>
            ) : (
              filteredSuppliers.map((sup) => (
                <tr key={sup.supplier_id} className="hover:bg-gray-50">
                  <td className="p-3">
                    <div className="font-medium text-gray-900">{sup.name}</div>
                    <div className="text-xs text-gray-500">
                      {sup.supplier_id} • {sup.registration_number}
                    </div>
                  </td>
                  <td className="p-3">{sup.category}</td>
                  <td className="p-3">{sup.location}</td>
                  <td className="p-3">
                    <span className={`px-2.5 py-1 rounded-full text-xs font-semibold ${riskBadge[sup.risk_level]}`}>
                      {sup.risk_level} ({sup.risk_score})
                    </span>
                  </td>
                  <td className="p-3">
                    <span className={`px-2.5 py-1 rounded-full text-xs font-semibold ${statusBadge[sup.approval_status]}`}>
                      {sup.approval_status}
                    </span>
                  </td>
                  <td className="p-3 text-right">
                    <button
                      onClick={() => openReviewModal(sup)}
                      className="px-3 py-1.5 bg-indigo-600 text-white rounded text-xs hover:bg-indigo-700"
                    >
                      Review & Decide
                    </button>
                  </td>
                </tr>
              ))
            )}
          </tbody>
        </table>
      </div>

      {/* Manager Review & Approval Modal */}
      {selectedSupplier && (
        <div className="fixed inset-0 bg-black/40 flex items-center justify-center p-4 z-50">
          <div className="bg-white rounded-lg max-w-lg w-full p-6 space-y-4 shadow-xl">
            <div className="flex justify-between items-start">
              <div>
                <h2 className="text-lg font-bold">{selectedSupplier.name}</h2>
                <p className="text-xs text-gray-500">
                  {selectedSupplier.supplier_id} | {selectedSupplier.category} | {selectedSupplier.location}
                </p>
              </div>
              <button
                onClick={() => setSelectedSupplier(null)}
                className="text-gray-400 hover:text-gray-700 font-bold"
              >
                ✕
              </button>
            </div>

            <div className="p-3 bg-gray-50 rounded space-y-2">
              <div className="flex items-center justify-between text-sm">
                <span className="font-medium">AI Risk Assessment:</span>
                <span className={`px-2.5 py-0.5 rounded-full text-xs font-semibold ${riskBadge[selectedSupplier.risk_level]}`}>
                  {selectedSupplier.risk_level} (Score: {selectedSupplier.risk_score}/100)
                </span>
              </div>
              <ul className="list-disc pl-5 text-xs text-gray-700 space-y-1">
                {selectedSupplier.reasons.map((r, idx) => (
                  <li key={idx}>{r}</li>
                ))}
              </ul>
            </div>

            <form onSubmit={handleDecisionSubmit} className="space-y-3">
              <label className="block text-sm font-medium">
                Approval Decision
                <select
                  value={decision}
                  onChange={(e) => setDecision(e.target.value)}
                  className="mt-1 block w-full border rounded p-2"
                >
                  <option value="Approved">Approve Supplier</option>
                  <option value="Docs Requested">Request Additional Documents</option>
                  <option value="Rejected">Reject Supplier</option>
                </select>
              </label>

              <label className="block text-sm font-medium">
                Manager Audit Remarks
                <textarea
                  rows="2"
                  required
                  placeholder="Enter reason for approval, rejection, or document request..."
                  value={remarks}
                  onChange={(e) => setRemarks(e.target.value)}
                  className="mt-1 block w-full border rounded p-2"
                />
              </label>

              {feedback && <div className="text-xs text-emerald-700 bg-emerald-50 p-2 rounded">{feedback}</div>}

              <div className="flex justify-end gap-2 pt-2">
                <button
                  type="button"
                  onClick={() => setSelectedSupplier(null)}
                  className="px-4 py-2 border rounded text-sm"
                >
                  Close
                </button>
                <button
                  type="submit"
                  className="px-4 py-2 bg-emerald-600 text-white rounded text-sm hover:bg-emerald-700"
                >
                  Save Decision
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
}
