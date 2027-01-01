// Presence ordonnee : 5 doit preceder 7, en plus de la presence des neuf chiffres.
let motif_5_avant_7 = match Regex::new(&format!("{}(?=.*5.*7)[1-9]{{9}}", lookaheads)) {
    Ok(r) => r,
    Err(e) => panic!("motif ordonne invalide : {}", e),
};

println!("{:<12} | presence | 5 avant 7", "ligne");
for ligne in lignes {
    // En Python, un booleen formate avec une specification (<8) passe par int : la colonne
    // « presence » imprime 1 ou 0 aligne a gauche sur 8 ; la derniere colonne imprime True/False.
    let presence_chiffre = if correspond_entierement(&motif_presence, ligne) { "1" } else { "0" };
    println!(
        "{:<12} | {:<8} | {}",
        ligne,
        presence_chiffre,
        bool_py(correspond_entierement(&motif_5_avant_7, ligne))
    );
};
