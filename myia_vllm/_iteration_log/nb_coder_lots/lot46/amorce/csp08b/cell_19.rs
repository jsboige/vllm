// Réappliquer la fermeture doit conserver le réseau déjà stabilisé et son entrée.
let mut original: Reseau = HashMap::new();
for (paire, valeurs) in &chaine {
    original.insert(*paire, valeurs.clone());
}
let (ok, ferme_chaine) = fermeture_chemins(&["A", "B", "C"], &chaine);
let (ok_bis, ferme_bis) = fermeture_chemins(&["A", "B", "C"], &ferme_chaine);
assert!(chaine == original && ok && ok_bis && ferme_bis == ferme_chaine);
assert!(ferme_chaine.iter().all(|(&(i, j), valeurs)| ferme_chaine[&(j, i)] == inverse_ensemble(valeurs)));
// Second réseau : A = B et B inclus dans C interdisent A disjoint de C.
let mut second_contradictoire: Reseau = HashMap::new();
second_contradictoire.insert(("A", "B"), ensemble(&["EQ"]));
second_contradictoire.insert(("B", "C"), ensemble(&["TPP"]));
second_contradictoire.insert(("A", "C"), ensemble(&["DC"]));
let (ok_impossible, impossible) = fermeture_chemins(&["A", "B", "C"], &second_contradictoire);
assert!(!ok_impossible);
assert!(impossible.iter().all(|(&(i, j), valeurs)| impossible[&(j, i)] == inverse_ensemble(valeurs)));
println!("Non-mutation, point fixe, converses et seconde contradiction vérifiés.");
