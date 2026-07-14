import React from "react"

export default function StatsCard({ label, value, color, glowColor, bgIconColor, borderType }) {
  const cardStyle = {
    padding: "24px",
    flex: 1,
    display: "flex",
    flexDirection: "column",
    alignItems: "flex-start",
    position: "relative",
    overflow: "hidden",
  }

  // Get icons dynamically based on label
  const getIcon = () => {
    switch (borderType) {
      case "high":
        return (
          <svg style={{ width: "24px", height: "24px", color }} fill="none" viewBox="0 0 24 24" stroke="currentColor">
            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 9v2m0 4h.01m-6.938 4h13.856c1.54 0 2.502-1.667 1.732-3L13.732 4c-.77-1.333-2.694-1.333-3.464 0L3.34 16c-.77 1.333.192 3 1.732 3z" />
          </svg>
        )
      case "medium":
        return (
          <svg style={{ width: "24px", height: "24px", color }} fill="none" viewBox="0 0 24 24" stroke="currentColor">
            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 8v4m0 4h.01M21 12a9 9 0 11-18 0 9 9 0 0118 0z" />
          </svg>
        )
      case "low":
        return (
          <svg style={{ width: "24px", height: "24px", color }} fill="none" viewBox="0 0 24 24" stroke="currentColor">
            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9 12l2 2 4-4m6 2a9 9 0 11-18 0 9 9 0 0118 0z" />
          </svg>
        )
      default:
        return (
          <svg style={{ width: "24px", height: "24px", color }} fill="none" viewBox="0 0 24 24" stroke="currentColor">
            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9 19v-6a2 2 0 00-2-2H5a2 2 0 00-2 2v6a2 2 0 002 2h2a2 2 0 002-2zm0 0V9a2 2 0 012-2h2a2 2 0 012 2v10m-6 0a2 2 0 002 2h2a2 2 0 002-2m0 0V5a2 2 0 012-2h2a2 2 0 012 2v14a2 2 0 002 2h2a2 2 0 002-2z" />
          </svg>
        )
    }
  }

  return (
    <div className="glass-panel" style={cardStyle}>
      {/* Decorative gradient glow in background */}
      <div style={{
        position: "absolute",
        top: "-50px",
        right: "-50px",
        width: "120px",
        height: "120px",
        borderRadius: "50%",
        background: glowColor,
        filter: "blur(40px)",
        pointerEvents: "none",
        opacity: 0.6
      }} />

      <div style={{ display: "flex", justifyContent: "space-between", width: "100%", alignItems: "center" }}>
        <div style={{
          backgroundColor: bgIconColor,
          borderRadius: "12px",
          width: "48px",
          height: "48px",
          display: "flex",
          alignItems: "center",
          justifyContent: "center",
          border: `1px solid ${glowColor}`
        }}>
          {getIcon()}
        </div>
        <div style={{ fontSize: "12px", fontWeight: "600", textTransform: "uppercase", letterSpacing: "1px", color: "var(--text-muted)" }}>
          {borderType || "total"}
        </div>
      </div>

      <div style={{ marginTop: "20px" }}>
        <div style={{ fontSize: "36px", fontWeight: "700", fontFamily: "var(--font-heading)", color: "#ffffff", lineHeight: "1" }}>
          {value}
        </div>
        <div style={{ fontSize: "14px", color: "var(--text-secondary)", marginTop: "6px", fontWeight: "500" }}>
          {label}
        </div>
      </div>

      {/* Dynamic accent line at the bottom */}
      <div style={{
        position: "absolute",
        bottom: 0,
        left: 0,
        right: 0,
        height: "3px",
        background: `linear-gradient(90deg, ${color}, transparent)`
      }} />
    </div>
  )
}
