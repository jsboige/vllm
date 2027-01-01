// Contrôle 2 — la limite dans l'IR doit être le point fixe non trivial.

// Le point fixe non trivial, racine positive de la fonction bêta.
fn g_etoile() -> f64 {
    (C / B).sqrt()
}

// La limite IR du flot, calculée une seule fois et gardée pour les cellules suivantes.
fn limite_ir() -> &'static f64 {
    static VALEUR: OnceLock<f64> = OnceLock::new();
    VALEUR.get_or_init(|| g_au(-150.0, G0, 60000, beta))
}

println!("Contrôle 2 — limite IR :");
println!("  g(t = -150)      = {:.10}", limite_ir());
println!("  g* = sqrt(c/b)   = {:.10}", g_etoile());
println!("  écart            = {}", fmt_e((*limite_ir() - g_etoile()).abs(), 3, false));

// Contrôle 3 — le pole : on le cherche numériquement, on le compare à la forme fermée.
const G1: f64 = 0.3;
const SEUIL: f64 = 10.0;

// L'instant maximal exploré pour chercher le franchissement.
const T_MAX: f64 = 12.0;

// Premier instant où le flot franchit `seuil`, ou None s'il ne le franchit pas.
fn instant_du_pole(g0: f64, seuil: f64, n: i64) -> Option<f64> {
    for (t, g) in rk4(g0, 0.0, T_MAX, n, beta) {
        if g.abs() >= seuil {
            return Some(t);
        }
    }
    None
}

// Instant où la forme fermée atteint `seuil` (avant le pole).
fn instant_ferme(g0: f64, seuil: f64) -> Option<f64> {
    let k = B - C / g0.powf(2.0);
    if k <= 0.0 {
        return None;
    }
    let ratio = (B - C / (seuil * seuil)) / k;
    if ratio <= 0.0 {
        return None;
    }
    Some(ratio.ln() / (2.0 * B * C))
}

println!();
println!("Contrôle 3 — franchissement de g = {:.0} par un couplage initial g0 = {} :", SEUIL, py_repr(G1));
for n in [2000i64, 8000, 32000] {
    match instant_du_pole(G1, SEUIL, n) {
        Some(t_num) => println!("  n = {:6} : t_num = {:.6}", n, t_num),
        None => println!("  n = {:6} : t_num = None", n),
    }
}
let t_ferme = instant_ferme(G1, SEUIL);
let t_pole = (B / (B - C / G1.powf(2.0))).ln() / (2.0 * B * C);
println!("  forme fermée (même seuil) : t = {:.6}", t_ferme.unwrap_or(f64::NAN));
println!("  pole exact (dénominateur nul) : t = {:.6}", t_pole);
