const { spawn } = require('child_process');
const net = require('net');
const path = require('path');

console.log('Starting Next.js production server with dual-stack (IPv4 + IPv6) on port 3000...');

const nextProc = spawn('npx.cmd', ['next', 'start', '-H', '0.0.0.0', '-p', '3000'], {
  cwd: path.resolve(__dirname),
  stdio: 'inherit',
  shell: true
});

nextProc.on('error', (err) => {
  console.error('Failed to spawn Next.js process:', err);
});

// Wait 2 seconds for Next.js to start on 0.0.0.0:3000, then bind ::1:3000 forwarder
setTimeout(() => {
  const v6Server = net.createServer((clientSocket) => {
    const targetSocket = net.connect(3000, '127.0.0.1');
    clientSocket.pipe(targetSocket).pipe(clientSocket);
    targetSocket.on('error', () => clientSocket.destroy());
    clientSocket.on('error', () => targetSocket.destroy());
  });

  v6Server.listen(3000, '::1', () => {
    console.log('[Dual-Stack] IPv6 forwarder active on [::1]:3000 -> 127.0.0.1:3000');
    console.log('✓ GreenCloud OS Dashboard is accessible at:');
    console.log('   - http://localhost:3000');
    console.log('   - http://127.0.0.1:3000');
  });

  v6Server.on('error', (err) => {
    console.log('[Dual-Stack] IPv6 note:', err.message);
  });
}, 2000);

process.on('SIGINT', () => {
  nextProc.kill();
  process.exit(0);
});
process.on('SIGTERM', () => {
  nextProc.kill();
  process.exit(0);
});
