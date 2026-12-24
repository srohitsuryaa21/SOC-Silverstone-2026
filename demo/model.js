const mean = a => a.reduce((s, v) => s + v, 0) / a.length;
export function fit(x, y) { const mx = mean(x), my = mean(y), b = x.reduce((s, v, i) => s + (v - mx) * (y[i] - my), 0) / x.reduce((s, v) => s + (v - mx) ** 2, 0); return {a:my - b * mx, b}; }
export function corr(x, y) { const mx = mean(x), my = mean(y); let xy = 0, xx = 0, yy = 0; x.forEach((v, i) => { xy += (v - mx) * (y[i] - my); xx += (v - mx) ** 2; yy += (y[i] - my) ** 2; }); return xy / Math.sqrt(xx * yy); }
