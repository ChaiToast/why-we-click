import type { NextConfig } from "next";

// scripts/build_static.py sets these to produce a site with no server.
const isStatic = process.env.NEXT_PUBLIC_STATIC === "1";

const nextConfig: NextConfig = {
  images: {
    unoptimized: true,
  },
  ...(isStatic && {
    output: "export" as const,
    trailingSlash: true,
    basePath: process.env.NEXT_PUBLIC_BASE_PATH || "",
  }),
};

export default nextConfig;
