/// <reference types="vitest/config" />
import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";
import tailwindcss from "@tailwindcss/vite";
import { VitePWA } from "vite-plugin-pwa";

export default defineConfig({
  plugins: [
    react(),
    tailwindcss(),
    VitePWA({
      registerType: "autoUpdate",
      includeAssets: ["icon.svg"],
      manifest: {
        name: "PriceWise Ghana",
        short_name: "PriceWise",
        description: "Sell now or hold a month? Crop price advice for Ghanaian markets.",
        theme_color: "#14532d",
        background_color: "#f7f7f2",
        display: "standalone",
        start_url: "/",
        icons: [
          { src: "icon.svg", sizes: "any", type: "image/svg+xml" },
          { src: "icon-192.png", sizes: "192x192", type: "image/png" },
          { src: "icon-512.png", sizes: "512x512", type: "image/png" },
          { src: "icon-maskable-512.png", sizes: "512x512", type: "image/png", purpose: "maskable" },
        ],
      },
      workbox: {
        globPatterns: ["**/*.{js,css,html,svg,png}"],
        runtimeCaching: [
          {
            urlPattern: ({ url }) => url.pathname.endsWith("/v1/bootstrap"),
            handler: "NetworkFirst", // fresh when online; saved copy if the network is slow or gone
            options: { cacheName: "bootstrap", networkTimeoutSeconds: 4, expiration: { maxEntries: 2 } },
          },
        ],
      },
    }),
  ],
  test: { environment: "node" },
});
