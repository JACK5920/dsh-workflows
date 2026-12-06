// Separate chunk assembling runtime decoder with atob + charCodeAt XOR
import { _0xALPH } from './alphabet.js';
export function _0x4e2a(idx, key) {
  const raw = atob(remap(_0x9f10[idx], _0xALPH));
  let out = '';
  for (let i = 0; i < raw.length; i++) {
    out += String.fromCharCode(raw.charCodeAt(i) ^ key.charCodeAt(i % key.length));
  }
  return out;
}
