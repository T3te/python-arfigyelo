// PM2 Ecosystem konfiguráció - Python FastAPI Árfigyelő
// Használat: pm2 start ecosystem.config.js

module.exports = {
  apps: [
    {
      name: 'python-arfigyelo',
      script: '.venv/bin/uvicorn',
      args: 'main:app --host 127.0.0.1 --port 3031',
      cwd: '/var/www/dicemagic.hu/python-arfigyelo',
      interpreter: 'none',
      instances: 1,
      autorestart: true,
      watch: false,
      max_memory_restart: '500M',
      env: {
        NODE_ENV: 'production',
      },
      error_file: '/var/log/pm2/python-arfigyelo-error.log',
      out_file: '/var/log/pm2/python-arfigyelo-out.log',
      log_date_format: 'YYYY-MM-DD HH:mm:ss Z',
      merge_logs: true,
    },
  ],
};
