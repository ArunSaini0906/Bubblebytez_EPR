export function log(message) {
  console.log(`[LOG] ${new Date().toISOString()} - ${message}`);
}

export function error(message) {
  console.error(`[ERROR] ${new Date().toISOString()} - ${message}`);
}