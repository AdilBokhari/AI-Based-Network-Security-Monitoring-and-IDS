import { defineConfig } from 'vitest/config';
import react from '@vitejs/plugin-react';
export default defineConfig({plugins:[react()], server:{proxy:{'/api':'http://127.0.0.1:8126','/docs':'http://127.0.0.1:8126','/openapi.json':'http://127.0.0.1:8126'}}, test:{environment:'jsdom',setupFiles:['./src/test-setup.ts'],include:['src/**/*.test.tsx'],maxWorkers:1}});
