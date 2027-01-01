use std::sync::OnceLock;

// Les quatre paramètres du modèle jouet : les deux coefficients de la fonction bêta,
// le couplage initial et l'échelle de référence.
const B: f64 = 1.0;
const C: f64 = 0.04;
const G0: f64 = 0.1;
const MU0: f64 = 1.0;

/// La forme textuelle d'un flottant : la plus courte écriture qui se relit, avec « .0 »
/// pour un entier, et un exposant « e±NN » hors de la plage où la notation décimale suffit.
fn py_repr(x: f64) -> String {
    if x.is_nan() {
        return "nan".to_string();
    }
    if x.is_infinite() {
        return if x > 0.0 { "inf".to_string() } else { "-inf".to_string() };
    }
    let brut = format!("{:e}", x);
    // Le découpage est sûr : l'écriture « {:e} » contient toujours un « e ».
    let (mantisse, exposant) = brut.split_once('e').unwrap();
    let signe = if mantisse.starts_with('-') { "-" } else { "" };
    let chiffres: String = mantisse.chars().filter(|c| c.is_ascii_digit()).collect();
    // De même, l'exposant de cette écriture est toujours un entier.
    let decpt = exposant.parse::<i32>().unwrap() + 1;
    if decpt <= -4 || decpt > 16 {
        let mut mant = String::new();
        mant.push_str(&chiffres[0..1]);
        if chiffres.len() > 1 {
            mant.push('.');
            mant.push_str(&chiffres[1..]);
        }
        let e = decpt - 1;
        format!("{}{}e{}{:02}", signe, mant, if e < 0 { "-" } else { "+" }, e.unsigned_abs())
    } else if decpt <= 0 {
        format!("{}0.{}{}", signe, "0".repeat((-decpt) as usize), chiffres)
    } else if decpt as usize >= chiffres.len() {
        format!("{}{}{}.0", signe, chiffres, "0".repeat(decpt as usize - chiffres.len()))
    } else {
        format!("{}{}.{}", signe, &chiffres[..decpt as usize], &chiffres[decpt as usize..])
    }
}

println!("Modèle chargé : b = {}, c = {}, g0 = {}, mu0 = {}", py_repr(B), py_repr(C), py_repr(G0), py_repr(MU0));
println!("Temps du carnet : t = ln(mu / {}), donc t > 0 vers les hautes énergies (UV).", py_repr(MU0));
