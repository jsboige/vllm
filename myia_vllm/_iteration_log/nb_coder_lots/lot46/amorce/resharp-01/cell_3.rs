// Traduction de l'intersection RE# : longueur + presence de chaque chiffre.
// Chaque assertion (?=.*d) teste la presence sans consommer de caractere.
let mut lookaheads = String::new();
for d in "123456789".chars() {
    lookaheads.push_str(&format!("(?=.*{})", d));
}
let motif_presence = match Regex::new(&format!("{}[1-9]{{9}}", lookaheads)) {
    Ok(r) => r,
    Err(e) => panic!("motif de presence invalide : {}", e),
};

println!("Motif de presence : {}", motif_presence.as_str());
println!("{:<12} | presence (intersection)", "ligne");
for ligne in lignes {
    println!("{:<12} | {}", ligne, bool_py(correspond_entierement(&motif_presence, ligne)));
};
