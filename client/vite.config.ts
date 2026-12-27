import path from "node:path"

import react from "@vitejs/plugin-react"
import tailwindcss from "@tailwindcss/vite"

import { defineConfig } from "vite"
import { visualizer } from "rollup-plugin-visualizer"


export default defineConfig(({ mode }) => ({

  plugins: [

    react(),

    tailwindcss(),

    ...(mode === "analyze"

      ? [

          visualizer({

            filename: "stats.html",

            template: "treemap",

            gzipSize: true,

            brotliSize: true,

            open: true

          })

        ]

      : [])

  ],

  resolve: {

    alias: {

      "@": path.resolve(__dirname, "./src")

    }

  },

  server: {

    port: 5173,

    strictPort: true

  },

  build: {

    sourcemap: false,

    minify: true,

    reportCompressedSize: true

  }

}))