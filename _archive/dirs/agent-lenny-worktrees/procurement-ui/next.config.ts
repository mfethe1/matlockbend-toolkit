import type { NextConfig } from "next";
const nextConfig: NextConfig = {
  // Allow large blueprint uploads (construction drawings can be 50-200MB)
  experimental: {
    serverActions: {
      bodySizeLimit: "500mb",
    },
  },

  // Extend function timeout for AI extraction of large blueprints
  serverExternalPackages: ["sharp"],

  eslint: {
    ignoreDuringBuilds: true,
  },

  images: {
    remotePatterns: [
      {
        protocol: "https",
        hostname: "wiabsinaaidthbdtxief.supabase.co",
      },
    ],
  },
};

export default nextConfig;
