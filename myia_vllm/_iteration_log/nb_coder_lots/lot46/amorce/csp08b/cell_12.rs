// Deux inclusions successives restreignent la relation entre les extrémités.
let mut chaine: Reseau = HashMap::new();
chaine.insert(("A", "B"), ensemble(&["TPP"]));
chaine.insert(("B", "C"), ensemble(&["TPP"]));
let (coherent, reduit) = fermeture_chemins(&["A", "B", "C"], &chaine);
assert!(coherent && reduit[&("A", "C")] == ensemble(&["TPP", "NTPP"]));
println!("Chaîne : {} A vers C : {}", ecrit_booleen(coherent), liste_triee(&reduit[&("A", "C")]));
let mut contradictoire = chaine.clone();
contradictoire.insert(("A", "C"), ensemble(&["DC"]));
let (coherent_contradictoire, _) = fermeture_chemins(&["A", "B", "C"], &contradictoire);
assert!(!coherent_contradictoire);
println!("Avec A disjoint de C : {}", ecrit_booleen(coherent_contradictoire));
