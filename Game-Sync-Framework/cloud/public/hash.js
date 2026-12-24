/**
 * FNV-1a folded to 32 bits, the same function as gsf::hashBytes.
 * @param {string} value
 * @returns {number}
 */
export function hashText(value) {
  let h = 14695981039346656037n;
  for (const b of new TextEncoder().encode(value)) h = BigInt.asUintN(64, (h ^ BigInt(b)) * 1099511628211n);
  return Number((h ^ (h >> 32n)) & 0xffffffffn);
}
