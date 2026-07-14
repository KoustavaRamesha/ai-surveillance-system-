import React, { useState, useMemo } from "react"

const SEVERITY_COLORS = {
  HIGH: "var(--color-high)",
  MEDIUM: "var(--color-medium)",
  LOW: "var(--color-low)"
}

const SEVERITY_BG = {
  HIGH: "var(--color-high-bg)",
  MEDIUM: "var(--color-medium-bg)",
  LOW: "var(--color-low-bg)"
}

const SEVERITY_BORDER = {
  HIGH: "var(--color-high-border)",
  MEDIUM: "var(--color-medium-border)",
  LOW: "var(--color-low-border)"
}

export default function IncidentTable({ incidents, onRefresh, loading }) {
  const [searchTerm, setSearchTerm] = useState("")
  const [severityFilter, setSeverityFilter] = useState("ALL")

  const filteredIncidents = useMemo(() => {
    return incidents.filter((inc) => {
      const matchesSearch = inc.track_id.toString().includes(searchTerm) || 
                            inc.event_type.toLowerCase().includes(searchTerm.toLowerCase()) ||
                            (inc.extra && inc.extra.toLowerCase().includes(searchTerm.toLowerCase()))
      
      const matchesSeverity = severityFilter === "ALL" || inc.severity === severityFilter

      return matchesSearch && matchesSeverity
    })
  }, [incidents, searchTerm, severityFilter])

  return (
    <div className="glass-panel" style={{ padding: "24px", marginTop: "24px" }}>
      {/* Table Header Section */}
      <div style={{ display: "flex", flexWrap: "wrap", justifyContent: "space-between", alignItems: "center", gap: "16px", marginBottom: "20px" }}>
        <div>
          <h2 style={{ fontSize: "20px", fontWeight: "600", fontFamily: "var(--font-heading)", margin: 0, color: "#ffffff" }}>
            Recent Incidents
          </h2>
          <p style={{ fontSize: "13px", color: "var(--text-muted)", marginTop: "4px" }}>
            Showing {filteredIncidents.length} of {incidents.length} logged incidents
          </p>
        </div>

        {/* Filter and Refresh Controls */}
        <div style={{ display: "flex", flexWrap: "wrap", alignItems: "center", gap: "12px" }}>
          {/* Severity Filters */}
          <div style={{ display: "flex", backgroundColor: "rgba(9, 13, 22, 0.4)", padding: "4px", borderRadius: "10px", border: "1px solid var(--border-color)" }}>
            {["ALL", "HIGH", "MEDIUM", "LOW"].map((level) => (
              <button
                key={level}
                onClick={() => setSeverityFilter(level)}
                style={{
                  backgroundColor: severityFilter === level ? "rgba(255, 255, 255, 0.08)" : "transparent",
                  color: severityFilter === level ? "#ffffff" : "var(--text-secondary)",
                  border: "none",
                  borderRadius: "6px",
                  padding: "6px 12px",
                  fontSize: "12px",
                  fontWeight: "600",
                  cursor: "pointer",
                  transition: "all 0.2s"
                }}
              >
                {level}
              </button>
            ))}
          </div>

          {/* Search Box */}
          <div style={{ position: "relative" }}>
            <input
              type="text"
              placeholder="Search ID, event..."
              value={searchTerm}
              onChange={(e) => setSearchTerm(e.target.value)}
              style={{
                backgroundColor: "rgba(9, 13, 22, 0.4)",
                border: "1px solid var(--border-color)",
                borderRadius: "10px",
                color: "#ffffff",
                padding: "8px 12px 8px 32px",
                fontSize: "13px",
                outline: "none",
                width: "160px",
                transition: "all 0.3s"
              }}
            />
            <svg style={{ position: "absolute", left: "10px", top: "50%", transform: "translateY(-50%)", width: "14px", height: "14px", color: "var(--text-muted)" }} fill="none" viewBox="0 0 24 24" stroke="currentColor">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M21 21l-6-6m2-5a7 7 0 11-14 0 7 7 0 0114 0z" />
            </svg>
          </div>

          {/* Refresh Button */}
          <button
            onClick={onRefresh}
            disabled={loading}
            style={{
              backgroundColor: "var(--primary)",
              color: "#ffffff",
              border: "none",
              borderRadius: "10px",
              padding: "8px 16px",
              fontSize: "13px",
              fontWeight: "600",
              cursor: "pointer",
              display: "flex",
              alignItems: "center",
              gap: "8px",
              boxShadow: "0 4px 12px var(--primary-glow)",
              transition: "all 0.2s"
            }}
          >
            <svg
              className={loading ? "spin" : ""}
              style={{
                width: "16px",
                height: "16px",
                animation: loading ? "spin-slow 1s linear infinite" : "none"
              }}
              fill="none"
              viewBox="0 0 24 24"
              stroke="currentColor"
            >
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M4 4v5h.582m15.356 2A8.001 8.001 0 1121.21 8H18.2" />
            </svg>
            Refresh
          </button>
        </div>
      </div>

      {/* Incidents Table */}
      <div style={{ overflowX: "auto", borderRadius: "10px", border: "1px solid var(--border-color)" }}>
        <table style={{ width: "100%", borderCollapse: "collapse", minWidth: "600px", textAlign: "left" }}>
          <thead>
            <tr style={{ backgroundColor: "rgba(9, 13, 22, 0.4)", borderBottom: "1px solid var(--border-color)", color: "var(--text-muted)", fontSize: "12px", fontWeight: "600", textTransform: "uppercase" }}>
              <th style={{ padding: "14px 16px" }}>Time</th>
              <th style={{ padding: "14px 16px" }}>Event</th>
              <th style={{ padding: "14px 16px" }}>Track ID</th>
              <th style={{ padding: "14px 16px" }}>Severity</th>
              <th style={{ padding: "14px 16px" }}>Dwell Time</th>
              <th style={{ padding: "14px 16px" }}>Zone ID / Info</th>
            </tr>
          </thead>
          <tbody>
            {loading && incidents.length === 0 ? (
              <tr>
                <td colSpan="6" style={{ padding: "40px", textAlign: "center", color: "var(--text-secondary)" }}>
                  <div style={{ display: "flex", flexDirection: "column", alignItems: "center", gap: "12px" }}>
                    <div style={{ border: "3px solid var(--border-color)", borderTop: "3px solid var(--primary)", borderRadius: "50%", width: "24px", height: "24px", animation: "spin-slow 1s linear infinite" }} />
                    Loading incidents...
                  </div>
                </td>
              </tr>
            ) : filteredIncidents.length === 0 ? (
              <tr>
                <td colSpan="6" style={{ padding: "40px", textAlign: "center", color: "var(--text-muted)" }}>
                  <div style={{ fontSize: "14px", fontWeight: "500" }}>No incidents match your filter.</div>
                  <div style={{ fontSize: "12px", marginTop: "4px" }}>Run the surveillance pipeline to generate data, or adjust filters.</div>
                </td>
              </tr>
            ) : (
              filteredIncidents.map((inc, i) => (
                <tr
                  key={inc.id ?? inc._id ?? `${inc.track_id}-${inc.timestamp}-${i}`}
                  style={{
                    borderBottom: "1px solid var(--border-color)",
                    backgroundColor: i % 2 === 0 ? "rgba(255, 255, 255, 0.01)" : "transparent",
                    fontSize: "14px",
                    transition: "background-color 0.2s"
                  }}
                  onMouseEnter={(e) => e.currentTarget.style.backgroundColor = "rgba(255, 255, 255, 0.03)"}
                  onMouseLeave={(e) => e.currentTarget.style.backgroundColor = i % 2 === 0 ? "rgba(255, 255, 255, 0.01)" : "transparent"}
                >
                  <td style={{ padding: "14px 16px", color: "var(--text-secondary)", fontWeight: "500" }}>
                    {new Date(inc.timestamp).toLocaleString()}
                  </td>
                  <td style={{ padding: "14px 16px", fontWeight: "600", color: "#ffffff" }}>
                    <div style={{ display: "flex", flexDirection: "column" }}>
                      <span style={{ textTransform: "capitalize" }}>{inc.event_type.replace("_", " ")}</span>
                      {inc.extra && <span style={{ fontSize: "11px", color: "var(--text-muted)", fontWeight: "400", marginTop: "2px" }}>{inc.extra}</span>}
                    </div>
                  </td>
                  <td style={{ padding: "14px 16px", color: "var(--text-secondary)", fontFamily: "var(--mono)", fontSize: "13px" }}>
                    #{inc.track_id}
                  </td>
                  <td style={{ padding: "14px 16px" }}>
                    <span style={{
                      backgroundColor: SEVERITY_BG[inc.severity] || "rgba(255, 255, 255, 0.05)",
                      color: SEVERITY_COLORS[inc.severity] || "var(--text-secondary)",
                      border: `1px solid ${SEVERITY_BORDER[inc.severity] || "var(--border-color)"}`,
                      padding: "4px 10px",
                      borderRadius: "6px",
                      fontWeight: "700",
                      fontSize: "11px",
                      letterSpacing: "0.5px",
                      boxShadow: inc.severity === "HIGH" ? "0 0 10px rgba(248, 113, 113, 0.15)" : "none"
                    }}>
                      {inc.severity}
                    </span>
                  </td>
                  <td style={{ padding: "14px 16px", color: "var(--text-secondary)", fontWeight: "600" }}>
                    {typeof inc.dwell_seconds === "number" ? (
                      <span>{inc.dwell_seconds.toFixed(1)}s</span>
                    ) : typeof inc.dwell === "number" ? (
                      <span>{inc.dwell.toFixed(1)}s</span>
                    ) : (
                      <span style={{ color: "var(--text-muted)" }}>-</span>
                    )}
                  </td>
                  <td style={{ padding: "14px 16px", color: "var(--text-secondary)" }}>
                    <div style={{ display: "flex", alignItems: "center", gap: "6px" }}>
                      <span style={{ fontFamily: "var(--mono)", fontSize: "12px", backgroundColor: "rgba(255, 255, 255, 0.04)", padding: "2px 6px", borderRadius: "4px" }}>
                        {inc.zone_id || "zone_01"}
                      </span>
                      {inc.zone_risk && (
                        <span style={{ fontSize: "11px", color: "var(--text-muted)" }}>
                          ({inc.zone_risk} risk)
                        </span>
                      )}
                    </div>
                  </td>
                </tr>
              ))
            )}
          </tbody>
        </table>
      </div>
    </div>
  )
}
