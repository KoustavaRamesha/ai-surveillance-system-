import React, { useState, useEffect } from "react"
import axios from "axios"
import StatsCard from "./components/StatsCard"
import IncidentTable from "./components/IncidentTable"

// Get API URL from env variables if available
const API_URL = import.meta.env.VITE_API_URL || "http://localhost:8000"
const API_KEY = import.meta.env.VITE_API_KEY || ""

const api = axios.create({
  baseURL: API_URL,
  headers: {
    "X-API-Key": API_KEY
  }
})

export default function App() {
  const [incidents, setIncidents] = useState([])
  const [stats, setStats] = useState({ total: 0, HIGH: 0, MEDIUM: 0, LOW: 0 })
  const [lastUpdated, setLastUpdated] = useState(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState(null)

  const fetchData = async (isInitial = false) => {
    if (isInitial) {
      setLoading(true)
    }
    try {
      const [incRes, statRes] = await Promise.all([
        api.get("/incidents"),
        api.get("/incidents/stats")
      ])
      setIncidents(incRes.data)
      setStats(statRes.data)
      setLastUpdated(new Date())
      setError(null)
    } catch (err) {
      console.error("Failed to fetch data:", err)
      if (err.response && (err.response.status === 401 || err.response.status === 403)) {
        setError("Authentication failed. Please verify your VITE_API_KEY configuration.")
      } else {
        setError("Unable to connect to the surveillance backend API.")
      }
    } finally {
      if (isInitial) {
        setLoading(false)
      }
    }
  }

  useEffect(() => {
    fetchData(true)
    const interval = setInterval(() => fetchData(false), 5000)
    return () => clearInterval(interval)
  }, [])

  return (
    <div style={{ maxWidth: "1200px", margin: "0 auto", padding: "32px 24px" }}>
      {/* Header Panel */}
      <div className="glass-panel" style={{ 
        display: "flex", 
        alignItems: "center", 
        justifyContent: "space-between", 
        padding: "20px 24px", 
        marginBottom: "24px",
        borderRadius: "16px"
      }}>
        <div>
          <h1 style={{ fontSize: "28px", fontWeight: "700", fontFamily: "var(--font-heading)", margin: 0, color: "#ffffff", letterSpacing: "-0.5px" }}>
            AI Surveillance Center
          </h1>
          <p style={{ fontSize: "14px", color: "var(--text-secondary)", margin: "4px 0 0 0" }}>
            Real-time intrusion detection and PPE compliance monitoring
          </p>
        </div>

        <div style={{ display: "flex", alignItems: "center", gap: "16px" }}>
          {/* Status Indicator */}
          <div style={{ 
            display: "flex", 
            alignItems: "center", 
            gap: "8px", 
            backgroundColor: "rgba(9, 13, 22, 0.4)", 
            padding: "8px 14px", 
            borderRadius: "10px",
            border: "1px solid var(--border-color)",
            fontSize: "13px",
            fontWeight: "600"
          }}>
            <span className={`live-indicator ${error ? "offline" : ""}`} />
            <span style={{ color: error ? "var(--color-high)" : "#ffffff" }}>
              {error ? "SYSTEM OFFLINE" : "LIVE FEED ACTIVE"}
            </span>
          </div>
          
          {/* Time text */}
          {lastUpdated && (
            <span style={{ fontSize: "12px", color: "var(--text-muted)", fontFamily: "var(--mono)" }}>
              Updated: {lastUpdated.toLocaleTimeString()}
            </span>
          )}
        </div>
      </div>

      {/* Error Alert panel */}
      {error && (
        <div style={{
          backgroundColor: "rgba(239, 68, 68, 0.1)",
          border: "1px solid rgba(239, 68, 68, 0.25)",
          color: "#fca5a5",
          padding: "16px 20px",
          borderRadius: "12px",
          marginBottom: "24px",
          display: "flex",
          alignItems: "center",
          gap: "12px",
          fontSize: "14px"
        }}>
          <svg style={{ width: "20px", height: "20px", color: "#f87171", flexShrink: 0 }} fill="none" viewBox="0 0 24 24" stroke="currentColor">
            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 9v2m0 4h.01m-6.938 4h13.856c1.54 0 2.502-1.667 1.732-3L13.732 4c-.77-1.333-2.694-1.333-3.464 0L3.34 16c-.77 1.333.192 3 1.732 3z" />
          </svg>
          <div>
            <strong>Connection Error:</strong> {error} Make sure `backend.py` is running and accessible at {API_URL}.
          </div>
        </div>
      )}

      {/* Stats Dashboard Grid */}
      <div style={{ display: "flex", flexWrap: "wrap", gap: "20px" }}>
        <StatsCard 
          label="Total Incidents" 
          value={stats.total} 
          color="var(--color-total)" 
          glowColor="rgba(96, 165, 250, 0.15)" 
          bgIconColor="var(--color-total-bg)" 
          borderType="" 
        />
        <StatsCard 
          label="High Severity" 
          value={stats.HIGH} 
          color="var(--color-high)" 
          glowColor="rgba(248, 113, 113, 0.15)" 
          bgIconColor="var(--color-high-bg)" 
          borderType="high" 
        />
        <StatsCard 
          label="Medium Severity" 
          value={stats.MEDIUM} 
          color="var(--color-medium)" 
          glowColor="rgba(251, 146, 60, 0.15)" 
          bgIconColor="var(--color-medium-bg)" 
          borderType="medium" 
        />
        <StatsCard 
          label="Low Severity" 
          value={stats.LOW} 
          color="var(--color-low)" 
          glowColor="rgba(74, 222, 128, 0.15)" 
          bgIconColor="var(--color-low-bg)" 
          borderType="low" 
        />
      </div>

      {/* Main Incidents Table */}
      <IncidentTable 
        incidents={incidents} 
        onRefresh={fetchData} 
        loading={loading} 
      />
    </div>
  )
}