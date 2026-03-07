interface Props {
  data: Record<string, number>;
}

export default function UsageChart({ data }: Props) {
  const entries = Object.entries(data);
  const maxVal = Math.max(...entries.map(([, v]) => v), 1);

  return (
    <div
      style={{
        display: "flex",
        gap: 8,
        alignItems: "flex-end",
        height: 140,
        padding: 16,
        background: "var(--surface)",
        border: "1px solid var(--border)",
        borderRadius: "var(--radius)",
      }}
    >
      {entries.map(([meter, qty]) => (
        <div
          key={meter}
          style={{
            flex: 1,
            display: "flex",
            flexDirection: "column",
            alignItems: "center",
            gap: 4,
          }}
        >
          <div
            style={{
              width: "100%",
              maxWidth: 60,
              height: `${(qty / maxVal) * 90}px`,
              minHeight: qty > 0 ? 4 : 0,
              background: "linear-gradient(to top, var(--accent), var(--accent2))",
              borderRadius: 4,
              transition: "height 0.3s ease",
            }}
          />
          <span style={{ fontSize: 12, color: "var(--text)" }}>{meter}</span>
          <span style={{ fontSize: 11, color: "var(--text2)" }}>{qty.toLocaleString()}</span>
        </div>
      ))}
    </div>
  );
}
