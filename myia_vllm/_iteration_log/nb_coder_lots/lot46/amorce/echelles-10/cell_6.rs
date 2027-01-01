// L'écrêtage de sécurité : évite le débordement numérique après le pole.
const CAP: f64 = 1.0e3;

// Le nombre de pas d'intégration par défaut du carnet.
const N_DEFAUT: i64 = 20000;

// Écrête le couplage pour qu'un stage de Runge-Kutta ne déborde pas.
fn borne(g: f64) -> f64 {
    (-CAP).max(CAP.min(g))
}

// Intègre dg/dt = f(g) par Runge-Kutta d'ordre 4 et rend le parcours (t, g).
fn rk4(g0: f64, t0: f64, t1: f64, n: i64, f: fn(f64) -> f64) -> Vec<(f64, f64)> {
    let h = (t1 - t0) / n as f64;
    let mut t = t0;
    let mut g = g0;
    let mut parcours = vec![(t, g)];
    for _ in 0..n {
        let k1 = f(g);
        let k2 = f(borne(g + 0.5 * h * k1));
        let k3 = f(borne(g + 0.5 * h * k2));
        let k4 = f(borne(g + h * k3));
        g = borne(g + (h / 6.0) * (k1 + 2.0 * k2 + 2.0 * k3 + k4));
        t += h;
        parcours.push((t, g));
    }
    parcours
}

// Couplage après le temps t, par intégration depuis t = 0.
fn g_au(t: f64, g0: f64, n: i64, f: fn(f64) -> f64) -> f64 {
    let parcours = rk4(g0, 0.0, t, n, f);
    parcours[parcours.len() - 1].1
}

println!("Flot depuis g0 = {} (en dessous du point fixe non trivial) :", py_repr(G0));
let temps: [f64; 7] = [-100.0, -50.0, -20.0, -5.0, 0.0, 10.0, 20.0];
for tv in temps.iter() {
    let t = *tv;
    println!("  t = {:+7.1} : g = {:.6}", t, g_au(t, G0, N_DEFAUT, beta));
}
println!("  t = {:+7.1} : g = {:.8}  (limite IR)", -150.0, g_au(-150.0, G0, 60000, beta));
