import type { NextConfig } from "next";

const nextConfig: NextConfig = {
  images: {
    unoptimized: true,
  },
  async rewrites() {
    const backendUrl = process.env.NEXT_PUBLIC_API_URL || "http://127.0.0.1:8000";
    return [
      {
        source: "/assets/logos/:path*",
        destination: `${backendUrl}/assets/logos/:path*`,
      },
    ];
  },
};

export default nextConfig;
