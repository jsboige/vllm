// La crate fancy-regex porte les assertions d'anticipation (?=...) que la crate regex refuse.
// Une seule directive :dep, en tete de la premiere cellule de code.
:dep fancy-regex = "=0.21.0"

use fancy_regex::Regex;

/// Rend un booleen a la maniere de Python : "True" ou "False".
fn bool_py(b: bool) -> &'static str {
    if b { "True" } else { "False" }
}

/// Correspondance sur toute la chaine (equivalent de fullmatch) : le motif doit couvrir
/// le texte du premier au dernier caractere.
fn correspond_entierement(motif: &Regex, texte: &str) -> bool {
    matches!(motif.find(texte), Ok(Some(m)) if m.start() == 0 && m.end() == texte.len())
}

// Six lignes candidates, choisies pour separer les motifs testes ensuite.
let lignes: [&str; 6] = [
    "534678912", // ligne valide (premier ordre)
    "987654321", // permutation, mais 7 precede 5
    "123456789", // ordre croissant
    "123456788", // 8 repete, 9 absent
    "12345678",  // trop courte
    "123456780", // contient un zero
];

// Le motif de base : neuf caracteres, chacun dans 1-9.
let motif_base = match Regex::new(r"[1-9]{9}") {
    Ok(r) => r,
    Err(e) => panic!("motif de base invalide : {}", e),
};

println!("{:<12} | motif de base [1-9]{{9}}", "ligne");
for ligne in lignes {
    println!("{:<12} | {}", ligne, bool_py(correspond_entierement(&motif_base, ligne)));
};
