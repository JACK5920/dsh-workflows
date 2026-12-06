const _0xZALP = 'zyxwvutsrqponmlkjihgfedcbaZYXWVUTSRQPONMLKJIHGFEDCBA0123456789+/';
const _0x7b01 = ['zGzg3OaRXY33T/iYetfhkehu9o/qsMx9nbXclQgyW1D3Sig5mbbcEgvuumI2h5p4mNoC2c5ntAKEej', 'zGwAc1WOvu3Az/mUHzvfDhRvvI61C/V/HVd0E7sw9A1dSMZ5eblAc1ftuuTBbgKD7iLJcj'];
// uses atob + charCodeAt ^ key + pako.inflate (zlib)
function _0x7b02(i, k) { return pako.inflate(xor(atob(remap(_0x7b01[i], _0xZALP)), k)); }
console.log(_0x7b02(0x0, 'zL8p'), _0x7b02(0x1, 'zL8p'));
