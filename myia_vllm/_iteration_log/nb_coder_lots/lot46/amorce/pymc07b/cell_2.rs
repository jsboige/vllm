:dep libm = "=0.2.16"
// L'unique crate du carnet, declaree une seule fois en tete : `libm` fournit `erf` et `erfc`.
// La densite et la fonction de repartition de la loi normale centree reduite sont ecrites
// ci-dessous, la ou la source appelait sa bibliotheque statistique.

// Demonstration numerique : la mise a jour closed-form EP (V(t), W(t)) de ce carnet.
// On calcule l'equivalent analytique exact de ce que NUTS approxime par echantillonnage dans PyMC-07.

// Memes parametres qu'a l'initialisation (cellule 7 de PyMC-07) : mu=25, sigma=25/3, beta=sigma/2
let mu_w = 25.0_f64;
let mu_l = 25.0_f64;         // un match entre deux joueurs de skill identique (priors egaux)
let sig_w = 25.0_f64 / 3.0;  // sigma initial
let sig_l = sig_w;
let beta = (25.0_f64 / 3.0) / 2.0;

/// Fonction de repartition de la loi normale centree reduite : `erf` au centre, `erfc` en queue,
/// pour ne rien perdre de la queue lors de la soustraction a un.
fn norm_cdf(z: f64) -> f64 {
    let x = z * std::f64::consts::FRAC_1_SQRT_2;
    if x.abs() < std::f64::consts::FRAC_1_SQRT_2 {
        0.5 + 0.5 * libm::erf(x)
    } else {
        let queue = 0.5 * libm::erfc(x.abs());
        if x > 0.0 { 1.0 - queue } else { queue }
    }
}

/// Densite de la loi normale centree reduite.
fn norm_pdf(z: f64) -> f64 {
    (-0.5 * z * z).exp() / (2.0 * std::f64::consts::PI).sqrt()
}

// Fonctions de troncature de la Gaussienne centree reduite (formules ci-dessus)
let c = (2.0 * beta * beta + sig_w * sig_w + sig_l * sig_l).sqrt();  // denominateur commun
let t = (mu_w - mu_l) / c;                                          // ecart standardise
let v = norm_pdf(t) / norm_cdf(t);                                  // V(t)
let w = v * (v + t);                                                // W(t)

// Mises a jour closed-form (formes fermees de Herbrich-Minka-Graepel 2007)
let mu_w_new = mu_w + sig_w * sig_w * v / c;
let mu_l_new = mu_l - sig_l * sig_l * v / c;
// Fermeture canonique : la variance se contracte du facteur (sigma^2 / c^2) * W(t),
// et NON de W(t) seul (sinon sigma -> 5.02 au lieu de 7.19).
let sig_w_new = (sig_w * sig_w * (1.0 - (sig_w * sig_w / (c * c)) * w)).sqrt();
let sig_l_new = (sig_l * sig_l * (1.0 - (sig_l * sig_l / (c * c)) * w)).sqrt();

// Seconde voie des fonctions auxiliaires et des resultats, valable pour tous les parametres.
let v0 = norm_pdf(0.0) / norm_cdf(0.0);
assert!((v0 * v0 - 2.0 / std::f64::consts::PI).abs() < 1e-12);   // V(0) = sqrt(2/pi), donc V(0)^2 = 2/pi
assert!((norm_cdf(0.37) - 0.5 * libm::erfc(-0.37 * std::f64::consts::FRAC_1_SQRT_2)).abs() < 1e-12);   // Phi(t) = erfc(-t/sqrt(2)) / 2
assert!((mu_w_new - mu_w + (mu_l_new - mu_l)).abs() < 1e-9 && sig_w_new == sig_l_new);   // incertitudes egales : deplacements opposes
assert!(sig_w_new < sig_w && sig_l_new < sig_l);   // l'incertitude se contracte d'un facteur borne par sigma^2 / c^2 < 1

println!("Mise a jour closed-form EP sur un match (priors egaux, mu=25, sigma=8.33)");
println!("  c = {:.4}   t = {:.4}   V(t) = {:.4}   W(t) = {:.4}", c, t, v, w);
println!("  GAGNANT : mu {:.2} -> {:.2}   sigma {:.2} -> {:.2}", mu_w, mu_w_new, sig_w, sig_w_new);
println!("  PERDANT  : mu {:.2} -> {:.2}   sigma {:.2} -> {:.2}", mu_l, mu_l_new, sig_l, sig_l_new);
println!("Constate : le gagnant monte, le perdant descend, l'incertitude (sigma) se contracte");
println!("des deux cotes -- exactement la dynamique qu'on retrouve dans les sorties NUTS des sections 2-3 de PyMC-07,");
println!("mais ici en O(1) analytique (aucun echantillonnage).");
