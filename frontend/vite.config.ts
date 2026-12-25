import { defineConfig } from "vite";
import { VitePWA } from "vite-plugin-pwa";

export default defineConfig({
  plugins: [VitePWA({
    manifest: false,
    registerType: "autoUpdate",
    injectRegister: "auto",
    workbox: {
      importScripts: ["/push-handler.js"],
      navigateFallback: "/index.html",
      navigateFallbackDenylist: [/^\/api\//],
      globPatterns: ["**/*.{js,css,html,png,webmanifest}"],
    },
  })],
  server: {
    port: 5173,
    proxy: {
      "/api": {
        target: "http://localhost:8000",
        changeOrigin: true,
        rewrite: (path) => path.replace(/^\/api/, ""),
      },
    },
  },
});
