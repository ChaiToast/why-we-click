import { ImageResponse } from "next/og";

export const dynamic = "force-static";
export const alt = "Why We Click: what 808 MrBeast videos reveal about why people click";
export const size = { width: 1200, height: 630 };
export const contentType = "image/png";

export default function OpengraphImage() {
  return new ImageResponse(
    (
      <div
        style={{
          width: "100%",
          height: "100%",
          display: "flex",
          flexDirection: "column",
          justifyContent: "space-between",
          padding: 72,
          background: "#3D2FE0",
          color: "white",
        }}
      >
        <div style={{ fontSize: 36, fontWeight: 700, color: "#FFC933" }}>Why We Click</div>
        <div style={{ fontSize: 76, fontWeight: 800, lineHeight: 1.05, letterSpacing: -2 }}>
          What 808 MrBeast videos reveal about why people click
        </div>
        <div style={{ fontSize: 32, opacity: 0.85 }}>
          Guess which video won. Then see the psychology, and the money, behind it.
        </div>
      </div>
    ),
    size
  );
}
