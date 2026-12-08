// Pesan sekali tampil antar layar (misal: "Paracetamol ditambahkan").
let pending = null;
export const setFlash = (msg) => { pending = msg; };
export const takeFlash = () => { const m = pending; pending = null; return m; };
