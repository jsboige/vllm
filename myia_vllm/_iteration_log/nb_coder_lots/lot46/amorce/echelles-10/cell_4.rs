// La fonction bêta du modèle jouet : dg/dt = b g^3 - c g.
fn beta(g: f64) -> f64 {
    B * g.powf(3.0) - C * g
}

// La dérivée de la fonction bêta : elle décide de l'attractivité.
fn beta_prime(g: f64) -> f64 {
    3.0 * B * g.powf(2.0) - C
}

// Les zéros de la fonction bêta : le point gaussien et le point non trivial.
fn points_fixes() -> [f64; 3] {
    let p = (C / B).sqrt();
    [0.0, p, -p]
}

// L'écriture en notation exponentielle de la source : la mantisse, « e », le signe de
// l'exposant et au moins deux chiffres d'exposant.
fn fmt_e(x: f64, precision: usize, signe: bool) -> String {
    let brut = if signe {
        format!("{:+.prec$e}", x, prec = precision)
    } else {
        format!("{:.*e}", precision, x)
    };
    // Le découpage est sûr : l'écriture exponentielle contient toujours un « e », et son
    // exposant est toujours un entier.
    let (mantisse, exposant) = brut.split_once('e').unwrap();
    let e: i32 = exposant.parse().unwrap();
    format!("{}e{}{:02}", mantisse, if e < 0 { "-" } else { "+" }, e.unsigned_abs())
}

println!("Points fixes et leur nature :");
for g in points_fixes() {
    let p = beta_prime(g);
    let nature = if p < 0.0 { "attracteur UV, répulsif IR" } else { "attracteur IR, répulsif UV" };
    println!("  g* = {:+.4} : beta(g*) = {}, beta'(g*) = {:+.4} -> {}", g, fmt_e(beta(g), 2, true), p, nature);
}
println!("  Le point non trivial vaut sqrt(c/b) = {:.6}.", (C / B).sqrt());
