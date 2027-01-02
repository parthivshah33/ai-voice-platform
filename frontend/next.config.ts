import type { NextConfig } from "next";

// Signed-in screens must not be framed by another site. The widget page must be.
const NO_FRAMING = [{ key: "Content-Security-Policy", value: "frame-ancestors 'self'" }];

const nextConfig: NextConfig = {
  cacheComponents: true,
  partialPrefetching: true,
  devIndicators: false,
  // The Docker image sets this. Local `next start` keeps the normal output.
  output: process.env.NEXT_OUTPUT === "standalone" ? "standalone" : undefined,
  async headers() {
    return ["/", "/login", "/signup"].map((source) => ({ source, headers: NO_FRAMING }));
  },
  turbopack: {
    rules: {
      "*.css": {
        loaders: ["@tailwindcss/turbopack"],
        as: "*.css",
      },
    },
  },
};

export default nextConfig;
