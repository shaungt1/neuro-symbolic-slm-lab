import { defineConfig } from "vite"
import react from "@vitejs/plugin-react"
import tailwindcss from "@tailwindcss/vite"
import { fileURLToPath, URL } from "node:url"

export default defineConfig({
  base:"./",plugins:[react(),tailwindcss()],
  resolve:{alias:{"@":fileURLToPath(new URL("./src",import.meta.url))}},
  server:{host:"127.0.0.1",port:Number(process.env.LAB_UI_PORT||5173),strictPort:true,proxy:{"/api":{target:`http://127.0.0.1:${process.env.LAB_API_PORT||8000}`,ws:true}}}
})
