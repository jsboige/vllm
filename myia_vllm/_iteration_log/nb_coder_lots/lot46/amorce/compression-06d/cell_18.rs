// Exercice 3 : distribution sur les 2 bits suivants pour x = "101".
// TODO etudiant
let x = "101";
println!("x = {}", x);
println!(
    "distribution : {}",
    texte_distribution(&distribution_etat_suivant(x, 2))
);
