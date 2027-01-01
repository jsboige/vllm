// Exercice 2 : proposer une paire d'histoires de longueurs differentes et
// verifier avec distribution_k(h, 24).
// TODO etudiant

// La forme ecrite d'un booleen.
fn ecrit_booleen(valeur: bool) -> &'static str {
    if valeur {
        "True"
    } else {
        "False"
    }
}

let h1: Option<&str> = None; // TODO etudiant : premiere histoire
let h2: Option<&str> = None; // TODO etudiant : deuxieme histoire
if let (Some(premiere), Some(seconde)) = (h1, h2) {
    println!(
        "{} {}",
        premiere,
        texte_distribution(&distribution_k(premiere, 24))
    );
    println!(
        "{} {}",
        seconde,
        texte_distribution(&distribution_k(seconde, 24))
    );
    println!(
        "Collision : {}",
        ecrit_booleen(distribution_k(premiere, 24) == distribution_k(seconde, 24))
    );
};
