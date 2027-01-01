// Solution exacte de dg/dt = b g^3 - c g, avec g(0) = g0 (séparation des variables).
fn forme_fermee(g0: f64, t: f64) -> f64 {
    let k = B - C / g0.powf(2.0);
    let d = B - k * (2.0 * B * C * t).exp();
    if d <= 0.0 {
        return f64::NAN;   // au-delà du pole, la solution réelle n'existe plus
    }
    (C / d).sqrt().copysign(g0)
}

println!("Contrôle 1 — intégration numérique contre forme fermée :");
println!("{:>8} {:>14} {:>14} {:>16}", "t", "g (RK4)", "g (fermé)", "écart relatif");
let temps: [f64; 8] = [-100.0, -50.0, -20.0, -5.0, 0.0, 5.0, 10.0, 20.0];
for tv in temps.iter() {
    let t = *tv;
    let num = g_au(t, G0, N_DEFAUT, beta);
    let ana = forme_fermee(G0, t);
    let ecart = (num - ana).abs() / ana.abs();
    println!("{:8.1} {:14.9} {:14.9} {:>16}", t, num, ana, fmt_e(ecart, 3, false));
};
