import type { NextConfig } from "next";

// The browser only talks to this server; "/backend" is forwarded to the API.
// That keeps the session cookie same-site. Fixed at build time by Next.js.
const API_URL = process.env.JOBOS_API_URL ?? "http://localhost:8000";

const nextConfig: NextConfig = {
  output: "standalone",
  poweredByHeader: false,
  // Next.js cuts forwarded bodies at 10 MB. The API allows 10 MB files and must see
  // a larger one whole to answer with a clear error.
  experimental: { proxyClientMaxBodySize: "32mb" },
  async rewrites() {
    return [{ source: "/backend/:path*", destination: `${API_URL}/:path*` }];
  },
  async headers() {
    return [
      {
        source: "/:path*",
        headers: [
          { key: "X-Content-Type-Options", value: "nosniff" },
          { key: "X-Frame-Options", value: "DENY" },
          { key: "Referrer-Policy", value: "same-origin" },
        ],
      },
    ];
  },
};

export default nextConfig;
