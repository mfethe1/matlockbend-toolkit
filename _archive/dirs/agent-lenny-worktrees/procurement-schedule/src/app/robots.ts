import { MetadataRoute } from "next";

export default function robots(): MetadataRoute.Robots {
  return {
    rules: [
      {
        userAgent: "*",
        allow: "/",
        disallow: [
          "/api/",
          "/auth/",
          "/dashboard/",
          "/estimate/",
          "/billing/",
          "/customer/",
          "/memories/",
          "/preview-home/",
          "/share/",
          "/store/",
          "/verify/",
        ],
      },
    ],
    sitemap: "https://buildbid.app/sitemap.xml",
  };
}
