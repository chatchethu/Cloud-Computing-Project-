import type { NextConfig } from "next";

// In production (Render), NEXT_PUBLIC_API_URL points to the backend service.
// Locally it falls back to localhost:8000.
const API_URL = process.env.NEXT_PUBLIC_API_URL || "http://127.0.0.1:8000";

const nextConfig: NextConfig = {
  async rewrites() {
    return [
      {
        source: '/api/:path*',
        destination: `${API_URL}/api/:path*`,
      },
    ];
  },
};

export default nextConfig;
