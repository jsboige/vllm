use std::collections::{HashMap, HashSet};
use std::sync::OnceLock;

// Les huit relations de base du calcul, dans l'ordre où la définition les énumère.
const RELATIONS: [&str; 8] = ["DC", "EC", "PO", "EQ", "TPP", "NTPP", "TPPi", "NTPPi"];

// Une contrainte entre deux régions : l'ensemble des relations encore possibles.
type Relations = HashSet<&'static str>;

fn relations() -> Relations {
    RELATIONS.iter().copied().collect()
}

fn ensemble(mots: &[&'static str]) -> Relations {
    mots.iter().copied().collect()
}

// La converse échange le rôle des deux régions ; elle est construite en deux temps,
// comme la table de la source : les quatre relations symétriques, puis les quatre autres.
fn converse() -> &'static HashMap<&'static str, &'static str> {
    static CONVERSE: OnceLock<HashMap<&'static str, &'static str>> = OnceLock::new();
    CONVERSE.get_or_init(|| {
        let mut correspondance: HashMap<&'static str, &'static str> =
            [("DC", "DC"), ("EC", "EC"), ("PO", "PO"), ("EQ", "EQ")].into_iter().collect();
        for (r, s) in [("TPP", "TPPi"), ("TPPi", "TPP"), ("NTPP", "NTPPi"), ("NTPPi", "NTPP")] {
            correspondance.insert(r, s);
        }
        correspondance
    })
}

// La forme affichée d'une contrainte triée, et celle d'un verdict.
fn liste_triee(valeurs: &Relations) -> String {
    let mut noms: Vec<&str> = valeurs.iter().copied().collect();
    noms.sort();
    format!("[{}]", noms.iter().map(|n| format!("'{}'", n)).collect::<Vec<_>>().join(", "))
}

fn ecrit_booleen(valeur: bool) -> &'static str {
    if valeur {
        "True"
    } else {
        "False"
    }
}

assert_eq!(converse().keys().copied().collect::<Relations>(), relations());
assert!(RELATIONS.iter().all(|r| converse()[converse()[*r]] == *r));
let mut tries: Vec<&str> = relations().into_iter().collect();
tries.sort();
println!("Relations RCC8 : {}", tries.join(", "));
println!("Converse de TPP : {}", converse()["TPP"]);
