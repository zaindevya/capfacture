import type { MetadataRoute } from "next";

import { buildCanonicalUrl, SITE_URL } from "@/lib/seo";

export default function robots(): MetadataRoute.Robots {
  return {
    rules: [
      {
        userAgent: "*",
        allow: "/",
        disallow: ["/jobs/", "/cabinet/", "/api/", "/auth/"],
      },
    ],
    sitemap: buildCanonicalUrl("/sitemap.xml"),
    host: SITE_URL,
  };
}
