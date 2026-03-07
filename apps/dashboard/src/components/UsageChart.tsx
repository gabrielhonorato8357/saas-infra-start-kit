/** Simple bar chart for usage by meter — polling-based for now. */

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
        height: 120,
        marginTop: 16,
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
              height: `${(qty / maxVal) * 80}px`,
              minHeight: qty > 0 ? 4 : 0,
              backgroundColor: "#4a90d9",
              borderRadius: 4,
            }}
          />
          <span style={{ fontSize: 12 }}>{meter}</span>
          <span style={{ fontSize: 11, color: "#666" }}>{qty}</span>
        </div>
      ))}
    </div>
  );
}
