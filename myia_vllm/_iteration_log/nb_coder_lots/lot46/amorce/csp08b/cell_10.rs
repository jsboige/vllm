// Un réseau : la contrainte de chaque paire ordonnée de régions.
type Reseau = HashMap<(&'static str, &'static str), Relations>;

// Les triplets ordonnés de sommets distincts, dans l'ordre où la source les énumère.
fn triplets(sommets: &[&'static str]) -> Vec<(&'static str, &'static str, &'static str)> {
    let mut sortie = Vec::new();
    for &i in sommets {
        for &j in sommets {
            for &k in sommets {
                if i != j && j != k && i != k {
                    sortie.push((i, j, k));
                }
            }
        }
    }
    sortie
}

fn inverse_ensemble(valeurs: &Relations) -> Relations {
    valeurs.iter().map(|r| converse()[*r]).collect()
}

fn composition(gauche: &Relations, droite: &Relations) -> Relations {
    let mut reunion = Relations::new();
    for a in gauche {
        for b in droite {
            reunion.extend(table()[&(*a, *b)].iter().copied());
        }
    }
    reunion
}

/// Retourne (cohérent par chemins, réseau réduit), sans modifier l'entrée.
fn fermeture_chemins(sommets: &[&'static str], contraintes: &Reseau) -> (bool, Reseau) {
    let uniques: HashSet<&'static str> = sommets.iter().copied().collect();
    assert!(uniques.len() == sommets.len(), "Sommets répétés");
    let mut reseau: Reseau = HashMap::new();
    for &i in sommets {
        for &j in sommets {
            if i != j {
                // Toute paire non contrainte admet initialement les huit relations.
                reseau.insert((i, j), relations());
            }
        }
    }
    for (&(i, j), valeurs) in contraintes {
        let valide = reseau.contains_key(&(i, j)) && !valeurs.is_empty() && valeurs.is_subset(&relations());
        assert!(valide, "Contrainte invalide");
        let directe: Relations = reseau[&(i, j)].intersection(valeurs).copied().collect();
        reseau.insert((i, j), directe);
        let converse_du_contraint = inverse_ensemble(valeurs);
        let indirecte: Relations = reseau[&(j, i)].intersection(&converse_du_contraint).copied().collect();
        reseau.insert((j, i), indirecte);
    }
    if reseau.values().any(|v| v.is_empty()) {
        return (false, reseau);
    }
    let mut modifie = true;
    while modifie {
        modifie = false;
        for &(i, j, k) in &triplets(sommets) {
            // Le chemin i → j → k restreint la contrainte directe i → k.
            let composee = composition(&reseau[&(i, j)], &reseau[&(j, k)]);
            let nouveau: Relations = reseau[&(i, k)].intersection(&composee).copied().collect();
            if nouveau.is_empty() {
                reseau.insert((i, k), Relations::new());
                reseau.insert((k, i), Relations::new());
                return (false, reseau);
            }
            if nouveau != reseau[&(i, k)] {
                reseau.insert((i, k), nouveau.clone());
                reseau.insert((k, i), inverse_ensemble(&nouveau));
                modifie = true;
            }
        }
    }
    (true, reseau)
}

println!("Fermeture par chemins définie : intersection, converse et point fixe.");
