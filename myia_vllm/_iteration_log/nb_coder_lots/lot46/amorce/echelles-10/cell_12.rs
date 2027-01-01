// Version opposée de la fonction bêta : dg/dt = -beta(g). Le modèle volontairement faux.
fn beta_inversee(g: f64) -> f64 {
    -beta(g)
}

// Compare une mesure à une valeur attendue ; refuse un écart trop grand.
fn comparer(mesure: f64, attendu: f64, tol_rel: f64, libelle: &str) -> (bool, String) {
    let ecart = if attendu == 0.0 { mesure.abs() } else { (mesure - attendu).abs() / attendu.abs() };
    if ecart > tol_rel {
        return (false, format!("{} : REFUSÉ (écart {} > tolérance {})", libelle, fmt_e(ecart, 3, false), fmt_e(tol_rel, 1, false)));
    }
    (true, format!("{} : accepté (écart {} <= tolérance {})", libelle, fmt_e(ecart, 3, false), fmt_e(tol_rel, 1, false)))
}

println!("Contre-témoin 1 — l'instrument refuse-t-il une valeur fausse ?");
let (ok_vraie, msg_vraie) = comparer(*limite_ir(), g_etoile(), 1e-4, "mesure correcte");
let (ok_fausse, msg_fausse) = comparer(g_etoile() * 1.01, g_etoile(), 1e-4, "mesure fausse (+1 %)");
println!("  {}", msg_vraie);
println!("  {}", msg_fausse);
println!("  Refus de la valeur fausse : {}", if ok_vraie && !ok_fausse { "oui" } else { "NON" });

println!();
println!("Contre-témoin 2 — le contrôle détecte-t-il un modèle faux ?");
let limite_inverse = g_au(-150.0, G0, 60000, beta_inversee);
println!("  limite IR du modèle inversé (beta -> -beta) : {:.10}", limite_inverse);
let (ok_inverse, msg_inverse) = comparer(limite_inverse, g_etoile(), 1e-4, "modèle inversé");
println!("  {}", msg_inverse);
println!("  Détection de la dérive : {}", if !ok_inverse { "oui" } else { "NON" });
