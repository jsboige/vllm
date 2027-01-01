// Le témoin est stable par fermeture, mais n'admet aucune affectation atomique compatible.
let paires: [(&str, &str); 6] = [("1", "2"), ("1", "3"), ("1", "4"), ("2", "3"), ("2", "4"), ("3", "4")];
let mut temoin: Reseau = HashMap::new();
temoin.insert(("1", "2"), ensemble(&["PO"]));
temoin.insert(("1", "3"), ensemble(&["NTPP", "TPPi"]));
temoin.insert(("1", "4"), ensemble(&["TPP", "NTPPi"]));
temoin.insert(("2", "3"), ensemble(&["TPP", "NTPPi"]));
temoin.insert(("2", "4"), ensemble(&["NTPP", "TPPi"]));
temoin.insert(("3", "4"), ensemble(&["TPP", "TPPi"]));
let sommets = ["1", "2", "3", "4"];
let (coherent, ferme) = fermeture_chemins(&sommets, &temoin);
assert!(coherent && paires.iter().all(|p| ferme[p] == temoin[p]));

// Chaque domaine est énuméré dans l'ordre trié ; le compteur avance sur la dernière paire d'abord.
let domaines: Vec<Vec<&str>> = paires.iter().map(|p| {
    let mut trie: Vec<&str> = temoin[p].iter().copied().collect();
    trie.sort();
    trie
}).collect();
let mut index = vec![0usize; paires.len()];
let mut examines = 0;
let mut compatibles = 0;
loop {
    let mut atomique: HashMap<(&str, &str), &str> = HashMap::new();
    for (p, k) in index.iter().enumerate() {
        atomique.insert(paires[p], domaines[p][*k]);
    }
    let converses: Vec<((&str, &str), &str)> = atomique.iter().map(|(&(a, b), r)| ((b, a), converse()[*r])).collect();
    for ((b, a), r) in converses {
        atomique.insert((b, a), r);
    }
    examines += 1;
    // Une réalisation doit respecter la table sur chaque triangle orienté.
    let respecte = triplets(&sommets).iter().all(|&(a, b, c)| {
        table()[&(atomique[&(a, b)], atomique[&(b, c)])].contains(atomique[&(a, c)])
    });
    if respecte {
        compatibles += 1;
    }
    let mut epuise = false;
    for rang in (0..paires.len()).rev() {
        index[rang] += 1;
        if index[rang] < domaines[rang].len() {
            break;
        }
        index[rang] = 0;
        if rang == 0 {
            epuise = true;
        }
    }
    if epuise {
        break;
    }
}
assert!(examines == 32 && compatibles == 0);
println!("Fermeture : {}, domaines inchangés", ecrit_booleen(coherent));
println!("Affectations atomiques examinées : {} ; compatibles : {}", examines, compatibles);
